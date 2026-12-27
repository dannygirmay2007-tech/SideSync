import random
from dataclasses import dataclass

import pytest

from balancing import balance, rating


# balance only reads these attributes, so a tiny stand-in works without a
# database. eq=False makes two players "the same" only if they are the same
# object, just like real database Player rows.
@dataclass(eq=False)
class FakePlayer:
    name: str
    athleticism: float
    technical: float
    football_iq: float
    teamwork: float | None = None  # not in the database until piece 2b


def make_player(name, rating):
    """A player with the same rating in all three database attributes."""
    return FakePlayer(name, rating, rating, rating)


def names(team):
    return {player.name for player in team}


def test_every_player_lands_on_exactly_one_team():
    players = [make_player(name, rating) for name, rating in
               [("Abel", 7), ("Dawit", 4), ("Joseph", 9), ("Kevin", 5),
                ("Liam", 6), ("Sam", 3)]]

    split = balance(players)

    assert len(split.team_a) == 3
    assert len(split.team_b) == 3
    assert names(split.team_a) | names(split.team_b) == names(players)
    assert names(split.team_a) & names(split.team_b) == set()


def test_two_stars_get_split_up():
    # Worked out by hand: the only fair split puts one 10 and one 2 on each team.
    star_1 = make_player("Star1", 10)
    star_2 = make_player("Star2", 10)
    weak_1 = make_player("Weak1", 2)
    weak_2 = make_player("Weak2", 2)

    split = balance([star_1, weak_1, star_2, weak_2])

    stars_on_a = names(split.team_a) & {"Star1", "Star2"}
    stars_on_b = names(split.team_b) & {"Star1", "Star2"}
    assert len(stars_on_a) == 1
    assert len(stars_on_b) == 1
    assert split.score == 0


def test_finds_the_perfect_split_among_six_players():
    # By hand: {10, 5, 1} vs {10, 5, 1} is the only split with equal averages.
    players = [make_player(name, rating) for name, rating in
               [("A", 10), ("B", 10), ("C", 5), ("D", 5), ("E", 1), ("F", 1)]]

    split = balance(players)

    assert sorted(p.athleticism for p in split.team_a) == [1, 5, 10]
    assert sorted(p.athleticism for p in split.team_b) == [1, 5, 10]
    assert split.score == 0


def test_star_is_not_carried_by_the_two_weakest():
    ratings = [9, 5, 5, 5, 4, 4, 3, 3]
    players = [make_player(f"P{i}", r) for i, r in enumerate(ratings)]

    split = balance(players)

    star_team = split.team_a if players[0] in split.team_a else split.team_b
    threes_with_star = [p for p in star_team if p.athleticism == 3]
    assert len(threes_with_star) < 2


def test_teamwork_counts_when_rated():
    # Identical except teamwork; listed so the first split tried pairs both 10s.
    t1 = FakePlayer("T1", 6, 6, 6, teamwork=10)
    x = FakePlayer("X", 6, 6, 6, teamwork=10)
    t2 = FakePlayer("T2", 6, 6, 6, teamwork=2)
    y = FakePlayer("Y", 6, 6, 6, teamwork=2)

    split = balance([t1, x, t2, y])

    assert sum(p.teamwork == 10 for p in split.team_a) == 1
    assert sum(p.teamwork == 10 for p in split.team_b) == 1


def test_missing_teamwork_uses_football_iq():
    p = FakePlayer("P", athleticism=3, technical=4, football_iq=8)
    assert rating(p, "teamwork") == 8


def test_players_with_the_same_name_are_both_placed():
    a = make_player("Joe", 5)
    b = make_player("Joe", 5)
    others = [make_player("Kim", 7), make_player("Lee", 3)]

    split = balance([a, b, *others])

    everyone = split.team_a + split.team_b
    assert sum(p is a for p in everyone) == 1
    assert sum(p is b for p in everyone) == 1


