# Balancing Upgrade (piece 2a) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make "fair" mean what the group means: four weighted ratings, no star-plus-weak-players teams, odd numbers, and a Mix it up button.

**Architecture:** Move the balancing out of `app.py` into a focused `balancing.py` (pure Python, no Flask/DB), keep the "try every split" search, and replace the scoring. `generate_teams` calls `balance()` and the results page gains Mix it up / neutral controls that re-submit the same players.

**Tech Stack:** Python 3, Flask 3.1, Flask-SQLAlchemy 3.1, SQLite, Jinja templates, pytest 9.

**Spec:** `docs/superpowers/specs/2026-12-27-balancing-upgrade-design.md`

## Global Constraints

- Weights: technical 0.35, football_iq 0.25, teamwork 0.20, athleticism 0.20.
- Until piece 2b, a player with no `teamwork` attribute (or `None`) uses their `football_iq` as teamwork.
- Search stays "try every split"; no new libraries, no speed tricks. Up to 22 players in a few seconds; 23 may take ~10 s.
- Mix it up never returns a split scoring worse than `best + max(best * 0.10, 0.05)`.
- Generate Teams (no mix) always returns the lowest-scoring split.
- Keep Flask, SQLite and the existing routes. Test-first. All existing tests keep passing.
- Tests run with `.venv\Scripts\python.exe -m pytest` (in-memory DB via `tests/conftest.py`).

## Review Focus

1. Two players with the same name and same ratings: both must appear exactly once (logic must use object identity, not names). Test in Task 2.
2. Three players in neutral mode: one neutral, 1 v 1. Test in Task 3.
3. Every player rated identically: no division errors; Mix it up still finds a different split thanks to the 0.05 floor. Test in Task 4.
4. A submitted player id that no longer exists (deleted in another tab): count and balance only the players actually found. Test in Task 5.
5. Mix it up with no close-enough alternative: results page says so and shows the fairest teams. Test in Task 5.

---

### Task 1: Move balancing into `balancing.py` (pure refactor)

**Files:**
- Create: `balancing.py`
- Modify: `app.py` (delete `balance_teams` and the `combinations` import; add `from balancing import balance_teams`)
- Modify: `tests/test_balance_teams.py` (import from `balancing`)

**Interfaces:**
- Produces: `balancing.balance_teams(selected_players)`, unchanged behavior and return value.

- [ ] **Step 1:** Change the test import to `from balancing import balance_teams`.
- [ ] **Step 2:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: FAIL, `ModuleNotFoundError: No module named 'balancing'`.
- [ ] **Step 3:** Move `balance_teams` (with its docstring) verbatim from `app.py` into `balancing.py`; import it in `app.py`.
- [ ] **Step 4:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: `5 passed`.
- [ ] **Step 5:** Commit `balancing.py app.py tests/test_balance_teams.py`: "Move team balancing into balancing.py".

### Task 2: New scoring for even groups

**Files:**
- Modify: `balancing.py`
- Modify: `tests/test_balance_teams.py` (port the 3 existing tests to `balance()`; `FakePlayer` gains `teamwork: float | None = None`)

**Interfaces:**
- Produces, in `balancing.py`:
  - `WEIGHTS: dict[str, float]` (the four weights above), `RANK_WEIGHT = 1.5`
  - `rating(player, attribute: str) -> float`: teamwork fallback to football_iq
  - `overall_strength(player) -> float`: weighted sum of the four ratings
  - `split_score(team_a, team_b, ghost: dict[str, float] | None = None) -> float`
  - `@dataclass class Split: team_a: list; team_b: list; score: float; neutral: object | None = None; mixed: bool = False`
  - `balance(players, mode: str = "uneven", mix: bool = False, rng: random.Random | None = None) -> Split`. This task handles even counts only; `mode`, `mix` and `rng` are wired in Tasks 3–4. Raises `ValueError` for fewer than 2 players.

`split_score` = for each attribute, `weight * abs(avg_a - avg_b)`, plus `RANK_WEIGHT * mean(abs(gap))` over the teams' players sorted by `overall_strength` descending, compared position by position (best vs best, ...) for the length of the shorter team. `ghost` is used in Task 3: it is appended as one extra player's attribute values to the shorter team's averages only (not to the rank comparison).

Mirror-image dedupe (`players[0] in team_a`) applies only when both teams are the same size.

- [ ] **Step 1: Write the failing tests** (keep `make_player(name, rating)` = same rating in all three DB attributes, teamwork `None`):

```python
def test_star_is_not_carried_by_the_two_weakest():
    ratings = [9, 5, 5, 5, 4, 4, 3, 3]
    players = [make_player(f"P{i}", r) for i, r in enumerate(ratings)]
    split = balance(players)
    star_team = split.team_a if players[0] in split.team_a else split.team_b
    threes_with_star = [p for p in star_team if p.athleticism == 3]
    assert len(threes_with_star) < 2

def test_teamwork_counts_when_rated():
    # identical except teamwork; listed so the first split tried pairs both 10s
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
```
Port the 3 existing tests: `split = balance(players)`, then use `split.team_a`, `split.team_b`, `split.score` (the two "perfect split" tests keep `score == 0`).

