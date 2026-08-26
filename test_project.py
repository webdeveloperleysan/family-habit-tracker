"""Unit tests for the Family Habit Tracker.

Covers the core habit-tracking logic (completion, streaks, breaks) and
the functional analytics module. Tests use fixed dates and an in-memory
database so results are deterministic and isolated from real data.

Run with:
    python -m unittest test_project.py -v
    # or, if pytest is installed:
    pytest test_project.py -v
"""

import unittest
from datetime import datetime, date, timedelta

import analytics
from habit import Habit, Completion, DAILY, WEEKLY
from user import User
from db import DatabaseManager


def _make_daily_habit(name="Test Daily", skip=None):
    """Build a daily habit completed for 14 days, skipping given indexes.

    Args:
        name (str): habit name.
        skip (set[int]): day indexes (0-13) to leave uncompleted.

    Returns:
        Habit: a habit with completions attached, anchored to a fixed date.
    """
    skip = skip or set()
    start = datetime(2026, 1, 1, 8, 0, 0)
    habit = Habit(name=name, periodicity=DAILY, owner="Child",
                  created_at=start)
    for i in range(14):
        if i not in skip:
            habit.complete_task(start + timedelta(days=i))
    return habit


class TestHabitBasics(unittest.TestCase):
    """Tests for creating habits and logging completions."""

    def test_new_habit_has_no_completions(self):
        habit = Habit("Brush Teeth", DAILY, "Child")
        self.assertEqual(habit.completions, [])

    def test_complete_task_adds_completion(self):
        habit = Habit("Brush Teeth", DAILY, "Child")
        habit.complete_task(datetime(2026, 1, 1, 8, 0))
        self.assertEqual(len(habit.completions), 1)
        self.assertIsInstance(habit.completions[0], Completion)

    def test_invalid_periodicity_raises(self):
        with self.assertRaises(ValueError):
            Habit("Bad", "monthly", "Child")


class TestStreaks(unittest.TestCase):
    """Tests for streak and break calculations."""

    def test_perfect_daily_streak(self):
        habit = _make_daily_habit()          # 14 days, no gaps
        self.assertEqual(habit.longest_streak(), 14)

    def test_streak_resets_after_gap(self):
        # skip day index 5 -> longest run is days 6..13 (8 days)
        habit = _make_daily_habit(skip={5})
        self.assertEqual(habit.longest_streak(), 8)

    def test_no_completions_has_zero_streak(self):
        habit = Habit("Empty", DAILY, "Child")
        self.assertEqual(habit.longest_streak(), 0)
        self.assertEqual(habit.current_streak(), 0)

    def test_weekly_streak(self):
        start = datetime(2026, 1, 5, 8, 0)   # a Monday
        habit = Habit("Laundry", WEEKLY, "Mother", created_at=start)
        for i in range(4):
            habit.complete_task(start + timedelta(weeks=i))
        self.assertEqual(habit.longest_streak(), 4)

    def test_same_day_completions_count_once(self):
        habit = Habit("Water", DAILY, "Father")
        habit.complete_task(datetime(2026, 1, 1, 8, 0))
        habit.complete_task(datetime(2026, 1, 1, 20, 0))  # same day, later
        self.assertEqual(habit.longest_streak(), 1)

    def test_count_breaks_exact(self):
        # 14 days from 2026-01-01, skip indexes 2, 7, 10 -> exactly 3 breaks.
        # A fixed 'today' makes the window deterministic (won't drift over time).
        habit = _make_daily_habit(skip={2, 7, 10})
        since = date(2026, 1, 1)
        today = date(2026, 1, 14)
        self.assertEqual(habit.count_breaks(since, today=today), 3)


