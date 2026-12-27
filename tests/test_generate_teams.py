def post_ids(client, ids, **extra):
    return client.post("/generate-teams",
                       data={"player_ids": [str(i) for i in ids], **extra})


def test_odd_group_makes_teams(client, add_players):
    ids = add_players([("Abel", 7), ("Dawit", 4), ("Joseph", 9),
                       ("Kevin", 5), ("Liam", 6)])

    page = post_ids(client, ids).get_data(as_text=True)

    for name in ["Abel", "Dawit", "Joseph", "Kevin", "Liam"]:
        assert name in page
    assert "Uneven players" not in page


def test_neutral_mode_shows_the_neutral_player(client, add_players):
    ids = add_players([("A", 8), ("B", 6), ("C", 5), ("D", 4), ("E", 3)])

    page = post_ids(client, ids, mode="neutral").get_data(as_text=True)

    assert "Neutral: C" in page


def test_mix_with_no_close_alternative_says_so(client, add_players):
    ids = add_players([("Abel", 7), ("Dawit", 4), ("Joseph", 9),
                       ("Kevin", 5), ("Liam", 6), ("Sam", 3)])

    page = post_ids(client, ids, mix="1").get_data(as_text=True)

    assert "No other split is close enough to fair" in page


def test_deleted_player_id_is_ignored(client, add_players):
    ids = add_players([("A", 8), ("B", 6), ("C", 5), ("D", 4)])

    response = post_ids(client, ids + [999])
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Not enough players" not in page
    assert "Uneven players" not in page
    for name in ["A", "B", "C", "D"]:
        assert f"<h3>{name}</h3>" in page


def test_results_page_has_mix_button(client, add_players):
    ids = add_players([("A", 8), ("B", 6), ("C", 5), ("D", 4)])

    assert "Mix it up" in post_ids(client, ids).get_data(as_text=True)