- [ ] **Step 2:** Run `.venv\Scripts\python.exe -m pytest tests/test_balance_teams.py -q`. Expected: FAIL with `ImportError: cannot import name 'balance'`.
- [ ] **Step 3:** Implement the interfaces above in `balancing.py`. Keep `balance_teams` for now (the route still uses it until Task 5).
- [ ] **Step 4:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: all pass (5 old + 4 new = 9 tests, with the 3 ported ones now using `balance`).
- [ ] **Step 5:** Commit: "Score splits with four weighted ratings and player-by-player comparison".

### Task 3: Odd numbers (uneven default, neutral option)

**Files:**
- Modify: `balancing.py`, `tests/test_balance_teams.py`

**Interfaces:**
- Consumes: `split_score`, `overall_strength`, `Split`, `balance` from Task 2.
- Produces: `GHOST_FRACTION = 0.5`; `balance(players, mode="uneven")` and `balance(players, mode="neutral")` for odd counts.

Uneven: team sizes `n // 2` and `n // 2 + 1`. Ghost = for each attribute, `GHOST_FRACTION *` the group's average rating; it joins the shorter team in `split_score`. Neutral: the player whose `overall_strength` is closest to the group median (first one wins a tie) goes to `Split.neutral`; the rest are split evenly. Even counts ignore `mode`.

- [ ] **Step 1: Write the failing tests:**

```python
def test_odd_group_short_team_gets_stronger_players():
    players = [make_player(n, r) for n, r in [("A", 8), ("B", 6), ("C", 5), ("D", 4), ("E", 3)]]
    split = balance(players)
    short, long_ = sorted([split.team_a, split.team_b], key=len)
    assert (len(short), len(long_)) == (2, 3)
    avg = lambda team: sum(p.athleticism for p in team) / len(team)
    assert avg(short) > avg(long_)
    assert split.neutral is None

def test_odd_group_neutral_mode_picks_the_middle_player():
    players = [make_player(n, r) for n, r in [("A", 8), ("B", 6), ("C", 5), ("D", 4), ("E", 3)]]
    split = balance(players, mode="neutral")
    assert split.neutral is players[2]          # rating 5 is the median
    assert len(split.team_a) == len(split.team_b) == 2
    assert players[2] not in split.team_a + split.team_b

def test_three_players_neutral_mode():
    players = [make_player(n, r) for n, r in [("A", 7), ("B", 5), ("C", 3)]]
    split = balance(players, mode="neutral")
    assert split.neutral is players[1]
    assert len(split.team_a) == len(split.team_b) == 1
```
- [ ] **Step 2:** Run the three tests. Expected: FAIL (wrong team sizes / `neutral` is `None`).
- [ ] **Step 3:** Implement uneven and neutral handling in `balance`.
- [ ] **Step 4:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: all pass.
- [ ] **Step 5:** Commit: "Handle odd numbers: stronger short team by default, neutral option".

### Task 4: Mix it up

**Files:**
- Modify: `balancing.py`, `tests/test_balance_teams.py`

**Interfaces:**
- Consumes: `balance`, `Split` from Tasks 2–3.
- Produces: `MIX_MARGIN = 0.10`, `MIX_FLOOR = 0.05`; `balance(players, mix=True, rng=...)` returns a random split other than the best, with `score <= best + max(best * MIX_MARGIN, MIX_FLOOR)`, and `mixed=True`. If none qualifies, it returns the best split with `mixed=False`.

During the search, keep the 50 lowest-scoring splits (a bounded `heapq`) so candidates come from one pass. Two splits are "the same" if their team_a/team_b membership matches, compared by object identity in either order. Default `rng` is `random.Random()`.

- [ ] **Step 1: Write the failing tests:**

