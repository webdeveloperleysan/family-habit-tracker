from cli import CLI
from db import DatabaseManager
from seed import seed_database, is_database_empty


def main():
    """Program entry point: set up the database and run the CLI."""
    db = DatabaseManager()
    if is_database_empty(db):
        print("First run detected — loading predefined habits...")
        seed_database(db)
    cli = CLI(db)
    try:
        cli.run()
    finally:
        db.close()


if __name__ == "__main__":
    main()