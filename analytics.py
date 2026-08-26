"""Analytics for the Family Habit Tracker (functional paradigm)."""

from habit import DAILY, WEEKLY


def get_all_habits(habits):
    """Return the list of all currently tracked habits."""
    return list(habits)


def get_habits_by_periodicity(habits, periodicity):
    """Return all habits that share the given periodicity."""
    return list(filter(lambda h: h.periodicity == periodicity, habits))


def get_daily_habits(habits):
    """Return all daily habits."""
    return get_habits_by_periodicity(habits, DAILY)


def get_weekly_habits(habits):
    """Return all weekly habits."""
    return get_habits_by_periodicity(habits, WEEKLY)


def get_longest_streak_all(habits):
    """Return the longest run streak across all defined habits."""
    return max((h.longest_streak() for h in habits), default=0)


def get_habit_streak(habits, habit_name):
    """Return the longest run streak for one named habit."""
    matches = [h for h in habits if h.name == habit_name]
    if not matches:
        return 0
    return matches[0].longest_streak()


def get_most_struggled_habits(habits, since):
    """Return habits ranked by how many periods were missed since a date."""
    scored = [(h, h.count_breaks(since)) for h in habits]
    struggled = [pair for pair in scored if pair[1] > 0]
    return sorted(struggled, key=lambda pair: pair[1], reverse=True)