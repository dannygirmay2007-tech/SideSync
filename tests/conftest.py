import os

# Must happen before app.py is imported, so the app never opens the real sidesync.db.
# ":memory:" is a SQLite database that lives only in RAM and vanishes when tests end.
os.environ["SIDESYNC_DATABASE_URI"] = "sqlite:///:memory:"

import pytest

from app import Player, db
from app import app as flask_app


@pytest.fixture
def client():
    """A fake browser that sends requests to the app without starting a server.
    Each test starts with an empty database."""
    flask_app.config["TESTING"] = True
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
    with flask_app.test_client() as client:
        yield client


@pytest.fixture
def add_players(client):
    """Returns a function that saves players and gives back their ids.

    Each entry is (name, rating) or (name, rating, teamwork). The rating is
    used for athleticism, technical and football IQ; teamwork defaults to it.
    """
    def add(entries):
        with flask_app.app_context():
            players = []
            for name, r, *rest in entries:
                teamwork = rest[0] if rest else r
                players.append(Player(name=name, athleticism=r, technical=r,
                                      football_iq=r, teamwork=teamwork))
            db.session.add_all(players)
            db.session.commit()
            return [p.id for p in players]
    return add
