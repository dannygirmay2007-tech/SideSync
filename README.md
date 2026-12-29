# SideSync

SideSync is a Flask web application I built to create fair teams for pickup soccer. Choosing teams by hand can be inconsistent, especially when every player brings different strengths, so I wanted to turn that real problem into a practical software project.

Instead of relying on a single overall rating, SideSync compares players across technical ability, football IQ, teamwork, and athleticism to find the most balanced matchup available. Building it gave me the chance to work with backend development, databases, CRUD operations, and a custom scoring algorithm in one complete application.

## Technologies

- Python
- Flask
- SQLAlchemy
- SQLite
- Jinja
- HTML and CSS

## Core Features

- Add, edit, and delete players
- Store player ratings in SQLite
- Rate players from 1–10 (half points allowed) in four soccer-specific categories
- Tick who's here on game day; ticks are remembered until you change them, and **Clear** unticks everyone
- Compare every possible team split and return the fairest one
- Handle odd numbers: uneven teams with a stronger short side, or one neutral player
- **Mix it up** for a different split that is almost as fair

## Balancing Algorithm

SideSync tries every possible split of the selected players and scores how unfair each one is. The split with the lowest score wins.

**1. Category averages.** For each rating, it compares the two teams' averages and weights the gap:

```text
balance penalty =
    (Technical Ability difference × 0.35)
  + (Football IQ difference × 0.25)
  + (Teamwork difference × 0.20)
  + (Athleticism difference × 0.20)
```

Technical ability carries the most weight because it drives possession and execution. Football IQ (awareness, positioning, decisions) and teamwork (passing, communication, tracking back) used to be one category; splitting them lets a weaker player who plays for the team count for what they bring. Athleticism is weighted lower so pace or strength alone does not dominate.

**2. Team shape.** Equal averages can still hide a bad matchup: one star carrying the weakest players against a team of solid mid-level players. SideSync also compares the teams player by player (best vs best, second vs second, ...) and adds a penalty for big gaps, so stars are split up and both teams get a similar mix.

**3. Odd numbers.** By default the teams are uneven (e.g. 5 v 4), and the short team is scored as if it had an extra half-strength player, so it gets stronger players to make up for being one short. Alternatively, the most middle-rated player can sit out as a neutral and the rest are split evenly.

**4. Mix it up.** The same group always gets the same fairest split. **Mix it up** picks a different split whose score is within 10% of the best (or very close when the best is perfect), and never repeats the teams already on screen.

## Setup and Run

1. Clone the repository and enter the project directory:

   ```bash
   git clone <repository-url>
   cd SideSync
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   On Windows:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   On macOS or Linux:

   ```bash
   source .venv/bin/activate
   ```

3. Install the project dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the application:

   ```bash
   python app.py
   ```

5. Open the local address shown in the terminal.

If you have an old `instance/sidesync.db` from before the teamwork rating was added, delete it; the app recreates it on start. (Databases that already have teamwork are upgraded automatically for the "who's here" ticks.)

To run the tests: `pip install -r requirements-dev.txt`, then `python -m pytest`.

## Usage

1. Add each player under **+ Add someone new** and rate Athleticism, Technical Ability, Football IQ, and Teamwork (each field has a one-line hint). A new player starts ticked as here.
2. Tick who showed up. Ticks save the moment you tap them and stay for next week, so you only untick who's missing.
3. Choose **Generate Teams**.
4. Review the two teams and their balance score; a lower score represents a closer matchup.
5. With an odd number of players, switch between uneven teams and a neutral player. Use **Mix it up** for a different, almost-as-fair split.
6. After a game, use **Mix it up** for fresh teams with the same people, or **← Change who's here** to add a late arrival and generate again.

## Project Status

**V1 is complete.** The full player-management and team-balancing workflow is working, from saving player ratings to generating the best available team split. I am happy with the foundation and plan to use what I learned here in future projects and possible SideSync updates.

## Future Improvements

- Improve validation and user-facing error messages
- Warn when the best available split is still significantly uneven
- Deploy the application for public use
- Explore an API-driven frontend and PostgreSQL for a future version