```python
def same_split(s1, s2):
    ids = lambda team: {id(p) for p in team}
    return {frozenset(ids(s1.team_a)), frozenset(ids(s1.team_b))} == \
           {frozenset(ids(s2.team_a)), frozenset(ids(s2.team_b))}

def test_mix_returns_a_different_but_still_fair_split():
    players = [make_player(f"P{i}", 6) for i in range(6)]   # every split scores 0
    best = balance(players)
    mixed = balance(players, mix=True, rng=random.Random(1))
    assert mixed.mixed is True
    assert not same_split(best, mixed)
    assert mixed.score <= best.score + max(best.score * 0.10, 0.05)

def test_mix_falls_back_to_best_when_nothing_is_close():
    players = [make_player(n, r) for n, r in
               [("Abel", 7), ("Dawit", 4), ("Joseph", 9), ("Kevin", 5), ("Liam", 6), ("Sam", 3)]]
    best = balance(players)
    mixed = balance(players, mix=True, rng=random.Random(1))
    assert mixed.mixed is False
    assert same_split(best, mixed)
```
(Prototype check: the 6-player roster's best score is 2.0 and the next is about 2.67, outside the margin.)
- [ ] **Step 2:** Run the two tests. Expected: FAIL (`mixed` is `False` / same split).
- [ ] **Step 3:** Implement mixing in `balance`.
- [ ] **Step 4:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: all pass.
- [ ] **Step 5:** Commit: "Add Mix it up: random near-best split".

### Task 5: Route and results page

**Files:**
- Modify: `app.py` (`generate_teams`), `balancing.py` (delete `balance_teams`), `templates/generate_teams.html`, `tests/conftest.py`
- Create: `tests/test_generate_teams.py`

**Interfaces:**
- Consumes: `balance(players, mode, mix)` → `Split` from Tasks 2–4.
- Form fields posted to `/generate-teams`: `player_ids` (repeated), `mode` (`"uneven"` default or `"neutral"`), `mix` (`"1"` or absent).
- Template receives `split: Split`, `player_ids: list[int]`, `mode: str`, `mix_requested: bool`.

Route: load the players for the submitted ids; if fewer than 2 are *found*, return the existing "Not enough players" text. Remove the odd-number rejection. Results page: replace `best_a_team`, `best_b_team`, `best_diff` with `split.team_a`, `split.team_b`, `split.score`. If `split.neutral`, show "Neutral: {name}". Add a **Mix it up** form (hidden `player_ids`, `mode`, `mix=1`). For odd groups, add a form that re-submits with the other mode, labelled "Use a neutral instead" / "Use uneven teams". If `mix_requested and not split.mixed`, show exactly: "No other split is close enough to fair — these are still the fairest teams." Plain styling using existing classes; the redesign comes later.

`tests/conftest.py`: in the `client` fixture, run `db.drop_all(); db.create_all()` inside `flask_app.app_context()` before yielding, so each test starts with an empty database. Add an `add_players` fixture (depends on `client`) that returns a function `add_players([(name, rating), ...]) -> list[int]`: it inserts `Player` rows (same rating for all three attributes) inside an app context and returns their ids.

- [ ] **Step 1: Write the failing tests** in `tests/test_generate_teams.py`:

```python
def post_ids(client, ids, **extra):
    return client.post("/generate-teams", data={"player_ids": [str(i) for i in ids], **extra})

def test_odd_group_makes_teams(client, add_players):
    ids = add_players([("Abel", 7), ("Dawit", 4), ("Joseph", 9), ("Kevin", 5), ("Liam", 6)])
    page = post_ids(client, ids).get_data(as_text=True)
    for name in ["Abel", "Dawit", "Joseph", "Kevin", "Liam"]:
        assert name in page
    assert "Uneven players" not in page

def test_neutral_mode_shows_the_neutral_player(client, add_players):
    ids = add_players([("A", 8), ("B", 6), ("C", 5), ("D", 4), ("E", 3)])
    page = post_ids(client, ids, mode="neutral").get_data(as_text=True)
    assert "Neutral: C" in page

def test_mix_with_no_close_alternative_says_so(client, add_players):
    ids = add_players([("Abel", 7), ("Dawit", 4), ("Joseph", 9), ("Kevin", 5), ("Liam", 6), ("Sam", 3)])
    page = post_ids(client, ids, mix="1").get_data(as_text=True)
    assert "No other split is close enough to fair" in page

def test_deleted_player_id_is_ignored(client, add_players):
    ids = add_players([("A", 8), ("B", 6), ("C", 5), ("D", 4)])
    response = post_ids(client, ids + [999])
    assert response.status_code == 200
    assert "Not enough players" not in response.get_data(as_text=True)

def test_results_page_has_mix_button(client, add_players):
    ids = add_players([("A", 8), ("B", 6), ("C", 5), ("D", 4)])
    assert "Mix it up" in post_ids(client, ids).get_data(as_text=True)
```
- [ ] **Step 2:** Run `.venv\Scripts\python.exe -m pytest tests/test_generate_teams.py -q`. Expected: FAIL (fixture `add_players` not found, then the page assertions).
- [ ] **Step 3:** Implement the route, template and conftest changes; delete `balance_teams` and any test that still imports it.
- [ ] **Step 4:** Run `.venv\Scripts\python.exe -m pytest -q`. Expected: all pass. Run `pyright app.py balancing.py tests`. Expected: no new errors beyond the 4 known `Player(name=...)` false alarms.
- [ ] **Step 5: Manual check.** Start the app with `.venv\Scripts\python.exe app.py`, tick 5 saved players, Generate Teams: see 3 v 2 and the neutral link; click it: see "Neutral: …"; click Mix it up: teams change or the "No other split" message shows. (Add Player is still routed to the index.html test roster; use existing saved players.)
- [ ] **Step 6: Timing check.** Time `balance()` on 22 random players. Expected: a few seconds. Record the number in the commit message.
- [ ] **Step 7:** Commit: "Use new balancing on results page with Mix it up and neutral option".
