import os
import unittest

from pydantic import ValidationError

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://user:password@localhost:5432/rag_db",
)
os.environ.setdefault("SECRET_KEY", "test-secret-that-is-not-for-production")

from auth.schemas import UserCreate
from auth.security import create_access_token, create_refresh_token
from auth.config import ALGORITHM, SECRET_KEY
from rag.schemas import SendMessageRequest
import jwt


class AuthValidationTests(unittest.TestCase):
    def test_registration_requires_a_strong_password_length(self):
        with self.assertRaises(ValidationError):
            UserCreate(
                username="test-user",
                email="test@example.com",
                password="short",
            )

    def test_chat_message_cannot_be_empty(self):
        with self.assertRaises(ValidationError):
            SendMessageRequest(message="")

    def test_access_and_refresh_tokens_have_distinct_types(self):
        access = create_access_token({"sub": "1", "role": "user"})
        refresh = create_refresh_token({"sub": "1", "role": "user"})

        self.assertNotEqual(access, refresh)
        access_payload = jwt.decode(access, SECRET_KEY, algorithms=[ALGORITHM])
        refresh_payload = jwt.decode(refresh, SECRET_KEY, algorithms=[ALGORITHM])
        self.assertEqual(access_payload["type"], "access")
        self.assertEqual(refresh_payload["type"], "refresh")


if __name__ == "__main__":
    unittest.main()
