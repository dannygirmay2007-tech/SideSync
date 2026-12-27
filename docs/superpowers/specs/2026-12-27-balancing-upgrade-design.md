# Balancing upgrade (piece 2a): design

Date: 2026-12-27 · Status: awaiting approval

## Intent

SideSync exists to make fair teams for a group that plays together regularly.
Today the balancing only matches team *averages*, so it can call a team of one
star plus weak players "fair", it can't handle odd numbers, and the same group
always gets the exact same teams. This upgrade fixes what "fair" means without
changing how the app is used.

## Goals

1. **Four ratings with new weights** (Danny's call): technical 35%, football IQ 25%,
   teamwork 20%, athleticism 20%. Teamwork is split out of football IQ, which used
   to cover it.
2. **No "one star plus weak players" teams.** Besides comparing averages, compare
   the teams player-by-player in order of overall strength (best vs best, 2nd vs
   2nd, ...) and penalize big gaps, so stars are split and both teams have a
   similar mix.
3. **Odd numbers.** Default: uneven teams (e.g. 5v4) where the short team gets
   stronger players to make up for the missing player. Option: even teams plus one
   neutral player, chosen on the results page.
4. **"Mix it up" button.** Generate Teams always returns the most balanced split.
   Mix it up returns a random different split whose score is within a small margin
   of the best. If no other split is close enough, say so instead of returning a
   lopsided one.

## Non-goals (this piece)

- Adding teamwork to the database and forms (piece 2b).
- Game-day screen, private ratings and "Show ratings" switch (pieces 3–4).
- Visual redesign, phone access, putting the app online.
- Learning ratings from game scores; positions such as goalkeeper (parked).

## Anti-goals

- Mix it up must never return a clearly unfair split just to be different.
- Generating must feel quick for normal groups: up to 22 players in a few
  seconds. *(Amended while planning: a plain-Python prototype of the new scoring
  took ~6–10 s for 23 players, 11 a side plus one. Danny said speed isn't a
  worry, so we keep the code simple: no extra libraries or speed tricks, and 23
  players may take ~10 s.)*

## Constraints

- Keep Flask, SQLite and the current routes; `generate_teams` keeps working with
  the existing Generate Teams form.
- Keep "try every split" as the search (see Approaches).
- Test-first; the piece 1 tests must keep passing.

## Approaches

| Approach | Trade-off | Decision |
|---|---|---|
| **A. Try every split, upgrade the scoring** | Guaranteed best split under the scoring; builds on existing code and tests; fast enough for ≤ 23 players | **Chosen** |
| B. Snake draft | Fast, but ignores the four ratings and isn't the fairest split | Rejected |
| C. Heuristic search (e.g. random restarts) | Only needed for very large groups; adds complexity for no benefit | Rejected |

## Decided by Danny

- Ratings: technical > football IQ > teamwork = athleticism, at 35/25/20/20.
- Default to the most balanced split; Mix it up gives variety on request.
- Odd numbers lean toward uneven teams with a stronger short team; neutral is an
  option, because people don't like playing neutral.
- Max group size is 11 a side.

## Left to the builder (Claude's calls, to confirm or tune with tests)

- **Teamwork before piece 2b:** players have no teamwork rating yet, so until 2b
  ships, teamwork falls back to the player's football IQ.
- **Player-by-player term:** "overall strength" is the weighted sum of the four
  ratings; the gap penalty's weight is tuned so test rosters like
  `9,4,3,3 vs 5,5,5,4` are rejected in favour of an evenly shaped split.
- **Short-team boost:** the short team is treated as if it had an extra "ghost"
  player worth a fraction of the group's average strength (start at 50%, tune with
  tests).
- **Neutral player:** the player whose overall strength is closest to the group
  median; shown as "Neutral" on the results page.
- **Mix it up margin:** start at 10% of the best score (with a small absolute
  floor so a perfect 0 still allows variety), tune with tests.
- **Existing odd-number bug:** the current shortcut that skips mirror-image splits
  (`selected_players[0] not in team_a`) is only valid for even teams and must not
  be used for odd ones.
- **UI:** minimal: a Mix it up button and, for odd groups, a "Use a neutral
  instead" link on the results page, both re-submitting the same players. Styling
  waits for the redesign.
