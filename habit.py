"""Domain model for the Family Habit Tracker.

Contains the core object-oriented building blocks: the ``Habit`` class
(a periodically completed task) and the ``Completion`` class (one dated
check-off event). Streaks and 'broken' status are derived from the list
of completion events, not stored as flags.
"""

from datetime import datetime, date, timedelta

#Constants that helps to prevent NameError
DAILY = "daily"
WEEKLY = "weekly"


class Completion:
    """A single check-off event of a habit at a point in time."""

    def __init__(self, timestamp):
        """Store the moment the habit's task was completed.

        Args:
            timestamp (datetime): when the task was checked off.
        """
        self.timestamp = timestamp

    def to_dict(self):
        """Return a serialisable representation of the completion."""
        return {"timestamp": self.timestamp.isoformat()}

    def __repr__(self):
        return f"Completion(timestamp={self.timestamp!r})"


class Habit:
    """A periodically completed task owned by a family member.

    A habit keeps its completion history as a list of ``Completion``
    events. Whether it was broken, and how long its streaks are, is
    computed from that history on demand.
    """

    def __init__(self, name, periodicity, owner,
                 created_at=None, habit_id=None):
        """Create a new habit.

        Args:
            name (str): the task description, e.g. "Brush Teeth".
            periodicity (str): "daily" or "weekly".
            owner (str): the family member who owns the habit.
            created_at (datetime, optional): creation time. Defaults to now.
            habit_id (int, optional): database id, if already stored.
        """
        if periodicity not in (DAILY, WEEKLY):
            raise ValueError("periodicity must be 'daily' or 'weekly'")
        self.habit_id = habit_id
        self.name = name
        self.periodicity = periodicity
        self.owner = owner
        self.created_at = created_at or datetime.now()
        self.completions = []          # list of Completion objects

    def complete_task(self, when=None):
        """Check off the habit's task, logging the completion time.

        Args:
            when (datetime, optional): completion moment. Defaults to now.
        """
        if when is None:
            when = datetime.now()
        self.completions.append(Completion(when))

    def _period_length(self):
        """Return the length of one period as a timedelta."""
        if self.periodicity == DAILY:
            return timedelta(days=1)
        return timedelta(weeks=1)

    def _completed_periods(self):
        """Return the set of period keys in which the habit was completed.

        For daily habits the key is the calendar date. For weekly habits
        it is the Monday of that week, so more than one completion in the
        same week still counts as a single completed period.
        """
        keys = set()
        for c in self.completions:
            d = c.timestamp.date()
            if self.periodicity == DAILY:
                keys.add(d)
            else:
                monday = d - timedelta(days=d.weekday())
                keys.add(monday)
        return keys

    def longest_streak(self):
        """Return the longest run of consecutive completed periods."""
        periods = sorted(self._completed_periods())
        if not periods:
            return 0
        step = self._period_length()
        longest = 1
        current = 1
        for i in range(1, len(periods)):
            if periods[i] - periods[i - 1] == step:
                current += 1
                if current > longest:
                    longest = current
            else:
                current = 1
        return longest

    def current_streak(self, today=None):
        """Return the streak counting back from the current period.

        Args:
            today (date, optional): reference date. Defaults to today.
        """
        periods = self._completed_periods()
        if not periods:
            return 0
        if today is None:
            today = date.today()
        step = self._period_length()
        if self.periodicity == WEEKLY:
            cursor = today - timedelta(days=today.weekday())
        else:
            cursor = today
        # streak still counts if the previous period was completed
        if cursor not in periods:
            cursor = cursor - step
        streak = 0
        while cursor in periods:
            streak += 1
            cursor = cursor - step
        return streak

    def is_broken(self, today=None):
        """Return True if the habit was not completed in the latest period."""
        return self.current_streak(today) == 0

    def count_breaks(self, since, today=None):
        """Count how many periods were missed since a given date.

        Args:
            since (date): only periods on or after this date are counted.
            today (date, optional): end of the window. Defaults to today.

        Returns:
            int: the number of missed periods in the window.
        """
        completed = self._completed_periods()
        step = self._period_length()
        if today is None:
            today = date.today()
        # Periods before the habit existed cannot be missed.
        since = max(since, self.created_at.date())
        if self.periodicity == WEEKLY:
            cursor = since - timedelta(days=since.weekday())
        else:
            cursor = since
        breaks = 0
        while cursor <= today:
            if cursor not in completed:
                breaks += 1
            cursor = cursor + step
        return breaks


    def __repr__(self):
        return (f"Habit(name={self.name!r}, "
                f"periodicity={self.periodicity!r}, owner={self.owner!r})")