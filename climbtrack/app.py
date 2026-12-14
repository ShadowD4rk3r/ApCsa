from datetime import date, datetime
from functools import wraps
import os
import sqlite3

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(APP_DIR, "climbtrack.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-before-deploying")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'reception'
            CHECK(role IN ('admin', 'reception'))
    );

    CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        date_of_birth TEXT,
        emergency_contact_name TEXT,
        emergency_contact_phone TEXT,
        waiver_signed INTEGER NOT NULL DEFAULT 0,
        orientation_complete INTEGER NOT NULL DEFAULT 0,
        membership_status TEXT NOT NULL DEFAULT 'Active'
            CHECK(membership_status IN ('Active', 'Inactive', 'Suspended')),
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS staff (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        job_title TEXT,
        active INTEGER NOT NULL DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS certifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT
    );

    CREATE TABLE IF NOT EXISTS member_certifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
        certification_id INTEGER NOT NULL REFERENCES certifications(id),
        issue_date TEXT,
        expiry_date TEXT,
        verified_by TEXT,
        notes TEXT,
        UNIQUE(member_id, certification_id)
    );

    CREATE TABLE IF NOT EXISTS staff_certifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
        certification_id INTEGER NOT NULL REFERENCES certifications(id),
        issue_date TEXT,
        expiry_date TEXT,
        verified_by TEXT,
        notes TEXT,
        UNIQUE(staff_id, certification_id)
    );
    """)
    defaults = [
        ("Belay Certification", "Gym-approved belay qualification."),
        ("Lead Climbing", "Lead climbing qualification, if offered by the gym."),
        ("First Aid", "Current first-aid qualification."),
        ("CPR", "Current CPR qualification."),
        ("AED", "AED training or qualification."),
        ("Wilderness First Aid", "Optional outdoor first-aid qualification."),
        ("Instructor Training", "Internal climbing instruction qualification.")
    ]
    for name, description in defaults:
        db.execute(
            "INSERT OR IGNORE INTO certifications(name, description) VALUES (?, ?)",
            (name, description)
        )
    db.commit()
    db.close()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Administrator access is required for that action.", "error")
            return redirect(url_for("dashboard"))
        return fn(*args, **kwargs)
    return wrapper


@app.route("/setup", methods=["GET", "POST"])
def setup():
    db = get_db()
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
        return redirect(url_for("login"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        if not username or len(username) > 40 or len(password) < 12:
            flash("Enter a username and a password of at least 12 characters.", "error")
        elif password != confirm:
            flash("The passwords do not match.", "error")
        else:
            db.execute(
                "INSERT INTO users(username, password_hash, role) VALUES (?, ?, 'admin')",
                (username, generate_password_hash(password))
            )
            db.commit()
            flash("Administrator created. Please sign in.", "success")
            return redirect(url_for("login"))
    return render_template("setup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    db = get_db()
    counts = {
        "members": db.execute("SELECT COUNT(*) FROM members").fetchone()[0],
        "staff": db.execute("SELECT COUNT(*) FROM staff WHERE active = 1").fetchone()[0],
        "belay": db.execute("""
            SELECT COUNT(DISTINCT member_id) FROM member_certifications mc
            JOIN certifications c ON c.id = mc.certification_id
            WHERE c.name = 'Belay Certification'
              AND (mc.expiry_date IS NULL OR mc.expiry_date = '' OR mc.expiry_date >= ?)
        """, (date.today().isoformat(),)).fetchone()[0],
        "waivers": db.execute("SELECT COUNT(*) FROM members WHERE waiver_signed = 0").fetchone()[0]
    }
    return render_template("dashboard.html", counts=counts)


@app.route("/members")
@login_required
def members():
    q = request.args.get("q", "").strip()
    db = get_db()
    rows = db.execute("""
        SELECT * FROM members
        WHERE first_name LIKE ? OR last_name LIKE ? OR email LIKE ? OR phone LIKE ?
        ORDER BY last_name, first_name
    """, tuple([f"%{q}%"] * 4)).fetchall()
    return render_template("members.html", members=rows, q=q)


@app.route("/members/new", methods=["GET", "POST"])
@login_required
def new_member():
    if request.method == "POST":
        first = request.form.get("first_name", "").strip()
        last = request.form.get("last_name", "").strip()
        if not first or not last or len(first) > 60 or len(last) > 60:
            flash("First and last name are required (maximum 60 characters each).", "error")
        else:
            db = get_db()
            cur = db.execute("""
                INSERT INTO members(first_name, last_name, email, phone, date_of_birth,
                    emergency_contact_name, emergency_contact_phone, waiver_signed,
                    orientation_complete, membership_status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                first, last,
                request.form.get("email", "").strip(),
                request.form.get("phone", "").strip(),
                request.form.get("date_of_birth", ""),
                request.form.get("emergency_contact_name", "").strip(),
                request.form.get("emergency_contact_phone", "").strip(),
                1 if request.form.get("waiver_signed") else 0,
                1 if request.form.get("orientation_complete") else 0,
                request.form.get("membership_status", "Active"),
                request.form.get("notes", "").strip()
            ))
            db.commit()
            flash("Member added.", "success")
            return redirect(url_for("member_detail", member_id=cur.lastrowid))
    return render_template("member_form.html", member=None)


