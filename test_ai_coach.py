"""Unit tests for the AI habit coach.

The LLM is never called here: a fake client records the request and
returns a fixed answer, so the tests are fast, free and deterministic.

Run with:
    pytest test_ai_coach.py -v
"""

import unittest
from datetime import datetime, date, timedelta
from types import SimpleNamespace

import ai_coach
from habit import Habit, DAILY


class FakeClient:
    """Mimics ``anthropic.Anthropic().messages.create``."""

    def __init__(self, answer="Keep going!", error=None):
        self.answer = answer
        self.error = error
        self.last_request = None
        self.messages = self

    def create(self, **kwargs):
        self.last_request = kwargs
        if self.error:
            raise self.error
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.answer)])


def _habit(name, owner, done_days, start=datetime(2026, 1, 1, 8, 0)):
    habit = Habit(name=name, periodicity=DAILY, owner=owner, created_at=start)
    for i in done_days:
        habit.complete_task(start + timedelta(days=i))
    return habit


class TestBuildSummary(unittest.TestCase):

    def setUp(self):
        self.today = date(2026, 1, 14)
        self.habits = [
            _habit("Read", "Child", range(14)),
            _habit("Walk", "Mother", [0, 1, 5, 6]),
        ]

    def test_empty_habits(self):
        self.assertEqual(ai_coach.build_summary([], self.today),
                         "The family has no habits yet.")

    def test_one_line_per_habit(self):
        summary = ai_coach.build_summary(self.habits, self.today)
        self.assertIn("- Read (daily, owner: Child)", summary)
        self.assertIn("- Walk (daily, owner: Mother)", summary)

    def test_contains_streak_numbers(self):
        summary = ai_coach.build_summary(self.habits, self.today)
        read = self.habits[0]
        self.assertIn(f"longest streak {read.longest_streak()}", summary)

    def test_summary_is_deterministic(self):
        first = ai_coach.build_summary(self.habits, self.today)
        second = ai_coach.build_summary(list(reversed(self.habits)), self.today)
        self.assertEqual(first, second)


class TestBreaksRespectCreationDate(unittest.TestCase):

    def test_days_before_creation_are_not_missed(self):
        # Created on 1 Jan and completed every day until 14 Jan.
        habit = _habit("Read", "Child", range(14))
        since = date(2025, 12, 20)  # window starts before the habit existed
        self.assertEqual(habit.count_breaks(since, date(2026, 1, 14)), 0)


class TestAskCoach(unittest.TestCase):

    def test_returns_model_answer(self):
        client = FakeClient(answer="Great work on reading!")
        self.assertEqual(ai_coach.ask_coach("summary", client), "Great work on reading!")

    def test_sends_summary_and_system_prompt(self):
        client = FakeClient()
        ai_coach.ask_coach("my summary", client)
        request = client.last_request
        self.assertEqual(request["messages"][0]["content"], "my summary")
        self.assertEqual(request["system"], ai_coach.SYSTEM_PROMPT)
        self.assertEqual(request["model"], ai_coach.MODEL)

    def test_api_error_gives_friendly_message(self):
        client = FakeClient(error=ConnectionError("offline"))
        answer = ai_coach.ask_coach("summary", client)
        self.assertIn("could not answer", answer)

    def test_no_api_key_gives_hint(self):
        original = ai_coach._default_client
        ai_coach._default_client = lambda: None
        try:
            self.assertIn("ANTHROPIC_API_KEY", ai_coach.ask_coach("summary"))
        finally:
            ai_coach._default_client = original

    def test_token_limit_gives_clear_message(self):
        client = FakeClient()
        client.create = lambda **kw: SimpleNamespace(
            content=[SimpleNamespace(type="thinking", thinking="...")],
            stop_reason="max_tokens")
        self.assertIn("ran out of tokens", ai_coach.ask_coach("summary", client))


if __name__ == "__main__":
    unittest.main()
