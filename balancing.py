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


def _all_splits(players, ghost=None):
    """Yield every possible split as a Split, each matchup once."""
    team_a_size = len(players) // 2
    same_size = len(players) % 2 == 0
    for team_a in combinations(players, team_a_size):
        # With equal team sizes, {A} vs {B} and {B} vs {A} are the same
        # matchup, so only keep the version where the first player is on A.
        # (With uneven sizes there are no mirror images to skip.)
        if same_size and players[0] not in team_a:
            continue
        team_b = [p for p in players if p not in team_a]
        yield Split(list(team_a), team_b, split_score(team_a, team_b, ghost))


def balance(players, mode="uneven", mix=False, rng=None):
    """Find the fairest split of the players into two teams.

    mode: for odd numbers, "uneven" (e.g. 5v4) or "neutral".
    mix:  return a different, almost-as-fair split instead of the best.
    rng:  random number generator for mix (tests pass a seeded one).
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
    fairest = heapq.nsmallest(KEEP_FAIREST, _all_splits(players, ghost),
                              key=lambda split: split.score)
    chosen = fairest[0]

    if mix:
        # "Almost as fair": within 10% of the best score, or within a small
        # fixed amount so a perfect score of 0 still allows some variety.
        limit = chosen.score + max(chosen.score * MIX_MARGIN, MIX_FLOOR)
        alternatives = [s for s in fairest[1:] if s.score <= limit]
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


def balance_teams(selected_players):
    """
    Finds the most balanced possible split of the selected players.

    Args:
        selected_players: List of Player objects

    Returns:
        best_a_team: Best Team A
        best_b_team: Best Team B
        best_diff: Balance penalty for the matchup
    """

    possible_team_as = combinations(
        selected_players,
        len(selected_players) // 2
    )

    best_diff = None
    best_a_team = None
    best_b_team = None

    for team_a in possible_team_as:

        # Ignore duplicate matchups where Team A and Team B are just flipped
        if selected_players[0] not in team_a:
            continue

        team_b = [
            player
            for player in selected_players
            if player not in team_a
        ]

        team_a_iq_total = 0
        team_a_tech_total = 0
        team_a_athleticism_total = 0

        team_b_iq_total = 0
        team_b_tech_total = 0
        team_b_athleticism_total = 0

        for player in team_a:
            team_a_iq_total += player.football_iq
            team_a_tech_total += player.technical
            team_a_athleticism_total += player.athleticism

        for player in team_b:
            team_b_iq_total += player.football_iq
            team_b_tech_total += player.technical
            team_b_athleticism_total += player.athleticism

        team_a_iq_avg = team_a_iq_total / len(team_a)
        team_a_tech_avg = team_a_tech_total / len(team_a)
        team_a_athleticism_avg = team_a_athleticism_total / len(team_a)

        team_b_iq_avg = team_b_iq_total / len(team_b)
        team_b_tech_avg = team_b_tech_total / len(team_b)
        team_b_athleticism_avg = team_b_athleticism_total / len(team_b)

        iq_diff = abs(team_a_iq_avg - team_b_iq_avg) * 0.45
        tech_diff = abs(team_a_tech_avg - team_b_tech_avg) * 0.35
        athleticism_diff = (
            abs(team_a_athleticism_avg - team_b_athleticism_avg) * 0.20
        )

        total_diff = iq_diff + tech_diff + athleticism_diff

        if best_diff is None or total_diff < best_diff:
            best_diff = total_diff

            # Keep the Player objects so the template can use player.name,
            # player.technical, etc.
            best_a_team = team_a
            best_b_team = team_b

    return best_a_team, best_b_team, best_diff