@app.route("/members/<int:member_id>")
@login_required
def member_detail(member_id):
    db = get_db()
    member = db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
    if not member:
        flash("Member not found.", "error")
        return redirect(url_for("members"))
    certs = db.execute("""
        SELECT mc.*, c.name FROM member_certifications mc
        JOIN certifications c ON c.id = mc.certification_id
        WHERE mc.member_id = ? ORDER BY c.name
    """, (member_id,)).fetchall()
    available = db.execute("""
        SELECT * FROM certifications
        WHERE id NOT IN (SELECT certification_id FROM member_certifications WHERE member_id = ?)
        ORDER BY name
    """, (member_id,)).fetchall()
    return render_template("member_detail.html", member=member, certs=certs, available=available)


@app.route("/members/<int:member_id>/edit", methods=["GET", "POST"])
@login_required
def edit_member(member_id):
    db = get_db()
    member = db.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
    if not member:
        flash("Member not found.", "error")
        return redirect(url_for("members"))
    if request.method == "POST":
        first = request.form.get("first_name", "").strip()
        last = request.form.get("last_name", "").strip()
        if not first or not last:
            flash("First and last name are required.", "error")
        else:
            db.execute("""
                UPDATE members SET first_name=?, last_name=?, email=?, phone=?, date_of_birth=?,
                    emergency_contact_name=?, emergency_contact_phone=?, waiver_signed=?,
                    orientation_complete=?, membership_status=?, notes=?
                WHERE id=?
            """, (
                first, last, request.form.get("email", "").strip(),
                request.form.get("phone", "").strip(), request.form.get("date_of_birth", ""),
                request.form.get("emergency_contact_name", "").strip(),
                request.form.get("emergency_contact_phone", "").strip(),
                1 if request.form.get("waiver_signed") else 0,
                1 if request.form.get("orientation_complete") else 0,
                request.form.get("membership_status", "Active"),
                request.form.get("notes", "").strip(), member_id
            ))
            db.commit()
            flash("Member updated.", "success")
            return redirect(url_for("member_detail", member_id=member_id))
    return render_template("member_form.html", member=member)


