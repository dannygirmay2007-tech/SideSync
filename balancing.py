import heapq
import random
from dataclasses import dataclass
from itertools import combinations

# How much each rating counts toward a fair split (Danny's call; sums to 1).
WEIGHTS = {
    "technical": 0.35,
    "football_iq": 0.25,
    "teamwork": 0.20,
    "athleticism": 0.20,
}

# How strongly to penalize teams that are built differently, e.g. one star
# carrying the weakest players while the other team is all medium players.
RANK_WEIGHT = 1.5

# For odd numbers: the short team is treated as having an extra player worth
# this fraction of an average player.
GHOST_FRACTION = 0.5

# Mix it up: pick a random split scoring within max(best * MIX_MARGIN,
# MIX_FLOOR) of the best one, from the KEEP_FAIREST fairest splits.
MIX_MARGIN = 0.10
MIX_FLOOR = 0.05
KEEP_FAIREST = 50


def rating(player, attribute):
    """One of a player's ratings. Until teamwork is saved in the database
    (piece 2b), a missing teamwork rating falls back to football IQ, which
    used to cover teamwork."""
    if attribute == "teamwork":
        teamwork = getattr(player, "teamwork", None)
        if teamwork is None:
            return float(player.football_iq)
        return float(teamwork)
    return float(getattr(player, attribute))


def overall_strength(player):
    """A single number for how good a player is overall: the weighted sum."""
    return sum(weight * rating(player, attribute)
               for attribute, weight in WEIGHTS.items())


def split_score(team_a, team_b, ghost=None):
    """How unfair a split is. 0 is perfect; lower is fairer.

    Two parts:
    1. For each rating, the gap between the team averages, times its weight.
    2. The teams compared player by player (best vs best, 2nd vs 2nd, ...),
       so a team shouldn't be one star plus the weakest players.

    ghost: for uneven teams, extra rating values added to the shorter team's
    averages, as if it had one more (weaker) player. Used for odd numbers.
    """
    score = 0.0
    for attribute, weight in WEIGHTS.items():
        values_a = [rating(p, attribute) for p in team_a]
        values_b = [rating(p, attribute) for p in team_b]
        if ghost is not None:
            if len(values_a) < len(values_b):
                values_a.append(ghost[attribute])
            elif len(values_b) < len(values_a):
                values_b.append(ghost[attribute])
        average_a = sum(values_a) / len(values_a)
        average_b = sum(values_b) / len(values_b)
        score += weight * abs(average_a - average_b)

    ranked_a = sorted(map(overall_strength, team_a), reverse=True)
    ranked_b = sorted(map(overall_strength, team_b), reverse=True)
    gaps = [abs(a - b) for a, b in zip(ranked_a, ranked_b)]  # stops at shorter
    score += RANK_WEIGHT * sum(gaps) / len(gaps)
    return score


@dataclass
class Split:
    """One way of dividing the players into two teams."""
    team_a: list
    team_b: list
    score: float
    neutral: object | None = None  # the neutral player, if there is one
    mixed: bool = False            # True when Mix it up found a different split


