"""Seed data for the Family Habit Tracker.

Populates an empty database with three predefined users, eleven
predefined habits (at least one daily and one weekly) and four weeks of
realistic completion data. Some habits are completed perfectly while
others contain deliberate gaps, so that 'most struggled' analytics are
meaningful. This example data doubles as the test fixture used by the
unit tests.
"""

from datetime import datetime, timedelta

from habit import Habit, DAILY, WEEKLY
from user import User


# (name, periodicity, owner, skip)
# 'skip' lists the period indexes to leave out (0 = first period).
# An empty list means a perfect, unbroken streak.
PREDEFINED_HABITS = [
    ("Brush Teeth",              DAILY,  "Child",  []),
    ("Read a Story",             DAILY,  "Child",  [3, 4, 11, 18, 25]),
    ("Clean up the Toys",        DAILY,  "Child",  [2, 5, 6, 13, 20, 21, 27]),
    ("Morning Exercise",         DAILY,  "Father", [1, 8, 15, 22]),
    ("Sleep 8 Hours",            DAILY,  "Child",  []),
    ("Walk Outside",             DAILY,  "Mother", [7, 14, 21]),
    ("Take Vitamins",            DAILY,  "Mother", []),
    ("Drink Water",              DAILY,  "Father", [10, 11, 12, 13]),
    ("Sports Activity",          WEEKLY, "Father", [2]),
    ("Do the Laundry",           WEEKLY, "Mother", []),
    ("Deep Clean the Apartment", WEEKLY, "Mother", [1, 3]),
]

PREDEFINED_USERS = [
    ("Mother", "parent"),
    ("Father", "parent"),
    ("Child", "child"),
]


def _period_timestamps(start, periodicity, weeks, skip):
    """Generate completion timestamps for one habit, honouring gaps.

    Args:
        start (datetime): the first period's timestamp.
        periodicity (str): DAILY or WEEKLY.
        weeks (int): how many weeks the window spans.
        skip (list[int]): indexes of periods to leave uncompleted.

    Returns:
        list[datetime]: one timestamp per completed period.
    """
    if periodicity == DAILY:
        total = weeks * 7
        step = timedelta(days=1)
    else:
        total = weeks
        step = timedelta(weeks=1)

    timestamps = []
    for i in range(total):
        if i in skip:
            continue                 # this period was missed -> no completion
        timestamps.append(start + step * i)
    return timestamps


def seed_database(db, weeks=4):
    """Fill an empty database with predefined users, habits and data.

    Args:
        db (DatabaseManager): the database to populate.
        weeks (int): number of weeks of completion data to generate.

    Returns:
        list[Habit]: the created habits, with completions attached.
    """
    # Start the window so it ends around today, giving live streaks.
    start = datetime.now() - timedelta(weeks=weeks) + timedelta(days=1)
    start = start.replace(hour=8, minute=0, second=0, microsecond=0)

    # 1) create the users
    users = {}
    for name, role in PREDEFINED_USERS:
        user = User(name=name, role=role)
        db.save_user(user)
        users[name] = user

    # 2) create the habits and their completion data
    created = []
    for name, periodicity, owner, skip in PREDEFINED_HABITS:
        habit = Habit(name=name, periodicity=periodicity, owner=owner,
                      created_at=start)
        owner_id = users[owner].user_id
        db.save_habit(habit, user_id=owner_id)

        for ts in _period_timestamps(start, periodicity, weeks, skip):
            habit.complete_task(ts)
            db.add_completion(habit.habit_id, ts)

        created.append(habit)

    return created


def is_database_empty(db):
    """Return True if the habits table has no rows yet.

    Args:
        db (DatabaseManager): the database to check.

    Returns:
        bool: True if there are no habits stored.
    """
    cur = db.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM habits")
    count = cur.fetchone()[0]
    return count == 0