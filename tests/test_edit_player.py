MISSING_ID = 999  # the test database starts empty, so no player has this id


def test_editing_a_missing_player_goes_back_home(client):
    response = client.get(f"/players/{MISSING_ID}/edit")

    assert response.status_code == 302  # 302 = "redirect"
    assert response.headers["Location"] == "/"


def test_saving_a_missing_player_goes_back_home(client):
    response = client.post(f"/players/{MISSING_ID}/edit", data={
        "player_name": "Ghost",
        "athleticism": "5",
        "technical": "5",
        "football_iq": "5",
    })

    assert response.status_code == 302
    assert response.headers["Location"] == "/"
