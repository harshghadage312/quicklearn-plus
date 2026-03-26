import os

if not os.path.exists("static/uploads"):
    os.makedirs("static/uploads")
from flask import Flask, render_template, request, redirect, session
import sqlite3, os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# DB connection
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

# Init DB
def init_db():
    conn = sqlite3.connect("database.db")

    conn.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )""")

    conn.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        subject TEXT,
        file TEXT,
        user_id INTEGER,
        upvotes INTEGER DEFAULT 0
    )""")

    conn.execute("""CREATE TABLE IF NOT EXISTS upvotes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        note_id INTEGER,
        UNIQUE(user_id, note_id)
    )""")

    conn.close()

init_db()

# Home
@app.route("/")
def index():
    db = get_db()
    notes = db.execute("SELECT * FROM notes").fetchall()
    return render_template("index.html", notes=notes)

# Register
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db = get_db()
        try:
            db.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            db.commit()
            return redirect("/login")
        except:
            return "User already exists"

    return render_template("register.html")

# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password)).fetchone()

        if user:
            session["user_id"] = user["id"]
            return redirect("/dashboard")

    return render_template("login.html")

# Dashboard
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()
    notes = db.execute("SELECT * FROM notes WHERE user_id=?", (session["user_id"],)).fetchall()
    return render_template("dashboard.html", notes=notes)

# Upload
@app.route("/upload", methods=["POST"])
def upload():
    file = request.files["file"]
    title = request.form["title"]
    subject = request.form["subject"]

    filename = secure_filename(file.filename)
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(path)

    db = get_db()
    db.execute("INSERT INTO notes (title, subject, file, user_id) VALUES (?, ?, ?, ?)",
               (title, subject, path, session["user_id"]))
    db.commit()

    return redirect("/dashboard")

# Upvote
@app.route("/upvote/<int:id>")
def upvote(id):
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()
    try:
        db.execute("INSERT INTO upvotes (user_id, note_id) VALUES (?, ?)", (session["user_id"], id))
        db.execute("UPDATE notes SET upvotes = upvotes + 1 WHERE id=?", (id,))
        db.commit()
    except:
        pass

    return redirect("/")

# Leaderboard
@app.route("/leaderboard")
def leaderboard():
    db = get_db()
    notes = db.execute("SELECT * FROM notes ORDER BY upvotes DESC LIMIT 5").fetchall()
    return render_template("leaderboard.html", notes=notes)

# Search
@app.route("/search")
def search():
    q = request.args.get("q", "")
    db = get_db()
    notes = db.execute("SELECT * FROM notes WHERE title LIKE ?", (f"%{q}%",)).fetchall()
    return render_template("index.html", notes=notes)

# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)