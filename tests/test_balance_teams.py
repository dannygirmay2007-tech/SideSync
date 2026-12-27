from dataclasses import dataclass

from balancing import balance_teams


# balance_teams only reads these four attributes, so a tiny stand-in works
# without a database. eq=False makes two players "the same" only if they are
# the same object, just like real database Player rows.
@dataclass(eq=False)
class FakePlayer:
    name: str
    athleticism: float
    technical: float
    football_iq: float


def make_player(name, rating):
    """A player with the same rating in all three attributes."""
    return FakePlayer(name, rating, rating, rating)


def names(team):
    return {player.name for player in team}


def test_every_player_lands_on_exactly_one_team():
    players = [make_player(name, rating) for name, rating in
               [("Abel", 7), ("Dawit", 4), ("Joseph", 9), ("Kevin", 5),
                ("Liam", 6), ("Sam", 3)]]

    team_a, team_b, _ = balance_teams(players)
    assert team_a is not None and team_b is not None

    assert len(team_a) == 3
    assert len(team_b) == 3
    assert names(team_a) | names(team_b) == names(players)
    assert names(team_a) & names(team_b) == set()


def test_two_stars_get_split_up():
    # Worked out by hand: the only fair split puts one 10 and one 2 on each team.
    star_1 = make_player("Star1", 10)
    star_2 = make_player("Star2", 10)
    weak_1 = make_player("Weak1", 2)
    weak_2 = make_player("Weak2", 2)

    team_a, team_b, best_diff = balance_teams([star_1, weak_1, star_2, weak_2])
    assert team_a is not None and team_b is not None

    stars_on_a = names(team_a) & {"Star1", "Star2"}
    stars_on_b = names(team_b) & {"Star1", "Star2"}
    assert len(stars_on_a) == 1
    assert len(stars_on_b) == 1
    assert best_diff == 0


def test_finds_the_perfect_split_among_six_players():
    # By hand: {10, 5, 1} vs {10, 5, 1} is the only split with equal averages.
    players = [make_player(name, rating) for name, rating in
               [("A", 10), ("B", 10), ("C", 5), ("D", 5), ("E", 1), ("F", 1)]]

    team_a, team_b, best_diff = balance_teams(players)
    assert team_a is not None and team_b is not None

    ratings_a = sorted(p.athleticism for p in team_a)
    ratings_b = sorted(p.athleticism for p in team_b)
    assert ratings_a == [1, 5, 10]
    assert ratings_b == [1, 5, 10]
    assert best_diff == 0
