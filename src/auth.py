"""Teacher credential hashing and storage helpers."""

import base64
import hashlib
import json
import secrets
from pathlib import Path

HASH_ALGORITHM = "pbkdf2_sha256"
HASH_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, HASH_ITERATIONS
    )
    salt_text = base64.urlsafe_b64encode(salt).decode("ascii").rstrip("=")
    digest_text = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return f"{HASH_ALGORITHM}${HASH_ITERATIONS}${salt_text}${digest_text}"


def verify_password(password: str, password_hash: str) -> bool:
    algorithm, iterations_text, salt_text, digest_text = password_hash.split("$")
    if algorithm != HASH_ALGORITHM:
        raise ValueError("Unsupported teacher password hash")

    iterations = int(iterations_text)
    salt = base64.urlsafe_b64decode(salt_text + "=" * (-len(salt_text) % 4))
    expected_digest = base64.urlsafe_b64decode(
        digest_text + "=" * (-len(digest_text) % 4)
    )
    actual_digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return secrets.compare_digest(actual_digest, expected_digest)


def load_teachers(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    teachers = data.get("teachers") if isinstance(data, dict) else None
    if not isinstance(teachers, list):
        raise ValueError("Teacher credentials file must contain a teachers list")

    for teacher in teachers:
        if (
            not isinstance(teacher, dict)
            or not isinstance(teacher.get("username"), str)
            or not isinstance(teacher.get("password_hash"), str)
        ):
            raise ValueError("Each teacher needs a username and password_hash")
    return teachers
