# Teamwork Rating (piece 2b) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give teamwork its own saved rating, entered on the add and edit forms and shown on player cards and the results page.

**Architecture:** Add a `teamwork` column to the `Player` model and read/write it in the `home` (add) and `edit_player` routes. `balancing.py` already reads `player.teamwork`, so the balancing picks it up with no change. The database is rebuilt fresh, and Danny's index.html experiment moves to its own branch first.

**Tech Stack:** Python 3, Flask 3.1, Flask-SQLAlchemy 3.1, SQLite, Jinja templates, pytest 9.

**Spec:** `docs/superpowers/specs/2026-12-27-teamwork-rating-design.md`

## Global Constraints

- Teamwork is 1–10 in half points: form inputs use `min="1" max="10" step="0.5"` and `required`, the same as the other ratings.
- `teamwork = db.Column(db.Float, nullable=False)`.
- Rating order everywhere: Athleticism, Technical, Football IQ, Teamwork. The label text is exactly `Teamwork`.
- No new libraries. No migration tool. Commit messages carry **no** Claude attribution (no `Co-Authored-By` line).
- Tests run with `.venv\Scripts\python.exe -m pytest -q` (in-memory DB via `tests/conftest.py`).

## Review Focus

1. Half-point teamwork such as `7.5` is saved as 7.5, not rounded. Test in Task 1.
2. The edit page pre-fills the current teamwork, so saving other changes doesn't wipe it. Test in Task 1.
3. An add-player form posted without `teamwork` (an old cached page) is rejected with 400 and saves nothing, instead of crashing. Test in Task 1.
4. Starting the app with an old `sidesync.db` (no teamwork column) crashes with "no such column". Task 1 deletes the file, and Task 2's README says to delete an old database; the manual check in Task 2 starts the app fresh.
5. Each player's own teamwork value appears on their card and results row, not someone else's. Tests in Task 2 use distinct values.

---

### Task 1: Save teamwork (experiment set aside, model, add and edit)

**Files:**
- Modify: `app.py` (`Player` model, `home`, `edit_player`)
- Modify: `templates/index.html` (Add Player form), `templates/edit_player.html`
- Modify: `tests/conftest.py` (`add_players` accepts an optional teamwork)
- Create: `tests/test_player_forms.py`
- Modify: `tests/test_generate_teams.py` (one test)

**Interfaces:**
- Produces: `Player.teamwork: float`; form field `teamwork` on `POST /` and `POST /players/<id>/edit`; `add_players([(name, rating) | (name, rating, teamwork), ...]) -> list[int]` (teamwork defaults to `rating`).

- [ ] **Step 1: Set the experiment aside.** Run `git switch -c roster-experiment`, `git commit -m "WIP: pickup roster experiment (JavaScript)" -- templates/index.html`, `git switch master`. Expected: `git status --short` prints nothing and `git diff HEAD -- templates/index.html` is empty.
- [ ] **Step 2: Write the failing tests.** In `tests/conftest.py`, make `add_players` pass `teamwork=` (third tuple item, or `rating` when absent). In `tests/test_player_forms.py`:

```python
from app import Player, db
from app import app as flask_app

FORM = {"player_name": "Joseph", "athleticism": "6", "technical": "7",
        "football_iq": "8", "teamwork": "7.5"}


def saved_players():
    with flask_app.app_context():
        return [(p.name, p.teamwork) for p in db.session.execute(db.select(Player)).scalars()]


def test_add_player_saves_teamwork(client):
    response = client.post("/", data=FORM)
    assert response.status_code == 302
    assert saved_players() == [("Joseph", 7.5)]


def test_add_player_without_teamwork_is_rejected(client):
    form = {k: v for k, v in FORM.items() if k != "teamwork"}
    assert client.post("/", data=form).status_code == 400
    assert saved_players() == []


def test_edit_player_updates_teamwork(client, add_players):
    [player_id] = add_players([("Abel", 5, 4)])
    client.post(f"/players/{player_id}/edit", data={**FORM, "player_name": "Abel", "teamwork": "9"})
    assert saved_players() == [("Abel", 9.0)]


def test_edit_page_prefills_teamwork(client, add_players):
    [player_id] = add_players([("Abel", 5, 3.5)])
    page = client.get(f"/players/{player_id}/edit").get_data(as_text=True)
    assert 'name="teamwork"' in page
    assert 'value="3.5"' in page


def test_add_form_asks_for_teamwork(client):
    assert 'name="teamwork"' in client.get("/").get_data(as_text=True)
```

