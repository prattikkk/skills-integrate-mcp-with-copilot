"""Interactively add or update a teacher credential."""

import getpass
import json
import sys
from pathlib import Path

from src.auth import hash_password, load_teachers

teachers_file = Path(__file__).parent / "teachers.json"


def main() -> None:
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        raise SystemExit("Usage: python -m src.create_teacher <username>")

    username = sys.argv[1].strip()
    if ":" in username:
        raise SystemExit("Username cannot contain a colon")

    password = getpass.getpass("Teacher password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if not password:
        raise SystemExit("Password cannot be empty")
    if password != confirmation:
        raise SystemExit("Passwords do not match")

    teachers = load_teachers(teachers_file) if teachers_file.exists() else []
    teachers = [teacher for teacher in teachers if teacher["username"] != username]
    teachers.append({"username": username, "password_hash": hash_password(password)})
    teachers_file.write_text(
        json.dumps({"teachers": teachers}, indent=2) + "\n",
        encoding="utf-8",
    )
    teachers_file.chmod(0o600)
    print(f"Teacher {username!r} is configured.")


if __name__ == "__main__":
    main()
