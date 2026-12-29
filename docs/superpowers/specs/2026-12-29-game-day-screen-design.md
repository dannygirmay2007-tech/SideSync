# Game-day screen (piece 3): design

## Intent

SideSync is for a regular group: mostly the same people every week. On game day
the organizer opens the app, ticks who showed up, and generates teams. After a
game ends (say 5-0) they make new teams, often with a late arrival added. Today
every tick is lost whenever the page reloads (adding a newcomer, coming back
from the results page), so each new game means re-ticking everyone. Piece 3
makes game day take seconds.

## Goals

- **Ticks are remembered** until changed (Danny picked option A). Next week the
  app opens with last week's group ticked; the organizer unticks who's missing.
- A **Clear** button unticks everyone.
- Ticks survive adding a newcomer, editing a player, generating teams and
  coming back from the results page.
- **Adding a newcomer is quick:** the add form sits above the player list, and
  a newly added player starts ticked (they just showed up).
- The page shows **how many are ticked**.
- Each rating on the add and edit forms gets a **one-line hint**, so IQ and
  teamwork are rated consistently:
  - Athleticism: speed, stamina, strength
  - Technical: touch, passing, dribbling, shooting
  - Football IQ: reads the game, positioning, decisions
  - Teamwork: passes, talks, tracks back, doesn't hog the ball
- The outdated "Choose an even number of players" text goes.

## Non-goals

- Hiding ratings and the balance score (piece 4).
- The full redesign (piece 5). New elements reuse the current style.
- Anything for more than 11 a side; positions; recording scores.

## Anti-goals

- A tick must never silently fail to count: whatever is ticked when Generate
  Teams is pressed is what gets balanced, even if the browser's instant save
  failed.
- Upgrading must not wipe the organizer's saved players.

## Approaches (where the ticks live)

| Approach | Trade-off | Verdict |
|---|---|---|
| **A. A "here" flag on each player in the database** | Survives closing the browser, any device sees it; needs one new column | ✅ Picked |
| B. The browser's local storage (JavaScript only) | No database change, but lost if the phone's browser data is cleared, and it's a second place the truth lives | ❌ |
| C. A Flask session cookie | Lasts only as long as the cookie; awkward to update per tick | ❌ |

## Decided

- Option A, ticks stay until changed, Clear button (Danny).
- Late arrivals join a team at random mid-game; the app does nothing then.
  After the game the organizer adds them and generates again (Danny).
- "Next game" = the existing **Mix it up** (fresh, still-fair teams that skip
  the ones on screen) plus coming back home to change who's here.
- Keep the four categories and weights; add the hints (Danny agreed).

## Left to the builder (my calls)

1. **Upgrade without deleting the database:** on startup the app adds the new
   column to an older `players` table (SQLite `ALTER TABLE ... ADD COLUMN ...
   DEFAULT 0`), keeping every saved player.
2. **Instant save with a tiny bit of JavaScript:** ticking a box sends one small
   request that saves it. Generate Teams also saves exactly the ticked set, so
   without JavaScript (or if a save fails) the result is still right.
3. **The add form is a fold-out "+ Add someone new"** (HTML `<details>`), open
   automatically when there are no players yet, so the screen stays short.
4. The results page's "← Back to Players" becomes "← Change who's here".
