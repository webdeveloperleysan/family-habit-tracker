# Family Habit Tracker
> **New:** AI habit coach (menu option 7). See [README_AI_COACH.md](README_AI_COACH.md).
> 
A backend for tracking family habits, built with **object-oriented and
functional programming in Python**. Three predefined users (Mother,
Father, Child) can define habits, check them off periodically, and
analyse their progress through an interactive command-line interface.

> Course project for *Object Oriented and Functional Programming with
> Python (DLBDSOOFPP01)*.

**Repository:** https://github.com/webdeveloperleysan/family-habit-tracker

---

## Features

- Define habits with a **daily** or **weekly** periodicity.
- **Check off** a task; each completion is stored as a dated event.
- Automatic **streak** tracking (current and longest run of periods),
  respecting each habit's periodicity.
- Detects **broken** habits (a period passed without a completion).
- **Functional analytics**: list habits, filter by periodicity, find the
  longest streak overall or per habit, and see which habits were
  struggled with most.
- **Persistent storage** with `sqlite3` between sessions.
- **11 predefined habits** (8 daily + 3 weekly) with **4 weeks** of
  example tracking data, loaded automatically on first run.
- **Unit-tested** habit logic and analytics (26 tests).

---

## Requirements

- **Python 3.7 or later** (uses only the standard library at runtime).
- `pytest` is required **only** to run the test suite.

Check your Python version:

```bash
python --version
```

---

## Installation

1. **Clone the repository:**

   ```bash
   git clone https://github.com/webdeveloperleysan/family-habit-tracker.git
   cd family-habit-tracker
   ```

2. **Create and activate a virtual environment** (recommended):

   ```bash
   python -m venv .venv
   # macOS / Linux:
   source .venv/bin/activate
   # Windows:
   .venv\Scripts\activate
   ```

3. **Install the dependencies** (only needed for running the tests):

   ```bash
   pip install -r requirements.txt
   ```

The application itself relies only on the Python standard library, so no
installation is required just to run it.

---

## Running the application

From the project folder, start the interactive CLI:

```bash
python main.py
```

On the **first run**, the database is empty, so the app automatically
loads the predefined habits and four weeks of example data. On later
runs, your saved data is loaded from `main.db`.

### Main menu

```
--- Main Menu ---
[1] Create habit
[2] Delete habit
[3] Check off a task
[4] List habits
[5] Analyse habits
[6] Show progress
[0] Exit
```

### How to use it

- **Create a habit** — choose `[1]`, then enter a name, a periodicity
  (`daily` or `weekly`), and the owner (`Mother`, `Father` or `Child`).
- **Complete a task** — choose `[3]`, pick a habit from the numbered
  list; the current date and time are recorded as a completion.
- **List habits** — choose `[4]`; optionally filter by `daily` or
  `weekly`.
- **Analyse habits** — choose `[5]` to see the longest streak across all
  habits and the habits struggled with most over the last 30 days.
- **Show progress** — choose `[6]`, pick a habit, and see its status,
  current streak and longest streak.
- **Exit** — choose `[0]`; all data is already saved in `main.db`.

---

## Running the tests

The test suite covers habit creation, editing and deletion, the streak
logic, and every function in the analytics module. It uses fixed dates
and an in-memory database so results are deterministic.

```bash
pytest -v
```

You can also run it with the standard-library test runner, without
installing anything:

```bash
python -m unittest test_project.py -v
```

All 26 tests pass.

---

## Screenshots

Example runs are shown below (see the `screenshots/` folder).

**Listing the predefined habits**

![List habits](screenshots/list_habits.png)

**Analytics report (longest streak & most struggled habits)**

![Analytics](screenshots/analytics.png)

**Unit tests passing (26/26)**

![Tests](screenshots/tests.png)

---

## Project structure

| File               | Responsibility                                                   |
| ------------------ | ---------------------------------------------------------------- |
| `habit.py`         | `Habit` and `Completion` classes — core domain logic and streaks |
| `user.py`          | `User` class — a family member who owns habits                   |
| `db.py`            | `DatabaseManager` — persistence with `sqlite3`                   |
| `analytics.py`     | Functional analytics (pure functions)                            |
| `seed.py`          | Predefined habits + 4 weeks of example data                      |
| `cli.py`           | `CLI` class — the interactive command-line interface             |
| `main.py`          | Program entry point (sets up the database, runs the CLI)         |
| `test_project.py`  | Unit tests (`unittest` / `pytest`)                               |
| `requirements.txt` | Development dependencies (`pytest`)                              |
| `.gitignore`       | Files excluded from version control                              |
| `main.db`          | The `sqlite3` database file (created on first run)               |

---

## Design overview

The project is split into clear layers:

- **Domain (OOP)** — `Habit`, `Completion` and `User` model the problem.
  A habit stores its completion history as dated events; streaks and
  "broken" status are computed from that history on demand rather than
  stored as flags.
- **Persistence** — `DatabaseManager` hides all SQL behind simple
  save/load methods, using three tables (`users`, `habits`,
  `completions`).
- **Analytics (functional)** — a module of pure, side-effect-free
  functions that receive the list of habits and return results, using
  tools such as `filter`, `max` and comprehensions.
- **Interface** — a `CLI` class provides an interactive menu built on the
  built-in `input` function.

---

## Predefined habits

Loaded automatically on first run, each with four weeks of example data
(some perfect, some with deliberate gaps so the "most struggled"
analytics are meaningful):

**Daily (8):** Brush Teeth, Read a Story, Clean up the Toys, Morning
Exercise, Sleep 8 Hours, Walk Outside, Take Vitamins, Drink Water

**Weekly (3):** Sports Activity, Do the Laundry, Deep Clean the Apartment
