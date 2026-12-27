from app import Player, db
from app import app as flask_app

FORM = {"player_name": "Joseph", "athleticism": "6", "technical": "7",
        "football_iq": "8", "teamwork": "7.5"}


def saved_players():
    """(name, teamwork) for every player in the test database."""
    with flask_app.app_context():
        return [(p.name, p.teamwork)
                for p in db.session.execute(db.select(Player)).scalars()]


def test_add_player_saves_teamwork(client):
    response = client.post("/", data=FORM)

    assert response.status_code == 302
    assert saved_players() == [("Joseph", 7.5)]


def test_add_player_without_teamwork_is_rejected(client):
    form = {k: v for k, v in FORM.items() if k != "teamwork"}

    assert client.post("/", data=form).status_code == 400
    assert saved_players() == []


def test_edit_player_updates_teamwork(client, add_players):
    [player_id] = add_players([("Abel", 5, 4)])

    client.post(f"/players/{player_id}/edit",
                data={**FORM, "player_name": "Abel", "teamwork": "9"})

    assert saved_players() == [("Abel", 9.0)]


def test_edit_page_prefills_teamwork(client, add_players):
    [player_id] = add_players([("Abel", 5, 3.5)])

    page = client.get(f"/players/{player_id}/edit").get_data(as_text=True)

    assert 'name="teamwork"' in page
    assert 'value="3.5"' in page


def test_add_form_asks_for_teamwork(client):
    assert 'name="teamwork"' in client.get("/").get_data(as_text=True)


def test_player_card_shows_teamwork(client, add_players):
    add_players([("Abel", 5, 9), ("Dawit", 5, 2)])

    page = client.get("/").get_data(as_text=True)

    abel_card = page.split("Abel")[1].split("Dawit")[0]
    assert "Teamwork" in abel_card and "9.0" in abel_card