In `tests/test_generate_teams.py`, add `test_saved_teamwork_changes_the_split`: players `T1, X, T2, Y` all rated 6, with teamwork 10, 10, 2, 2 (added in that order). Post Generate Teams and use `team_a_names` to assert Team A holds exactly one of `{"T1", "X"}`.
- [ ] **Step 3:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: the new tests FAIL (first with `TypeError: 'teamwork' is an invalid keyword argument for Player`).
- [ ] **Step 4: Implement.** Add the column; `home` reads `float(request.form["teamwork"])` into `Player(...)`; `edit_player` sets `player.teamwork`. Add a `Teamwork` field after Football IQ in both forms (`id`/`name` `teamwork`; the edit form's `value="{{ player.teamwork }}"`, the add form's `placeholder="1–10"`). Delete `instance/sidesync.db` (git-ignored; Danny approved, the players are placeholders).
- [ ] **Step 5:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: all pass.
- [ ] **Step 6:** Commit `app.py templates/index.html templates/edit_player.html tests/conftest.py tests/test_player_forms.py tests/test_generate_teams.py`: "Save a teamwork rating for each player".

### Task 2: Show teamwork on cards and results, update README

**Files:**
- Modify: `templates/index.html` (player card stats), `templates/generate_teams.html` (both team columns), `README.md`
- Modify: `tests/test_player_forms.py`, `tests/test_generate_teams.py`

**Interfaces:**
- Consumes: `Player.teamwork` and `add_players` (with teamwork) from Task 1.

- [ ] **Step 1: Write the failing tests.**

```python
# tests/test_player_forms.py
def test_player_card_shows_teamwork(client, add_players):
    add_players([("Abel", 5, 9), ("Dawit", 5, 2)])
    page = client.get("/").get_data(as_text=True)
    abel_card = page.split("Abel")[1].split("Dawit")[0]
    assert "Teamwork" in abel_card and "9.0" in abel_card

# tests/test_generate_teams.py
def test_results_page_shows_each_players_teamwork(client, add_players):
    ids = add_players([("A", 6, 9.5), ("B", 6, 2.5)])
    page = post_ids(client, ids).get_data(as_text=True)
    assert "Teamwork <strong>9.5</strong>" in page
    assert "Teamwork <strong>2.5</strong>" in page
```
- [ ] **Step 2:** Run both tests. Expected: FAIL (`Teamwork` not on the page).
- [ ] **Step 3: Implement.** Add a fourth `stat` block (`Teamwork`, `{{ player.teamwork }}`) to the player card after Football IQ, and `<span>Teamwork <strong>{{ player.teamwork }}</strong></span>` after Football IQ in both result columns. README: list four ratings; update the balancing section to piece 2a's rules (weights technical 0.35, football IQ 0.25, teamwork 0.20, athleticism 0.20; player-by-player comparison; odd numbers with a stronger short team or a neutral; Mix it up); add "If you have an old `instance/sidesync.db` from before teamwork, delete it; the app recreates it."
- [ ] **Step 4:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: all pass.
- [ ] **Step 5: Manual check.** With `instance/sidesync.db` deleted, start `.venv\Scripts\python.exe app.py`, add 4 players with teamwork ratings through the home form, confirm the cards show Teamwork, edit one player's teamwork, Generate Teams, and confirm the results show Teamwork. Expected: no errors; values match what was entered.
- [ ] **Step 6:** Commit `templates/index.html templates/generate_teams.html README.md tests/test_player_forms.py tests/test_generate_teams.py`: "Show teamwork on player cards and results; update README".
