"""Persistence layer for the Family Habit Tracker.

The ``DatabaseManager`` hides all SQL behind clear methods so the rest of
the program never touches the database directly. Data is stored in an
sqlite3 file across three tables: ``users``, ``habits`` and
``completions``. Habits and completions reference their parent rows via
foreign keys.
"""

import sqlite3
from datetime import datetime

from habit import Habit
from user import User


class DatabaseManager:
    """Handle storage and retrieval of users, habits and completions."""

    def __init__(self, db_path="main.db"):
        """Open (or create) the database and ensure the schema exists.

        Args:
            db_path (str): path to the sqlite3 file. Defaults to "main.db".
        """
        self.db_path = db_path
        self.connection = sqlite3.connect(db_path)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self._create_tables()

    def _create_tables(self):
        """Create the three tables if they do not already exist."""
        cur = self.connection.cursor()
        cur.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                                                         user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                         name    TEXT NOT NULL,
                                                         role    TEXT NOT NULL
                    )
                    """)
        cur.execute("""
                    CREATE TABLE IF NOT EXISTS habits (
                                                          habit_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                                                          name        TEXT NOT NULL,
                                                          periodicity TEXT NOT NULL,
                                                          owner       TEXT NOT NULL,
                                                          created_at  TEXT NOT NULL,
                                                          user_id     INTEGER,
                                                          FOREIGN KEY (user_id) REFERENCES users (user_id)
                        )
                    """)
        cur.execute("""
                    CREATE TABLE IF NOT EXISTS completions (
                                                               completion_id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                               habit_id      INTEGER NOT NULL,
                                                               timestamp     TEXT NOT NULL,
                                                               FOREIGN KEY (habit_id) REFERENCES habits (habit_id)
                        )
                    """)
        self.connection.commit()

    # ------------------------------------------------------------------
    # Saving
    # ------------------------------------------------------------------
    def save_user(self, user):
        """Insert a user and return the new user_id.

        Args:
            user (User): the user to store.

        Returns:
            int: the database id assigned to the user.
        """
        cur = self.connection.cursor()
        cur.execute(
            "INSERT INTO users (name, role) VALUES (?, ?)",
            (user.name, user.role),
        )
        self.connection.commit()
        user.user_id = cur.lastrowid
        return user.user_id

    def save_habit(self, habit, user_id=None):
        """Insert a habit and return the new habit_id.

        Args:
            habit (Habit): the habit to store.
            user_id (int, optional): id of the owning user.

        Returns:
            int: the database id assigned to the habit.
        """
        cur = self.connection.cursor()
        cur.execute(
            """INSERT INTO habits (name, periodicity, owner, created_at, user_id)
               VALUES (?, ?, ?, ?, ?)""",
            (habit.name, habit.periodicity, habit.owner,
             habit.created_at.isoformat(), user_id),
        )
        self.connection.commit()
        habit.habit_id = cur.lastrowid
        return habit.habit_id

    def add_completion(self, habit_id, timestamp=None):
        """Store one completion event for a habit.

        Args:
            habit_id (int): the id of the completed habit.
            timestamp (datetime, optional): when it was completed.
                Defaults to now.
        """
        if timestamp is None:
            timestamp = datetime.now()
        cur = self.connection.cursor()
        cur.execute(
            "INSERT INTO completions (habit_id, timestamp) VALUES (?, ?)",
            (habit_id, timestamp.isoformat()),
        )
        self.connection.commit()

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------
    def load_habits(self):
        """Load all habits with their completions rebuilt from the database.

        Returns:
            list[Habit]: the fully reconstructed habit objects.
        """
        cur = self.connection.cursor()
        cur.execute(
            """SELECT habit_id, name, periodicity, owner, created_at
               FROM habits"""
        )
        habits = []
        for row in cur.fetchall():
            habit_id, name, periodicity, owner, created_at = row
            habit = Habit(
                name=name,
                periodicity=periodicity,
                owner=owner,
                created_at=datetime.fromisoformat(created_at),
                habit_id=habit_id,
            )
            for ts in self.get_completions(habit_id):
                habit.complete_task(ts)
            habits.append(habit)
        return habits

    def get_completions(self, habit_id):
        """Return the completion timestamps for one habit.

        Args:
            habit_id (int): the id of the habit.

        Returns:
            list[datetime]: the completion times, oldest first.
        """
        cur = self.connection.cursor()
        cur.execute(
            "SELECT timestamp FROM completions WHERE habit_id = ? ORDER BY timestamp",
            (habit_id,),
        )
        return [datetime.fromisoformat(row[0]) for row in cur.fetchall()]

    def delete_habit(self, habit_id):
        """Delete a habit and all of its completions.

        Args:
            habit_id (int): the id of the habit to delete.
        """
        cur = self.connection.cursor()
        cur.execute("DELETE FROM completions WHERE habit_id = ?", (habit_id,))
        cur.execute("DELETE FROM habits WHERE habit_id = ?", (habit_id,))
        self.connection.commit()

    def close(self):
        """Close the database connection."""
        self.connection.close()