def test_odd_group_short_team_gets_stronger_players():
    players = [make_player(n, r) for n, r in
               [("A", 8), ("B", 6), ("C", 5), ("D", 4), ("E", 3)]]

    split = balance(players)

    short, long_ = sorted([split.team_a, split.team_b], key=len)
    assert (len(short), len(long_)) == (2, 3)

    def avg(team):
        return sum(p.athleticism for p in team) / len(team)

    assert avg(short) > avg(long_)
    assert split.neutral is None


def test_odd_group_neutral_mode_picks_the_middle_player():
    players = [make_player(n, r) for n, r in
               [("A", 8), ("B", 6), ("C", 5), ("D", 4), ("E", 3)]]

    split = balance(players, mode="neutral")

    assert split.neutral is players[2]          # rating 5 is the median
    assert len(split.team_a) == len(split.team_b) == 2
    assert players[2] not in split.team_a + split.team_b


def test_three_players_neutral_mode():
    players = [make_player(n, r) for n, r in [("A", 7), ("B", 5), ("C", 3)]]

    split = balance(players, mode="neutral")

    assert split.neutral is players[1]
    assert len(split.team_a) == len(split.team_b) == 1


def same_split(s1, s2):
    def ids(team):
        return frozenset(id(p) for p in team)
    return {ids(s1.team_a), ids(s1.team_b)} == {ids(s2.team_a), ids(s2.team_b)}


def test_mix_returns_a_different_but_still_fair_split():
    players = [make_player(f"P{i}", 6) for i in range(6)]   # every split scores 0

    best = balance(players)
    mixed = balance(players, mix=True, rng=random.Random(1))

    assert mixed.mixed is True
    assert not same_split(best, mixed)
    assert mixed.score <= best.score + max(best.score * 0.10, 0.05)


def test_mix_falls_back_to_best_when_nothing_is_close():
    players = [make_player(n, r) for n, r in
               [("Abel", 7), ("Dawit", 4), ("Joseph", 9), ("Kevin", 5),
                ("Liam", 6), ("Sam", 3)]]

    best = balance(players)
    mixed = balance(players, mix=True, rng=random.Random(1))

    assert mixed.mixed is False
    assert same_split(best, mixed)


def _brute_force_best_score(players, ghost=None):
    """The fairest score found the slow, obvious way, using split_score."""
    from itertools import combinations
    from balancing import split_score
    size = len(players) // 2
    return min(split_score(list(a), [p for p in players if p not in a], ghost)
               for a in combinations(players, size))


def test_fast_search_finds_the_same_best_score_as_brute_force():
    rng = random.Random(7)
    for n in (6, 7, 8, 9):
        players = [FakePlayer(f"P{i}", rng.randint(1, 10), rng.randint(1, 10),
                              rng.randint(1, 10), rng.choice([None, rng.randint(1, 10)]))
                   for i in range(n)]
        ghost = None
        if n % 2:
            from balancing import GHOST_FRACTION, WEIGHTS
            ghost = {a: GHOST_FRACTION * sum(rating(p, a) for p in players) / n
                     for a in WEIGHTS}
        assert balance(players).score == pytest.approx(
            _brute_force_best_score(players, ghost))


def test_22_players_in_a_few_seconds():
    # Spec: up to 22 players (11 a side) should take a few seconds.
    import time
    rng = random.Random(3)
    players = [make_player(f"P{i}", rng.randint(2, 10)) for i in range(22)]
    start = time.perf_counter()
    balance(players)
    assert time.perf_counter() - start < 5


def test_mix_never_repeats_the_split_on_screen():
    # [6, 6, 5, 5]: two perfect splits (6+5 vs 6+5), one bad one (6+6 vs 5+5).
    players = [make_player(n, r) for n, r in
               [("A", 6), ("B", 6), ("C", 5), ("D", 5)]]
    best = balance(players)

    first_mix = balance(players, mix=True, avoid=best.team_a,
                        rng=random.Random(1))
    second_mix = balance(players, mix=True, avoid=first_mix.team_a,
                         rng=random.Random(1))

    assert not same_split(first_mix, best)
    assert not same_split(second_mix, first_mix)
    assert second_mix.mixed is True