class TestAnalytics(unittest.TestCase):
    """Tests for the functional analytics module."""

    def setUp(self):
        """Build a small fixed set of habits before each test."""
        self.daily1 = _make_daily_habit(name="Brush Teeth")          # streak 14
        self.daily2 = _make_daily_habit(name="Read", skip={4})       # streak 9
        weekly_start = datetime(2026, 1, 5, 8, 0)                     # a Monday
        self.weekly = Habit("Laundry", WEEKLY, "Mother",
                            created_at=weekly_start)
        for i in range(3):
            self.weekly.complete_task(weekly_start + timedelta(weeks=i))
        self.habits = [self.daily1, self.daily2, self.weekly]

    def test_get_all_habits(self):
        self.assertEqual(len(analytics.get_all_habits(self.habits)), 3)

    def test_get_daily_habits(self):
        daily = analytics.get_daily_habits(self.habits)
        self.assertEqual(len(daily), 2)
        self.assertTrue(all(h.periodicity == DAILY for h in daily))

    def test_get_weekly_habits(self):
        weekly = analytics.get_weekly_habits(self.habits)
        self.assertEqual(len(weekly), 1)

    def test_longest_streak_all(self):
        self.assertEqual(analytics.get_longest_streak_all(self.habits), 14)

    def test_habit_streak_by_name(self):
        self.assertEqual(analytics.get_habit_streak(self.habits, "Read"), 9)

    def test_habit_streak_unknown_name(self):
        self.assertEqual(analytics.get_habit_streak(self.habits, "Nope"), 0)

    def test_longest_streak_empty_list(self):
        self.assertEqual(analytics.get_longest_streak_all([]), 0)

    def test_most_struggled_ranking(self):
        since = date(2026, 1, 1)
        result = analytics.get_most_struggled_habits(self.habits, since)
        # daily2 ("Read") has a gap; daily1 is perfect. "Read" should appear.
        names = [h.name for h, _ in result]
        self.assertIn("Read", names)


class TestDatabase(unittest.TestCase):
    """Tests for saving and loading through the persistence layer."""

    def setUp(self):
        """Create a fresh in-memory database before each test."""
        self.db = DatabaseManager(db_path=":memory:")

    def tearDown(self):
        """Close the database after each test."""
        self.db.close()

    def test_save_and_load_habit(self):
        habit = Habit("Brush Teeth", DAILY, "Child",
                      created_at=datetime(2026, 1, 1, 8, 0))
        self.db.save_habit(habit)
        loaded = self.db.load_habits()
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0].name, "Brush Teeth")

    def test_completions_are_persisted(self):
        habit = Habit("Water", DAILY, "Father",
                      created_at=datetime(2026, 1, 1, 8, 0))
        self.db.save_habit(habit)
        self.db.add_completion(habit.habit_id, datetime(2026, 1, 1, 8, 0))
        self.db.add_completion(habit.habit_id, datetime(2026, 1, 2, 8, 0))
        loaded = self.db.load_habits()
        self.assertEqual(len(loaded[0].completions), 2)
        self.assertEqual(loaded[0].longest_streak(), 2)

    def test_delete_habit(self):
        habit = Habit("Temp", DAILY, "Child",
                      created_at=datetime(2026, 1, 1, 8, 0))
        self.db.save_habit(habit)
        self.db.delete_habit(habit.habit_id)
        self.assertEqual(self.db.load_habits(), [])


if __name__ == "__main__":
    unittest.main()

class TestUser(unittest.TestCase):
    """Tests for the User class and its habit management."""

    def setUp(self):
        self.user = User(name="Mother", role="parent")
        self.habit = Habit("Walk Outside", DAILY, "Mother")

    def test_new_user_has_no_habits(self):
        self.assertEqual(self.user.list_habits(), [])

    def test_add_habit(self):
        self.user.add_habit(self.habit)
        self.assertEqual(len(self.user.list_habits()), 1)
        self.assertIs(self.user.list_habits()[0], self.habit)

    def test_add_habit_rejects_non_habit(self):
        with self.assertRaises(TypeError):
            self.user.add_habit("not a habit")

    def test_remove_existing_habit(self):
        self.user.add_habit(self.habit)
        removed = self.user.remove_habit("Walk Outside")
        self.assertTrue(removed)
        self.assertEqual(self.user.list_habits(), [])

    def test_remove_missing_habit_returns_false(self):
        removed = self.user.remove_habit("Nonexistent")
        self.assertFalse(removed)

    def test_users_have_independent_habit_lists(self):
        other = User(name="Father", role="parent")
        self.user.add_habit(self.habit)
        # adding to one user must not affect the other
        self.assertEqual(len(self.user.list_habits()), 1)
        self.assertEqual(len(other.list_habits()), 0)