from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3, os, pandas as pd, qrcode

app = Flask(__name__)
app.secret_key = "secret123"

ADMIN_USER = "admin"
ADMIN_PASS = "1234"

def get_db():
    return sqlite3.connect("database.db")

def init_db():
    db = get_db()

    db.execute('''CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY,
    name TEXT,
    category TEXT,
    instructor TEXT,
    section TEXT,
    team_number INTEGER,
    members TEXT)''')

    db.execute('''CREATE TABLE IF NOT EXISTS votes (
    id INTEGER PRIMARY KEY,
    project_id INTEGER,
    voter_id TEXT UNIQUE)''')

    if db.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0:
        generate_projects()

    db.commit()

def generate_projects():
    db = get_db()
    cats = ["IE201-Males","IE201-Females","IE202-Males","IE202-Females"]

    for c in cats:
        for i in range(1,31):
            db.execute("""INSERT INTO projects
            (name,category,instructor,section,team_number,members)
            VALUES (?,?,?,?,?,?)""",
            (f"{c} Project {i}", c, f"Dr. {i}", f"A{i}", i, f"S1({i}), S2({i})"))

    db.commit()

@app.route("/")
def index():
    db = get_db()
    cats = ["IE201-Males","IE201-Females","IE202-Males","IE202-Females"]
    projects = {c: db.execute("SELECT * FROM projects WHERE category=?", (c,)).fetchall() for c in cats}
    return render_template("index.html", projects=projects)

@app.route("/vote", methods=["POST"])
def vote():
    db = get_db()
    voter = request.form["voter_id"]

    try:
        db.execute("INSERT INTO votes (project_id, voter_id) VALUES (?,?)",
                   (request.form["project_id"], voter))
        db.commit()
    except:
        return "You already voted!"

    return "Vote submitted!"

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == ADMIN_USER and request.form["password"] == ADMIN_PASS:
            session["admin"] = True
            return redirect("/admin")
    return render_template("login.html")

@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect("/login")
    return render_template("admin.html")

@app.route("/results")
def results():
    db = get_db()
    data = db.execute('''
    SELECT projects.name, projects.category, COUNT(votes.id)
    FROM projects LEFT JOIN votes ON projects.id=votes.project_id
    GROUP BY projects.id ORDER BY COUNT(votes.id) DESC
    ''').fetchall()
    return render_template("results.html", data=data)

@app.route("/leaderboard")
def leaderboard():
    db = get_db()
    data = db.execute('''
    SELECT projects.name, COUNT(votes.id)
    FROM projects LEFT JOIN votes ON projects.id=votes.project_id
    GROUP BY projects.id ORDER BY COUNT(votes.id) DESC LIMIT 10
    ''').fetchall()
    return render_template("leaderboard.html", data=data)

@app.route("/export")
def export():
    db = get_db()
    data = db.execute('''
    SELECT projects.name, projects.category, COUNT(votes.id)
    FROM projects LEFT JOIN votes ON projects.id=votes.project_id
    GROUP BY projects.id ORDER BY COUNT(votes.id) DESC
    ''').fetchall()

    df = pd.DataFrame(data, columns=["Project","Category","Votes"])
    file = "results.xlsx"
    df.to_excel(file, index=False)
    return send_file(file, as_attachment=True)

@app.route("/qr")
def qr():
    url = request.host_url
    img = qrcode.make(url)
    img.save("qr.png")
    return send_file("qr.png", mimetype="image/png")

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)