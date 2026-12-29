import sqlalchemy
from sqlalchemy import text

from app import Player, db, upgrade_schema
from app import app as flask_app


def here_names():
    """Sorted names of the players currently ticked as here."""
    with flask_app.app_context():
        return sorted(p.name for p in db.session.execute(
            db.select(Player).where(Player.is_here)).scalars())


def test_tick_saves_here(client, add_players):
    abel, = add_players([("Abel", 5)])

    assert client.post(f"/players/{abel}/here", data={"here": "1"}).status_code == 204
    assert here_names() == ["Abel"]

    client.post(f"/players/{abel}/here", data={"here": "0"})
    assert here_names() == []


def test_tick_for_missing_player_is_404(client, add_players):
    add_players([("Abel", 5)])

    assert client.post("/players/999/here", data={"here": "1"}).status_code == 404
    assert here_names() == []


def test_generate_saves_exactly_the_ticked_players(client, add_players):
    a, b, c = add_players([("Abel", 5), ("Ben", 5), ("Cal", 5)])
    client.post(f"/players/{a}/here", data={"here": "1"})

    # 999 is a player deleted in another tab: ignored, the others still saved.
    client.post("/generate-teams", data={"player_ids": [str(b), str(c), "999"]})

    assert here_names() == ["Ben", "Cal"]


def test_new_player_starts_ticked(client):
    client.post("/", data={"player_name": "Joseph", "athleticism": "6", "technical": "7",
                           "football_iq": "8", "teamwork": "7.5"})

    assert here_names() == ["Joseph"]


def test_clear_unticks_everyone(client, add_players):
    a, b = add_players([("Abel", 5), ("Ben", 5)])
    for pid in (a, b):
        client.post(f"/players/{pid}/here", data={"here": "1"})

    assert client.post("/here/clear").status_code == 302
    assert here_names() == []


def test_upgrade_schema_adds_is_here_and_keeps_players(tmp_path):
    # A players table from before piece 3 (no is_here), in a throwaway file.
    engine = sqlalchemy.create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE players (id INTEGER PRIMARY KEY, name VARCHAR(15) NOT NULL, "
            "athleticism FLOAT NOT NULL, technical FLOAT NOT NULL, "
            "football_iq FLOAT NOT NULL, teamwork FLOAT NOT NULL)"))
        conn.execute(text("INSERT INTO players VALUES (1, 'Ace', 5, 5, 5, 5)"))

    upgrade_schema(engine)
    upgrade_schema(engine)  # running it again is harmless

    with engine.connect() as conn:
        assert conn.execute(text("SELECT name, is_here FROM players")).all() == [("Ace", 0)]
    engine.dispose()
