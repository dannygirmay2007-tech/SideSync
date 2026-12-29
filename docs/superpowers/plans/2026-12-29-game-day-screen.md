# Game-day Screen Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remember who's here between page loads, so game day is tick → generate → play, with a quick add-a-newcomer form and rating hints.

**Architecture:** A new `is_here` Boolean column on `Player` is the single source of truth. A small POST route saves one tick (called by a few lines of plain JavaScript on each checkbox change); Generate Teams also saves exactly the ticked set, so the result is right even without JavaScript. On startup, `upgrade_schema(engine)` adds the column to an older database instead of requiring a delete.

**Tech Stack:** Flask, Flask-SQLAlchemy, SQLite, Jinja, plain JavaScript (`fetch`), pytest.

**Spec:** `docs/superpowers/specs/2026-12-29-game-day-screen-design.md`

## Global Constraints

- Ticks stay until changed; a **Clear** button unticks everyone.
- Whatever is ticked when Generate Teams is pressed is what gets balanced and saved.
- Upgrading must keep every saved player (no "delete your database" step for this change).
- Hints, exact copy: Athleticism "Speed, stamina, strength" · Technical "Touch, passing, dribbling, shooting" · Football IQ "Reads the game, positioning, decisions" · Teamwork "Passes, talks, tracks back, doesn't hog the ball".
- New elements reuse the existing CSS look (redesign is piece 5). No new dependencies.
- Commits carry no Co-Authored-By or other Claude attribution.

## Review Focus

1. An older `sidesync.db` (has `teamwork`, no `is_here`) keeps its players and the home page loads. Test in Task 1 (`test_upgrade_schema_adds_is_here_and_keeps_players`).
2. A tick for a player id that no longer exists (deleted in another tab) returns 404 and changes nothing. Test in Task 1.
3. Generating with a stale id in the form (deleted player) still saves the others' ticks and unticks everyone not sent. Test in Task 1.
4. Each checkbox shows its *own* player's saved state, not a neighbour's. Test in Task 2 uses one ticked and one unticked player.
5. The add form stays usable with no players yet (fold-out open). Test in Task 2.

---

### Task 1: Remember who's here (model, upgrade, routes)

**Files:**
- Modify: `app.py`
- Test: `tests/test_game_day.py` (new)

**Interfaces:**
- Produces: `Player.is_here: bool` (column `is_here`, `nullable=False`, `default=False`, `server_default="0"`); `upgrade_schema(engine) -> None` in `app.py`; route `POST /players/<int:player_id>/here` (form field `here`: `"1"` ticks, anything else unticks; returns `204`, or `404` for an unknown id); route `POST /here/clear` (redirects to `/`); `generate_teams` sets `is_here = (id in player_ids)` for every player before balancing; `home` POST saves a new player with `is_here=True`.

- [ ] **Step 1: Write the failing tests** in `tests/test_game_day.py` (helper `here_names()` returns the sorted names with `is_here` True):

```python
def test_tick_saves_here(client, add_players):
    abel, = add_players([("Abel", 5)])
    assert client.post(f"/players/{abel}/here", data={"here": "1"}).status_code == 204
    assert here_names() == ["Abel"]
    client.post(f"/players/{abel}/here", data={"here": "0"})
    assert here_names() == []

def test_tick_for_missing_player_is_404(client, add_players):
    add_players([("Abel", 5)])
    assert client.post("/players/999/here", data={"here": "1"}).status_code == 404
    assert here_names() == []

def test_generate_saves_exactly_the_ticked_players(client, add_players):
    a, b, c = add_players([("Abel", 5), ("Ben", 5), ("Cal", 5)])
    client.post(f"/players/{a}/here", data={"here": "1"})
    client.post("/generate-teams", data={"player_ids": [str(b), str(c), "999"]})
    assert here_names() == ["Ben", "Cal"]

def test_new_player_starts_ticked(client):
    client.post("/", data={"player_name": "Joseph", "athleticism": "6", "technical": "7",
                           "football_iq": "8", "teamwork": "7.5"})
    assert here_names() == ["Joseph"]

def test_clear_unticks_everyone(client, add_players):
    a, b = add_players([("Abel", 5), ("Ben", 5)])
    for pid in (a, b):
        client.post(f"/players/{pid}/here", data={"here": "1"})
    assert client.post("/here/clear").status_code == 302
    assert here_names() == []

def test_upgrade_schema_adds_is_here_and_keeps_players(tmp_path):
    # Build a pre-piece-3 players table (no is_here) in a throwaway file.
    engine = sqlalchemy.create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE players (id INTEGER PRIMARY KEY, name VARCHAR(15) NOT NULL, "
                          "athleticism FLOAT NOT NULL, technical FLOAT NOT NULL, "
                          "football_iq FLOAT NOT NULL, teamwork FLOAT NOT NULL)"))
        conn.execute(text("INSERT INTO players VALUES (1, 'Ace', 5, 5, 5, 5)"))
    upgrade_schema(engine)
    upgrade_schema(engine)  # running it again is harmless
    with engine.connect() as conn:
        assert conn.execute(text("SELECT name, is_here FROM players")).all() == [("Ace", 0)]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/test_game_day.py -q`
Expected: collection error `ImportError: cannot import name 'upgrade_schema'`; after a stub, the route tests fail with 404/405 and `AttributeError` on `is_here`.

