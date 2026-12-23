import asyncio
import base64
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote, urlencode
from unittest.mock import patch

from src import app as app_module
from src.auth import hash_password


def request(method, path, *, query="", authorization=None):
    async def send_request():
        messages = []
        request_sent = False

        async def receive():
            nonlocal request_sent
            if request_sent:
                return {"type": "http.disconnect"}
            request_sent = True
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            messages.append(message)

        headers = []
        if authorization:
            headers.append((b"authorization", authorization.encode("ascii")))
        await app_module.app(
            {
                "type": "http",
                "asgi": {"version": "3.0", "spec_version": "2.3"},
                "http_version": "1.1",
                "method": method,
                "scheme": "http",
                "path": path,
                "raw_path": quote(path, safe="/").encode("ascii"),
                "query_string": query.encode("ascii"),
                "root_path": "",
                "headers": headers,
                "client": ("testclient", 50000),
                "server": ("testserver", 80),
            },
            receive,
            send,
        )
        response = next(message for message in messages if message["type"] == "http.response.start")
        body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )
        return response["status"], body

    return asyncio.run(send_request())


class AdminModeTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.credentials_file = Path(self.temporary_directory.name) / "teachers.json"
        self.credentials_file.write_text(
            json.dumps(
                {
                    "teachers": [
                        {
                            "username": "teacher",
                            "password_hash": hash_password("test-password"),
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        self.credentials_patch = patch.object(
            app_module, "teachers_file", self.credentials_file
        )
        self.credentials_patch.start()

    def tearDown(self):
        self.credentials_patch.stop()
        self.temporary_directory.cleanup()

    def test_activity_list_remains_public(self):
        status, _ = request("GET", "/activities")
        self.assertEqual(status, 200)

    def test_signup_and_unregister_require_teacher_authentication(self):
        query = urlencode({"email": "new-student@mergington.edu"})
        signup_status, _ = request(
            "POST", "/activities/Chess Club/signup", query=query
        )
        unregister_status, _ = request(
            "DELETE",
            "/activities/Chess Club/unregister",
            query=urlencode({"email": "michael@mergington.edu"}),
        )
        self.assertEqual(signup_status, 401)
        self.assertEqual(unregister_status, 401)

    def test_teacher_can_signup_and_unregister(self):
        authorization = "Basic " + base64.b64encode(
            b"teacher:test-password"
        ).decode("ascii")
        login_status, login_body = request(
            "GET", "/teacher/me", authorization=authorization
        )
        self.assertEqual(login_status, 200)
        self.assertEqual(json.loads(login_body), {"username": "teacher"})

        query = urlencode({"email": "new-student@mergington.edu"})
        signup_status, _ = request(
            "POST",
            "/activities/Chess Club/signup",
            query=query,
            authorization=authorization,
        )
        unregister_status, _ = request(
            "DELETE",
            "/activities/Chess Club/unregister",
            query=query,
            authorization=authorization,
        )
        self.assertEqual(signup_status, 200)
        self.assertEqual(unregister_status, 200)
