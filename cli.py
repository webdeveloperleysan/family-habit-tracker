"""Command-line interface for the Family Habit Tracker.

The ``CLI`` class runs an interactive text menu built on the built-in
``input`` function. It reads user choices, delegates the real work to the
domain model (Habit, User), the persistence layer (DatabaseManager) and
the functional analytics module, and prints results.
"""

from datetime import date, datetime, timedelta

import ai_coach
import analytics
from habit import Habit, DAILY, WEEKLY


class CLI:
    """Interactive command-line menu for the habit tracker."""

    def __init__(self, db):
        """Store the database manager the CLI will work with.

        Args:
            db (DatabaseManager): the open database connection.
        """
        self.db = db

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self):
        """Show the main menu in a loop until the user exits."""
        actions = {
            "1": self.menu_create,
            "2": self.menu_delete,
            "3": self.menu_complete,
            "4": self.menu_list,
            "5": self.menu_analyse,
            "6": self.menu_progress,
            "7": self.menu_ai_coach,
        }
        print("\nWelcome to the Family Habit Tracker!")
        while True:
            self._print_menu()
            choice = input("Choose an option: ").strip()
            if choice == "0":
                print("Goodbye!")
                break
            action = actions.get(choice)
            if action:
                action()
            else:
                print("Invalid option, please try again.")

    def _print_menu(self):
        """Print the list of available menu options."""
        print("\n--- Main Menu ---")
        print("[1] Create habit")
        print("[2] Delete habit")
        print("[3] Check off a task")
        print("[4] List habits")
        print("[5] Analyse habits")
        print("[6] Show progress")
        print("[7] Ask the AI coach")
        print("[0] Exit")

    # ------------------------------------------------------------------
    # Menu actions
    # ------------------------------------------------------------------
    def menu_create(self):
        """Ask for details and create a new habit."""
        name = input("Habit name: ").strip()
        if not name:
            print("Name cannot be empty.")
            return
        periodicity = input("Periodicity (daily/weekly): ").strip().lower()
        if periodicity not in (DAILY, WEEKLY):
            print("Periodicity must be 'daily' or 'weekly'.")
            return
        owner = input("Owner (Mother/Father/Child): ").strip()

        habit = Habit(name=name, periodicity=periodicity, owner=owner)
        self.db.save_habit(habit)
        print(f"Created habit '{name}' ({periodicity}) for {owner}.")

    def menu_delete(self):
        """Delete a habit chosen by the user."""
        habits = self.db.load_habits()
        habit = self._choose_habit(habits)
        if habit is None:
            return
        self.db.delete_habit(habit.habit_id)
        print(f"Deleted habit '{habit.name}'.")

    def menu_complete(self):
        """Check off a habit's task for the current time."""
        habits = self.db.load_habits()
        habit = self._choose_habit(habits)
        if habit is None:
            return
        self.db.add_completion(habit.habit_id, datetime.now())
        print(f"Checked off '{habit.name}'. Well done!")

    def menu_list(self):
        """List all habits, or optionally filter by periodicity."""
        habits = self.db.load_habits()
        if not habits:
            print("No habits yet. Create one first!")
            return
        choice = input("Filter? (all/daily/weekly): ").strip().lower()
        if choice == DAILY:
            habits = analytics.get_daily_habits(habits)
        elif choice == WEEKLY:
            habits = analytics.get_weekly_habits(habits)

        print("\nHabits:")
        for h in habits:
            print(f"  - {h.name} ({h.periodicity}, {h.owner})")

    def menu_analyse(self):
        """Show a small analytics report."""
        habits = self.db.load_habits()
        if not habits:
            print("No habits to analyse yet.")
            return

        longest = analytics.get_longest_streak_all(habits)
        print(f"\nLongest streak across all habits: {longest} periods")

        since = date.today() - timedelta(days=30)
        struggled = analytics.get_most_struggled_habits(habits, since)
        if struggled:
            print("Most struggled habits (last 30 days):")
            for habit, breaks in struggled:
                print(f"  - {habit.name}: {breaks} missed periods")
        else:
            print("No missed periods in the last 30 days. Great job!")

    def menu_ai_coach(self):
        """Summarise all habits and print advice from the AI coach."""
        habits = self.db.load_habits()
        if not habits:
            print("No habits yet. Create one first!")
            return
        summary = ai_coach.build_summary(habits)
        print("\nAsking the AI coach...")
        print(ai_coach.ask_coach(summary))

    def menu_progress(self):
        """Show the current and longest streak for one habit."""
        habits = self.db.load_habits()
        habit = self._choose_habit(habits)
        if habit is None:
            return
        self.show_progress(habit)

    def show_progress(self, habit):
        """Print a habit's status, current streak and longest streak.

        Args:
            habit (Habit): the habit to report on.
        """
        status = "broken" if habit.is_broken() else "active"
        print(f"\nProgress for '{habit.name}':")
        print(f"  Status:         {status}")
        print(f"  Current streak: {habit.current_streak()} periods")
        print(f"  Longest streak: {habit.longest_streak()} periods")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _choose_habit(self, habits):
        """Show a numbered list of habits and return the chosen one.

        Args:
            habits (list[Habit]): habits to choose from.

        Returns:
            Habit | None: the chosen habit, or None if cancelled/invalid.
        """
        if not habits:
            print("No habits available.")
            return None
        for i, h in enumerate(habits, start=1):
            print(f"  [{i}] {h.name} ({h.periodicity}, {h.owner})")
        raw = input("Choose a habit number (or Enter to cancel): ").strip()
        if not raw:
            return None
        if not raw.isdigit() or not (1 <= int(raw) <= len(habits)):
            print("Invalid choice.")
            return None
        return habits[int(raw) - 1]