@app.route("/members/<int:member_id>/certifications", methods=["POST"])
@login_required
def add_member_certification(member_id):
    db = get_db()
    try:
        db.execute("""
            INSERT INTO member_certifications(member_id, certification_id, issue_date,
                expiry_date, verified_by, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            member_id, int(request.form["certification_id"]),
            request.form.get("issue_date") or None,
            request.form.get("expiry_date") or None,
            request.form.get("verified_by", "").strip(),
            request.form.get("notes", "").strip()
        ))
        db.commit()
        flash("Certification added.", "success")
    except (sqlite3.IntegrityError, ValueError, KeyError):
        flash("That certification could not be added. It may already exist.", "error")
    return redirect(url_for("member_detail", member_id=member_id))


@app.route("/members/<int:member_id>/certifications/<int:cert_id>/delete", methods=["POST"])
@login_required
def delete_member_certification(member_id, cert_id):
    db = get_db()
    db.execute("DELETE FROM member_certifications WHERE id=? AND member_id=?", (cert_id, member_id))
    db.commit()
    flash("Certification removed.", "success")
    return redirect(url_for("member_detail", member_id=member_id))


@app.route("/staff")
@login_required
def staff_list():
    rows = get_db().execute("SELECT * FROM staff ORDER BY last_name, first_name").fetchall()
    return render_template("staff.html", staff=rows)


@app.route("/staff/new", methods=["GET", "POST"])
@login_required
def new_staff():
    if request.method == "POST":
        first = request.form.get("first_name", "").strip()
        last = request.form.get("last_name", "").strip()
        if not first or not last:
            flash("First and last name are required.", "error")
        else:
            db = get_db()
            cur = db.execute("""
                INSERT INTO staff(first_name, last_name, email, phone, job_title)
                VALUES (?, ?, ?, ?, ?)
            """, (first, last, request.form.get("email", "").strip(),
                  request.form.get("phone", "").strip(),
                  request.form.get("job_title", "").strip()))
            db.commit()
            flash("Staff member added.", "success")
            return redirect(url_for("staff_detail", staff_id=cur.lastrowid))
    return render_template("staff_form.html", person=None)


@app.route("/staff/<int:staff_id>")
@login_required
def staff_detail(staff_id):
    db = get_db()
    person = db.execute("SELECT * FROM staff WHERE id=?", (staff_id,)).fetchone()
    if not person:
        flash("Staff member not found.", "error")
        return redirect(url_for("staff_list"))
    certs = db.execute("""
        SELECT sc.*, c.name FROM staff_certifications sc
        JOIN certifications c ON c.id=sc.certification_id
        WHERE sc.staff_id=? ORDER BY c.name
    """, (staff_id,)).fetchall()
    available = db.execute("""
        SELECT * FROM certifications
        WHERE id NOT IN (SELECT certification_id FROM staff_certifications WHERE staff_id=?)
        ORDER BY name
    """, (staff_id,)).fetchall()
    return render_template("staff_detail.html", person=person, certs=certs, available=available)


@app.route("/staff/<int:staff_id>/edit", methods=["GET", "POST"])
@login_required
def edit_staff(staff_id):
    db = get_db()

    person = db.execute(
        "SELECT * FROM staff WHERE id = ?",
        (staff_id,)
    ).fetchone()

    if not person:
        flash("Staff member not found.", "error")
        return redirect(url_for("staff_list"))

    if request.method == "POST":
        first = request.form.get("first_name", "").strip()
        last = request.form.get("last_name", "").strip()

        if not first or not last:
            flash("First and last name are required.", "error")

        else:
            db.execute("""
                UPDATE staff
                SET first_name = ?,
                    last_name = ?,
                    email = ?,
                    phone = ?,
                    job_title = ?,
                    active = ?
                WHERE id = ?
            """, (
                first,
                last,
                request.form.get("email", "").strip(),
                request.form.get("phone", "").strip(),
                request.form.get("job_title", "").strip(),
                1 if request.form.get("active") else 0,
                staff_id
            ))

            db.commit()

            flash("Staff member updated.", "success")

            return redirect(
                url_for("staff_detail", staff_id=staff_id)
            )

    return render_template("staff_form.html", person=person)

@app.route("/staff/<int:staff_id>/certifications", methods=["POST"])
@login_required
def add_staff_certification(staff_id):
    db = get_db()
    try:
        db.execute("""
            INSERT INTO staff_certifications(staff_id, certification_id, issue_date,
                expiry_date, verified_by, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            staff_id, int(request.form["certification_id"]),
            request.form.get("issue_date") or None,
            request.form.get("expiry_date") or None,
            request.form.get("verified_by", "").strip(),
            request.form.get("notes", "").strip()
        ))
        db.commit()
        flash("Staff certification added.", "success")
    except (sqlite3.IntegrityError, ValueError, KeyError):
        flash("That certification could not be added. It may already exist.", "error")
    return redirect(url_for("staff_detail", staff_id=staff_id))


@app.route("/staff/<int:staff_id>/certifications/<int:cert_id>/delete", methods=["POST"])
@login_required
def delete_staff_certification(staff_id, cert_id):
    db = get_db()
    db.execute("DELETE FROM staff_certifications WHERE id=? AND staff_id=?", (cert_id, staff_id))
    db.commit()
    flash("Certification removed.", "success")
    return redirect(url_for("staff_detail", staff_id=staff_id))


@app.route("/certifications", methods=["GET", "POST"])
@login_required
def certifications():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        if not name:
            flash("Certification name is required.", "error")
        else:
            try:
                db.execute("INSERT INTO certifications(name, description) VALUES (?, ?)", (name, description))
                db.commit()
                flash("Certification type created.", "success")
            except sqlite3.IntegrityError:
                flash("That certification type already exists.", "error")
    rows = db.execute("""
        SELECT c.*,
          (SELECT COUNT(*) FROM member_certifications mc WHERE mc.certification_id=c.id) AS member_count,
          (SELECT COUNT(*) FROM staff_certifications sc WHERE sc.certification_id=c.id) AS staff_count
        FROM certifications c ORDER BY name
    """).fetchall()
    return render_template("certifications.html", certifications=rows)


@app.route("/certifications/<int:cert_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_certification(cert_id):
    db = get_db()
    in_use = db.execute("""
        SELECT (SELECT COUNT(*) FROM member_certifications WHERE certification_id=?) +
               (SELECT COUNT(*) FROM staff_certifications WHERE certification_id=?)
    """, (cert_id, cert_id)).fetchone()[0]
    if in_use:
        flash("This certification is assigned to someone and cannot be deleted.", "error")
    else:
        db.execute("DELETE FROM certifications WHERE id=?", (cert_id,))
        db.commit()
        flash("Certification type deleted.", "success")
    return redirect(url_for("certifications"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
