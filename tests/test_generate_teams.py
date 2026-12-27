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


def team_a_names(page, all_names):
    """Names shown in the Team A column (everything before the VS badge)."""
    team_a_html = page.split('class="versus"')[0]
    return {name for name in all_names if f"<h3>{name}</h3>" in team_a_html}


def test_mix_it_up_changes_the_teams_on_screen(client, add_players):
    # [6, 6, 5, 5]: the two perfect splits are A+C vs B+D and A+D vs B+C.
    ids = add_players([("A", 6), ("B", 6), ("C", 5), ("D", 5)])
    a, _, _, d = ids

    # On screen: A+D vs B+C (not the split the app ranks first).
    page = post_ids(client, ids, mix="1",
                    current_team_a=[str(a), str(d)]).get_data(as_text=True)

    shown = team_a_names(page, ["A", "B", "C", "D"])
    assert shown not in ({"A", "D"}, {"B", "C"})   # not the split we came from
    assert 'name="current_team_a"' in page          # next click can skip this one


def test_saved_teamwork_changes_the_split(client, add_players):
    # Identical except teamwork; added so the first split tried pairs both 10s.
    ids = add_players([("T1", 6, 10), ("X", 6, 10), ("T2", 6, 2), ("Y", 6, 2)])

    page = post_ids(client, ids).get_data(as_text=True)

    shown = team_a_names(page, ["T1", "X", "T2", "Y"])
    assert len(shown & {"T1", "X"}) == 1


def test_results_page_shows_each_players_teamwork(client, add_players):
    ids = add_players([("A", 6, 9.5), ("B", 6, 2.5)])

    page = post_ids(client, ids).get_data(as_text=True)

    assert "Teamwork <strong>9.5</strong>" in page
    assert "Teamwork <strong>2.5</strong>" in page