def _fairest_splits(players, ghost, keep):
    """Score every possible split and return the `keep` fairest, best first.

    Same scoring as split_score (a test checks they agree), but each player's
    ratings and overall strength are worked out once up front instead of
    once per split: 22 players have about 350,000 splits.
    """
    # Strongest first. combinations() keeps this order, so every team below
    # is already sorted by strength and the player-by-player comparison
    # needs no sorting.
    players = sorted(players, key=overall_strength, reverse=True)
    count = len(players)
    size_a = count // 2           # team A is the short team when sizes differ
    size_b = count - size_a
    everyone = range(count)

    columns = [[rating(p, attribute) for p in players] for attribute in WEIGHTS]
    totals = [sum(column) for column in columns]
    weights = list(WEIGHTS.values())
    extras = [ghost[attribute] for attribute in WEIGHTS] if ghost else [0.0] * 4
    use_ghost = ghost is not None and size_a < size_b
    strengths = [overall_strength(p) for p in players]

    def score(team_a):
        in_a = set(team_a)
        team_b = [i for i in everyone if i not in in_a]
        result = 0.0
        for column, total, weight, extra in zip(columns, totals, weights, extras):
            sum_a = sum(map(column.__getitem__, team_a))
            if use_ghost:
                average_a = (sum_a + extra) / (size_a + 1)
            else:
                average_a = sum_a / size_a
            average_b = (total - sum_a) / size_b
            result += weight * abs(average_a - average_b)
        gaps = [abs(strengths[i] - strengths[j]) for i, j in zip(team_a, team_b)]
        return result + RANK_WEIGHT * sum(gaps) / len(gaps)

    # With equal team sizes, {A} vs {B} and {B} vs {A} are the same matchup,
    # so only keep the version where player 0 is on team A. (With uneven
    # sizes there are no mirror images to skip.)
    same_size = size_a == size_b
    scored = ((score(team_a), team_a)
              for team_a in combinations(everyone, size_a)
              if not same_size or team_a[0] == 0)
    fairest = heapq.nsmallest(keep, scored, key=lambda pair: pair[0])

    splits = []
    for split_score_value, team_a in fairest:
        in_a = set(team_a)
        splits.append(Split([players[i] for i in team_a],
                            [players[i] for i in everyone if i not in in_a],
                            split_score_value))
    return splits


def balance(players, mode="uneven", mix=False, rng=None, avoid=None):
    """Find the fairest split of the players into two teams.

    mode:  for odd numbers, "uneven" (e.g. 5v4) or "neutral".
    mix:   return a different, almost-as-fair split instead of the best.
    rng:   random number generator for mix (tests pass a seeded one).
    avoid: for mix, the players on one team of the split currently on
           screen, so Mix it up never shows the same teams twice in a row.
           Defaults to the best split.
    """
    players = list(players)
    if len(players) < 2:
        raise ValueError("Need at least 2 players to make teams")

    neutral = None
    ghost = None
    if len(players) % 2 == 1:
        if mode == "neutral":
            # The most middle-rated player sits out of the split, so neither
            # team gets a big boost from having them.
            neutral = _most_middle_player(players)
            players = [p for p in players if p is not neutral]
        else:
            # Uneven teams: the short team counts as having one extra player
            # worth GHOST_FRACTION of an average player, so the balancing
            # gives it stronger real players to make up for being one short.
            ghost = {
                attribute: GHOST_FRACTION
                * sum(rating(p, attribute) for p in players) / len(players)
                for attribute in WEIGHTS
            }

    # One pass over every split, keeping only the fairest few (sorted, best
    # first). The best is the answer; the rest are candidates for Mix it up.
    fairest = _fairest_splits(players, ghost, KEEP_FAIREST)
    chosen = fairest[0]

    if mix:
        # "Almost as fair": within 10% of the best score, or within a small
        # fixed amount so a perfect score of 0 still allows some variety.
        limit = chosen.score + max(chosen.score * MIX_MARGIN, MIX_FLOOR)
        on_screen = frozenset(id(p) for p in (avoid if avoid is not None
                                              else chosen.team_a))

        def is_on_screen(split):
            return on_screen in (frozenset(id(p) for p in split.team_a),
                                 frozenset(id(p) for p in split.team_b))

        # Any almost-as-fair split except the one already showing, so
        # repeated clicks keep changing the teams (the best split counts too).
        alternatives = [s for s in fairest
                        if s.score <= limit and not is_on_screen(s)]
        if alternatives:
            chosen = (rng or random.Random()).choice(alternatives)
            chosen.mixed = True
        # No alternative close enough: keep the best (mixed stays False).

    chosen.neutral = neutral
    return chosen


def _most_middle_player(players):
    """The player whose overall strength is closest to the group's median."""
    strengths = sorted(overall_strength(p) for p in players)
    median = strengths[len(strengths) // 2]  # odd group, so a real middle value
    return min(players, key=lambda p: abs(overall_strength(p) - median))
