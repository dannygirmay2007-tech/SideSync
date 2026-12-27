# Teamwork rating (piece 2b): design

Date: 2026-12-27 · Status: awaiting approval

## Intent

Danny thinks teamwork matters as much as skill: "a trash player with good
teamwork is just as good if not better than a player with no teamwork."
The balancing already weighs teamwork at 20% (piece 2a), but there is nowhere
to enter it, so it borrows each player's football IQ. This piece gives
teamwork its own rating everywhere a player appears.

## Goals

1. Every player has a **teamwork** rating, 1–10 in half points, like the
   other three.
2. **Add Player** (home page) asks for teamwork and saves the player to the
   database again.
3. **Edit player** shows and updates teamwork.
4. **Player cards** (home page) and the **results page** show teamwork next
   to the other ratings, in this order: Athleticism, Technical, Football IQ,
   Teamwork.
5. The balancing uses the saved teamwork rating.

## Non-goals

- Game-day screen and removing the separate roster (piece 3).
- Private ratings and the "Show ratings" switch (piece 4).
- Visual redesign, phone access, putting the app online.
- A migration tool (see Approaches; parked until real players exist).

## Constraints

- Keep Flask, SQLite, plain HTML forms. Test-first; existing tests keep
  passing.
- Commit messages carry no Claude attribution.

## Approaches

**Database change**

| Approach | Trade-off | Decision |
|---|---|---|
| **A. Start the database fresh** | No code; existing rows are lost | **Chosen**: Danny said the 4 saved players are placeholders |
| B. Add-the-column-if-missing code at start-up | Keeps rows; becomes a pile of one-off fixes | Rejected |
| C. Flask-Migrate (versioned migrations) | The standard way; new tool to learn | Parked until real players are saved |

**Danny's uncommitted index.html experiment** (its JavaScript takes over the
Add Player form, so nothing reaches the database)

| Approach | Trade-off | Decision |
|---|---|---|
| **A. Commit it to branch `roster-experiment`, restore the home page** | Nothing lost; Add Player works again | **Chosen** (Claude's call; Danny handed over the how) |
| B. Do piece 3 first | Changes the agreed order | Rejected |
| C. Leave it, add teamwork only to Edit | Adding players stays broken | Rejected |

## Decided by Danny

- Teamwork is its own rating, split out of football IQ; weights stay at
  technical 35, football IQ 25, teamwork 20, athleticism 20.
- The saved players are placeholders and can be thrown away.

## Left to the builder (Claude's calls)

- **Required, like the others:** the `teamwork` column is `nullable=False`
  and the form field is required, with the same `min="1" max="10" step="0.5"`
  as the other ratings. With a fresh database every player has one.
- **Keep the balancing's fallback** (missing teamwork uses football IQ). It
  costs nothing and keeps `balancing.py` independent of the database.
- **Fresh database:** delete `instance/sidesync.db` (git-ignored, so it is not
  in Git); `db.create_all()` rebuilds it with the new column on the next start.
- **Experiment branch:** `git switch -c roster-experiment`, commit
  `templates/index.html`, `git switch master`. Master's index.html is then the
  last committed version.
- **README:** mention the four ratings.
- **Tests:** add-player saves teamwork; edit updates teamwork; cards and
  results page show it; a saved teamwork rating changes which split the
  results page shows.
