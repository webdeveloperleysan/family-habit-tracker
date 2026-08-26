"""User model for the Family Habit Tracker.

A ``User`` represents one family member (Mother, Father or Child) who
owns a collection of habits. The class offers convenience methods to
add, remove and list the habits belonging to that member.
"""

from habit import Habit


class User:
    """A family member who owns and manages a set of habits."""

    def __init__(self, name, role, user_id=None):
        """Create a new user.

        Args:
            name (str): the member's name, e.g. "Mother".
            role (str): the member's role in the family
                (e.g. "parent" or "child").
            user_id (int, optional): database id, if already stored.
        """
        self.user_id = user_id
        self.name = name
        self.role = role
        self.habits = []          # list of Habit objects owned by this user

    def add_habit(self, habit):
        """Add a habit to this user's collection.

        Args:
            habit (Habit): the habit to add.

        Raises:
            TypeError: if ``habit`` is not a Habit instance.
        """
        if not isinstance(habit, Habit):
            raise TypeError("add_habit expects a Habit instance")
        self.habits.append(habit)

    def remove_habit(self, name):
        """Remove a habit from this user by its name.

        Args:
            name (str): the name of the habit to remove.

        Returns:
            bool: True if a habit was removed, False if none matched.
        """
        for habit in self.habits:
            if habit.name == name:
                self.habits.remove(habit)
                return True
        return False

    def list_habits(self):
        """Return the list of habits owned by this user."""
        return self.habits

    def __repr__(self):
        return (f"User(name={self.name!r}, role={self.role!r}, "
                f"habits={len(self.habits)})")