- [ ] **Step 3: Implement** in `app.py`: the column; `upgrade_schema(engine)` using `sqlalchemy.inspect(engine)` — if the `players` table exists and lacks `is_here`, run `ALTER TABLE players ADD COLUMN is_here BOOLEAN NOT NULL DEFAULT 0` inside `engine.begin()`; call it right after `db.create_all()` with `db.engine`. Routes `set_here` (uses `db.session.get`, `abort(404)` when missing, returns `("", 204)`) and `clear_here` (`db.update(Player).values(is_here=False)`). In `generate_teams`, before the "Not enough players" check, update every player's `is_here` to whether its id is in `player_ids`, then commit. In `home` POST, pass `is_here=True`.

- [ ] **Step 4: Run the whole suite**

Run: `.venv\Scripts\python.exe -m pytest -q`
Expected: all pass (31 existing + 6 new = 37).

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_game_day.py
git commit -m "Remember who's here between page loads" -- app.py tests/test_game_day.py
```

---

### Task 2: Game-day screen (template, hints, JavaScript), README, manual check

**Files:**
- Modify: `templates/index.html`, `templates/edit_player.html`, `templates/generate_teams.html`, `static/style.css`, `README.md`
- Test: `tests/test_game_day.py`

**Interfaces:**
- Consumes: `Player.is_here`, `POST /players/<id>/here`, `POST /here/clear` (Task 1).
- Produces: home template variable `here_count: int` (number of players with `is_here`); checkbox `checked` when `player.is_here`; each checkbox carries `data-here-url="{{ url_for('set_here', player_id=player.id) }}"`; element `id="here-count"` holding the number.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_game_day.py`; helper `checkbox_tag(html, player_id)` returns the `<input ...>` tag text whose `value="<id>"` is in it):

```python
def test_home_ticks_only_players_who_are_here(client, add_players):
    a, b = add_players([("Abel", 5), ("Ben", 5)])
    client.post(f"/players/{a}/here", data={"here": "1"})
    html = client.get("/").get_data(as_text=True)
    assert "checked" in checkbox_tag(html, a)
    assert "checked" not in checkbox_tag(html, b)

def test_home_shows_how_many_are_here(client, add_players):
    a, b, c = add_players([("Abel", 5), ("Ben", 5), ("Cal", 5)])
    for pid in (a, b):
        client.post(f"/players/{pid}/here", data={"here": "1"})
    html = client.get("/").get_data(as_text=True)
    assert re.search(r'id="here-count"[^>]*>\s*2\s*<', html)

def test_home_has_clear_button_and_no_even_number_text(client, add_players):
    add_players([("Abel", 5)])
    html = client.get("/").get_data(as_text=True)
    assert 'action="/here/clear"' in html
    assert "even number" not in html

def test_add_and_edit_forms_show_rating_hints(client, add_players):
    pid, = add_players([("Abel", 5)])
    for page in ("/", f"/players/{pid}/edit"):
        html = client.get(page).get_data(as_text=True)
        for hint in ("Speed, stamina, strength", "Touch, passing, dribbling, shooting",
                     "Reads the game, positioning, decisions",
                     "Passes, talks, tracks back, doesn&#39;t hog the ball"):
            assert hint in html

def test_add_form_is_open_when_there_are_no_players(client):
    html = client.get("/").get_data(as_text=True)
    assert re.search(r"<details[^>]*\bopen\b", html)
```

(If the hint is written literally in the template, Jinja does not escape it: assert the raw `doesn't` instead of `&#39;` — whichever the template produces, assert what a browser shows.)

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/test_game_day.py -q`
Expected: the 5 new tests FAIL (no `checked`, no `here-count`, "even number" present, no hints, no `<details>`).

- [ ] **Step 3: Implement**
  - `app.py` `home` GET: pass `here_count`.
  - `index.html`: header count shows `here_count` "here" out of `player_count`; Step 1 heading "Who's here" with copy "Tick who showed up, then generate. Odd numbers are fine."; a Clear form (`POST /here/clear`, secondary button) beside Generate; the add form moves above the player grid inside `<details class="add-player-panel" {% if not players %}open{% endif %}>` with `<summary>+ Add someone new</summary>`; each rating label gets `<small class="field-hint">…</small>` with the exact hint; checkboxes get `checked` and `data-here-url`.
  - Script at the end of `index.html`: on each `.player-checkbox` `change`, `fetch(box.dataset.hereUrl, {method: "POST", body: new URLSearchParams({here: box.checked ? "1" : "0"})})` and set `#here-count` to the number of checked boxes. No other JavaScript.
  - `edit_player.html`: the same four hints.
  - `generate_teams.html`: "← Back to Players" → "← Change who's here".
  - `style.css`: `.field-hint` (small, muted, using existing colors) and a `summary` style for the fold-out; nothing else.
  - `README.md`: describe game day (ticks remembered, Clear, add someone new starts ticked, Mix it up for the next game); the upgrade adds `is_here` automatically.

- [ ] **Step 4: Run the whole suite**

Run: `.venv\Scripts\python.exe -m pytest -q`
Expected: 42 passed.

- [ ] **Step 5: Manual check.** Start the app on a throwaway database (`SIDESYNC_DATABASE_URI` pointing into the scratchpad). Add 4 players through the fold-out (each starts ticked, count says 4), untick one (count 3, survives a reload), Generate Teams (3 players balanced), "← Change who's here" (same 3 ticked), add a late arrival (now 4 ticked), Clear (0 ticked). Expected: no errors, ticks survive every reload.

- [ ] **Step 6: Commit**

```bash
git commit -m "Game-day screen: remembered ticks, quick add, rating hints" -- app.py templates/index.html templates/edit_player.html templates/generate_teams.html static/style.css README.md tests/test_game_day.py
```
