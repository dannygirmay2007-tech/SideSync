import os

# Must happen before app.py is imported, so the app never opens the real sidesync.db.
# ":memory:" is a SQLite database that lives only in RAM and vanishes when tests end.
os.environ["SIDESYNC_DATABASE_URI"] = "sqlite:///:memory:"

import pytest

from app import app as flask_app


@pytest.fixture
def client():
    """A fake browser that sends requests to the app without starting a server."""
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as client:
        yield client
