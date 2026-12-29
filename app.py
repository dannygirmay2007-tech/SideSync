import os

from flask import Flask, abort, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text
from balancing import balance

'''
app is defining the app uses Flask object.
app.config line defines where sqlite is stored
db is defining it as a SQLAlchemy object.
'''
app = Flask(__name__)
# Tests set SIDESYNC_DATABASE_URI to a throwaway database; normal runs use sidesync.db.
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "SIDESYNC_DATABASE_URI", "sqlite:///sidesync.db"
)
db = SQLAlchemy(app)

class Player(db.Model):
    '''
    model for a player table.
    it inherits models from db aka SQLAlchemy
    
    '''
    __tablename__ = "players"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(15), nullable=False)
    athleticism = db.Column(db.Float, nullable= False)
    technical = db.Column(db.Float, nullable= False)
    football_iq = db.Column(db.Float, nullable= False)
    teamwork = db.Column(db.Float, nullable=False)
    # Ticked as here for today's game. Stays until changed, so next week starts
    # with last week's group ticked.
    is_here = db.Column(db.Boolean, nullable=False, default=False, server_default="0")

@app.route("/", methods=["GET","POST"])
def home():
    '''
    Post takes in info from the submission.
    Get only asks for data; it does not automatically search or fetch that data for you. 
    '''
    if request.method == "POST":
        player_name = request.form["player_name"].strip()
        '''
        new_player creates a new instance of the Player model.
        name we get from player_name because we strip right before adding it.
        athleticsm,tekk,iq all come from the reqeust.form[field]
        '''
        new_player = Player(
    name= player_name,
    athleticism=float(request.form["athleticism"]),
    technical=float(request.form["technical"]),
    football_iq=float(request.form["football_iq"]),
    teamwork=float(request.form["teamwork"]),
    is_here=True,  # a newcomer just showed up, so they start ticked
)

        if player_name:
            '''
            add stages a pending database change 
            commit actually permanetly writes it into SQLite permanetly.
            '''
            db.session.add(new_player)
            db.session.commit()

        return redirect(url_for("home"))
    '''
    Query all saved Player records from the database:
    select Player rows → execute the query → extract Player objects → return them as a list
    '''
    players = db.session.execute(db.select(Player)).scalars().all()

    return render_template(
        "index.html",
        players=players,
        player_count=len(players),
        here_count=sum(1 for player in players if player.is_here),
    )
@app.route("/players/<int:player_id>/delete", methods=["POST"])
def delete_player(player_id):
    ''' Function used to delete players from db
    args: player_id
    return: home page

    '''
    player = db.session.get(Player, player_id)
    if player:
        db.session.delete(player)
        db.session.commit()
    return redirect(url_for("home"))
@app.route("/players/<int:player_id>/edit", methods=["GET", "POST"])
def edit_player(player_id):
    player = db.session.get(Player,player_id)
    if player is None:
        # No player with this id (e.g. deleted in another tab), so go back home.
        return redirect(url_for("home"))

    if request.method == "POST":
        player_name = request.form["player_name"].strip()
        player.name = player_name
        player.athleticism=float(request.form["athleticism"])
        player.technical=float(request.form["technical"])
        player.football_iq=float(request.form["football_iq"])
        player.teamwork=float(request.form["teamwork"])
        db.session.commit()
    if request.method == "GET":
        return render_template(
    "edit_player.html",
    player=player
    )
    return redirect(url_for("home"))

@app.route("/players/<int:player_id>/here", methods=["POST"])
def set_here(player_id):
    '''Save one tick. The home page's JavaScript calls this when a box changes.
    here="1" ticks the player; anything else unticks them.'''
    player = db.session.get(Player, player_id)
    if player is None:
        abort(404)
    player.is_here = request.form.get("here") == "1"
    db.session.commit()
    return "", 204  # 204 = done, nothing to send back

@app.route("/here/clear", methods=["POST"])
def clear_here():
    '''Untick everyone.'''
    db.session.execute(db.update(Player).values(is_here=False))
    db.session.commit()
    return redirect(url_for("home"))

@app.route("/generate-teams", methods=["POST"])
def generate_teams():
    player_ids = [int(value) for value in request.form.getlist("player_ids")]
    mode = request.form.get("mode", "uneven")      # odd numbers: "uneven" or "neutral"
    mix_requested = request.form.get("mix") == "1"  # True when Mix it up was clicked

    # Whatever is ticked when teams are generated is who's here, even if a
    # tick's instant save never reached the server.
    db.session.execute(db.update(Player).values(is_here=Player.id.in_(player_ids)))
    db.session.commit()

    selected_players = db.session.execute(
        db.select(Player).where(Player.id.in_(player_ids))
    ).scalars().all()

    # Count the players actually found: an id can be stale if that player was
    # deleted in another tab.
    if len(selected_players) < 2:
        return "Not enough players"

    # The teams on screen when Mix it up was clicked, so it shows different ones.
    current_team_a_ids = {int(value) for value in request.form.getlist("current_team_a")}
    on_screen = [p for p in selected_players if p.id in current_team_a_ids] or None

    split = balance(selected_players, mode=mode, mix=mix_requested, avoid=on_screen)

    return render_template(
        "generate_teams.html",
        split=split,
        player_ids=[player.id for player in selected_players],
        mode=mode,
        mix_requested=mix_requested,
    )
def upgrade_schema(engine):
    '''Add columns that newer versions of Player need to an older database,
    keeping every saved player. create_all() only creates missing tables;
    it never adds a column to a table that already exists.'''
    inspector = inspect(engine)
    if not inspector.has_table("players"):
        return
    columns = {column["name"] for column in inspector.get_columns("players")}
    if "is_here" not in columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE players ADD COLUMN is_here BOOLEAN NOT NULL DEFAULT 0"))

with app.app_context():
    '''
    creates any missing database tables based on my models.
    '''
    db.create_all()
    upgrade_schema(db.engine)
if __name__ == "__main__":
    app.run(debug=True)