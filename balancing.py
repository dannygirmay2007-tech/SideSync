from itertools import combinations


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
