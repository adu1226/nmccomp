from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
import random
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "nmc_secret"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# Tracking ID
def generate_tracking():
    number = random.randint(1000, 9999)
    return f"NMC-{number}"


# Database Initialization
def init_db():

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS complaints(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tracking TEXT,
        area TEXT,
        category TEXT,
        issue TEXT,
        location TEXT,
        photo TEXT,
        latitude TEXT,
        longitude TEXT,
        status TEXT DEFAULT 'Pending'
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS admin(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )
    """)

    # Insert default admin if not exists
    admin_user = c.execute("SELECT * FROM admin").fetchone()

    if not admin_user:
        c.execute(
            "INSERT INTO admin(username,password) VALUES(?,?)",
            ("admin1@gmail.com", generate_password_hash("admin123"))
        )

    conn.commit()
    conn.close()


# Home
@app.route("/")
def index():
    return render_template("index.html")


# User Login
@app.route("/login", methods=["POST"])
def login():

    email = request.form["email"]
    password = request.form["password"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    user = c.execute(
        "SELECT * FROM users WHERE email=?",
        (email,)
    ).fetchone()

    conn.close()

    if user and check_password_hash(user[3], password):

        session["user"] = user[1]
        return redirect("/dashboard")

    return "Invalid Login"


# Register
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        try:
            c.execute(
                "INSERT INTO users(name,email,password) VALUES(?,?,?)",
                (name, email, password)
            )
            conn.commit()
        except:
            conn.close()
            return "Email already registered"

        conn.close()

        return redirect("/")

    return render_template("register.html")


# Dashboard
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    complaints = c.execute("SELECT * FROM complaints").fetchall()

    total = len(complaints)
    pending = len([i for i in complaints if i[9] == "Pending"])

    conn.close()

    return render_template(
        "dashboard.html",
        complaints=complaints,
        total=total,
        pending=pending
    )


# File Complaint
@app.route("/complaint", methods=["GET", "POST"])
def complaint():

    if "user" not in session:
        return redirect("/")

    if request.method == "POST":

        tracking = generate_tracking()

        area = request.form["area"]
        category = request.form["category"]
        issue = request.form["issue"]
        location = request.form["location"]

        photo = request.files["photo"]

        latitude = request.form.get("latitude", "N/A")
        longitude = request.form.get("longitude", "N/A")

        filename = ""

        if photo and photo.filename != "":
            filename = photo.filename
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        c.execute("""
        INSERT INTO complaints
        (tracking,area,category,issue,location,photo,latitude,longitude)
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (tracking, area, category, issue, location, filename, latitude, longitude))

        conn.commit()
        conn.close()

        return redirect("/dashboard")

    return render_template("complaint.html")


# Solve Complaint
@app.route("/solve/<int:id>")
def solve(id):

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("UPDATE complaints SET status='Solved' WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/dashboard")


# Delete Complaint
@app.route("/delete/<int:id>")
def delete(id):

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("DELETE FROM complaints WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/dashboard")


# Admin Login
@app.route("/admin", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        admin_user = c.execute(
            "SELECT * FROM admin WHERE username=?",
            (username,)
        ).fetchone()

        conn.close()

        if admin_user and check_password_hash(admin_user[2], password):

            session["admin"] = username
            return redirect("/admin_dashboard")

        else:
            return "Invalid Admin Login"

    return render_template("admin_login.html")


# Admin Dashboard
@app.route("/admin_dashboard")
def admin_dashboard():

    if "admin" not in session:
        return redirect("/admin")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    complaints = c.execute("SELECT * FROM complaints").fetchall()

    total = len(complaints)
    pending = len([i for i in complaints if i[9] == "Pending"])
    solved = len([i for i in complaints if i[9] == "Solved"])

    conn.close()

    return render_template(
        "admin_dashboard.html",
        complaints=complaints,
        total=total,
        pending=pending,
        solved=solved
    )


# Admin Solve
@app.route("/admin_solve/<int:id>")
def admin_solve(id):

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("UPDATE complaints SET status='Solved' WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin_dashboard")


# Admin Delete
@app.route("/admin_delete/<int:id>")
def admin_delete(id):

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("DELETE FROM complaints WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin_dashboard")


# Logout
@app.route("/logout")
def logout():

    session.clear()
    return redirect("/")


# Run Server
if __name__ == "__main__":

    init_db()
    app.run(debug=True)