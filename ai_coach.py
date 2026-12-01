"""AI habit coach for the Family Habit Tracker.

This module turns the family's habit data into a short text summary and
asks a large language model (LLM) for practical, encouraging advice.

Design:
    * ``build_summary`` is a pure function: same habits + same date always
      give the same text. It is fully unit-tested without any API call.
    * ``ask_coach`` sends the summary to the LLM. The client can be passed
      in, so tests use a fake client instead of the real API.
"""

import os
from datetime import date, timedelta

import analytics

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 1500  # room for the model's thinking plus the answer

SYSTEM_PROMPT = (
    "You are a friendly family habit coach. You receive a summary of a "
    "family's habits with streaks and missed periods. Give at most three "
    "short, concrete tips for the habits that need the most help, and "
    "praise one habit that goes well. Use only the data you are given; "
    "do not invent habits or numbers. Answer in plain text, under 120 words."
)


def build_summary(habits, today=None, days=30):
    """Build a plain-text summary of all habits for the LLM.

    Args:
        habits (list[Habit]): the habits to summarise.
        today (date | None): reference date (defaults to today).
        days (int): how many past days count for missed periods.

    Returns:
        str: one line per habit, or a short note if there are no habits.
    """
    today = today or date.today()
    if not habits:
        return "The family has no habits yet."

    since = today - timedelta(days=days)
    lines = [f"Family habits on {today.isoformat()} (missed periods: last {days} days):"]
    for h in sorted(habits, key=lambda x: (x.owner, x.name)):
        status = "broken" if h.is_broken(today) else "active"
        lines.append(
            f"- {h.name} ({h.periodicity}, owner: {h.owner}): "
            f"current streak {h.current_streak(today)}, "
            f"longest streak {h.longest_streak()}, "
            f"missed {h.count_breaks(since, today)}, status {status}"
        )
    lines.append(f"Longest streak overall: {analytics.get_longest_streak_all(habits)}")
    return "\n".join(lines)


def _default_client():
    """Create the Anthropic client, or return None if no API key is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic  # imported here so the app runs without the package
    return anthropic.Anthropic()


def ask_coach(summary, client=None):
    """Send the summary to the LLM and return its advice.

    Args:
        summary (str): text produced by ``build_summary``.
        client: an Anthropic-compatible client (a fake one in tests).

    Returns:
        str: the coach's advice, or a clear message if the AI is unavailable.
    """
    client = client or _default_client()
    if client is None:
        return ("AI coach is not available: set the ANTHROPIC_API_KEY "
                "environment variable to enable it.")
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": summary}],
        )
    except Exception as error:  # network problems, invalid key, rate limits
        return f"AI coach could not answer right now ({type(error).__name__})."

    texts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
    answer = "\n".join(texts).strip()
    if answer:
        return answer
    if getattr(response, "stop_reason", None) == "max_tokens":
        return "AI coach ran out of tokens before answering (increase MAX_TOKENS)."
    return "AI coach returned an empty answer."
