# What it does: Unit tests for registering the business phone number with Thumbtack (app/business_phone.py).
# When it runs: `.venv/bin/python -m unittest discover tests` from operator/.
# What calls it: developer / Claude, by hand.
import os
import unittest
from unittest import mock

from app import business_phone
from tests import business_env

ENV = {
    "THUMBTACK_BUSINESS_ID": "biz-1",
    "BUSINESS_PHONE": "8308904061",
}


class FakeClient:
    def __init__(self, registered: list[dict]):
        self.registered = registered
        self.created: list[tuple[str, str, str]] = []
        self.updated: list[tuple[str, str, str, str]] = []

    async def list_business_phones(self, business_id: str) -> list[dict]:
        return self.registered

    async def create_business_phone(self, business_id: str, phone_number: str, name: str) -> None:
        self.created.append((business_id, phone_number, name))

    async def update_business_phone(self, business_id: str, phone_number_id: str, phone_number: str, name: str) -> None:
        self.updated.append((business_id, phone_number_id, phone_number, name))


class FailingClient(FakeClient):
    async def list_business_phones(self, business_id: str) -> list[dict]:
        raise RuntimeError("Thumbtack down")


class NormalizeTest(unittest.TestCase):
    def test_ten_digits_get_us_prefix(self):
        self.assertEqual(business_phone.normalize("8308904061"), "+18308904061")

    def test_formatted_number(self):
        self.assertEqual(business_phone.normalize("(830) 890-4061"), "+18308904061")
        self.assertEqual(business_phone.normalize("+1 830 890 4061"), "+18308904061")

    def test_rejects_wrong_length(self):
        with self.assertRaises(ValueError):
            business_phone.normalize("890-4061")


class RegisterTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        business_env.use(self)
        patcher = mock.patch.dict(os.environ, ENV)
        patcher.start()
        self.addCleanup(patcher.stop)

    async def test_creates_when_missing(self):
        client = FakeClient(registered=[])
        self.assertEqual(await business_phone.register(client), "created")
        self.assertEqual(client.created, [("biz-1", "+18308904061", "Test Handy Co")])

    async def test_unchanged_when_registered_with_same_name(self):
        client = FakeClient(registered=[
            {"phoneNumberID": "p-1", "phoneNumber": "+18308904061", "name": "Test Handy Co", "isDeleted": False},
        ])
        self.assertEqual(await business_phone.register(client), "unchanged")
        self.assertEqual((client.created, client.updated), ([], []))

    async def test_updates_when_name_differs(self):
        client = FakeClient(registered=[
            {"phoneNumberID": "p-1", "phoneNumber": "+18308904061", "name": "Old Name", "isDeleted": False},
        ])
        self.assertEqual(await business_phone.register(client), "updated")
        self.assertEqual(client.updated, [("biz-1", "p-1", "+18308904061", "Test Handy Co")])
        self.assertEqual(client.created, [])

    async def test_creates_again_when_deleted(self):
        client = FakeClient(registered=[
            {"phoneNumberID": "p-1", "phoneNumber": "+18308904061", "name": "Test Handy Co", "isDeleted": True},
        ])
        self.assertEqual(await business_phone.register(client), "created")

    async def test_missing_env_raises(self):
        with mock.patch.dict(os.environ, {"BUSINESS_PHONE": ""}):
            with self.assertRaises(RuntimeError):
                await business_phone.register(FakeClient(registered=[]))


class RegisterOnStartupTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        business_env.use(self)
        patcher = mock.patch.dict(os.environ, ENV)
        patcher.start()
        self.addCleanup(patcher.stop)

    async def test_logs_success(self):
        with self.assertLogs("operator", level="WARNING") as logs:
            await business_phone.register_on_startup(lambda: FakeClient(registered=[]))
        self.assertIn("Business phone +18308904061 created", logs.output[0])

    async def test_logs_failure_and_does_not_raise(self):
        with self.assertLogs("operator", level="ERROR") as logs:
            await business_phone.register_on_startup(lambda: FailingClient(registered=[]))
        self.assertIn("Business phone registration failed", logs.output[0])

    async def test_logs_failure_when_env_missing(self):
        with mock.patch.dict(os.environ, {"THUMBTACK_BUSINESS_ID": ""}):
            with self.assertLogs("operator", level="ERROR") as logs:
                await business_phone.register_on_startup(lambda: FakeClient(registered=[]))
        self.assertIn("THUMBTACK_BUSINESS_ID", logs.output[0])


if __name__ == "__main__":
    unittest.main()
