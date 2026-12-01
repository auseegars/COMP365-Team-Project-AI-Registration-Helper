"""Initialize or rotate local fictional presentation accounts."""
import argparse
from getpass import getpass
import os

from advisor_hub.academic import profile_ids
from advisor_hub.store import Store

DEMO_ACCOUNTS = (
    ("student_demo", "student", "SYN-CS-01", "AGGIES_STUDENT_DEMO_PASSWORD"),
    ("student_demo_2", "student", "SYN-CS-02", "AGGIES_STUDENT_DEMO_2_PASSWORD"),
    ("advisor_demo", "advisor", None, "AGGIES_ADVISOR_DEMO_PASSWORD"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", help="SQLite path (defaults to AGGIES_DB_PATH or advisor_hub/runtime/aggies.sqlite3)")
    args = parser.parse_args()
    students = profile_ids()
    accounts = [(username, role, student_id, os.environ.get(variable) or getpass(f"Fictional password for {username}: "))
                for username, role, student_id, variable in DEMO_ACCOUNTS]
    if len({row[-1] for row in accounts}) != len(accounts):
        parser.error("Choose a different fictional password for each account.")
    database = Store(args.db)
    database.initialize()
    try:
        database.provision(students, accounts, [("advisor_demo", student_id) for student_id in students])
    except ValueError as error:
        parser.error(str(error))
    print(f"Demo accounts ready in {database.path}. Existing records are preserved.")
    for username, role, student_id, _ in DEMO_ACCOUNTS:
        print(f"{username} ({role}): {student_id or f'{len(students)} assigned synthetic profiles'}")


if __name__ == "__main__":
    main()
