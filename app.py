import os
from dotenv import load_dotenv
load_dotenv()
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps
import mysql.connector
from werkzeug.utils import secure_filename
from xhtml2pdf import pisa
from io import BytesIO
from flask import make_response
import qrcode

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

WORKER_USERNAME = os.getenv("WORKER_USERNAME")
WORKER_PASSWORD = os.getenv("WORKER_PASSWORD")
OWNER_USERNAME = os.getenv("OWNER_USERNAME")
OWNER_PASSWORD = os.getenv("OWNER_PASSWORD")

def login_required(role):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if session.get("role") != role:
                flash("Please log in to continue.", "error")
                return redirect(url_for("login", next=request.path))
            return f(*args, **kwargs)
        return wrapped
    return decorator

UPLOAD_FOLDER = os.path.join(app.root_path, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

CHECKLIST = [
    ("DOWNSTAIRS – Front Door", ["Mat", "Key", "Handles"]),
    ("DOWNSTAIRS – Passage", ["Mat", "Walls (clean)", "Painting (good condition)"]),
    ("DOWNSTAIRS – Bathroom 1", ["Laundry Basket", "Shower (good condition)", "Mats"]),
    ("DOWNSTAIRS – Bedroom 1 (next to Bathroom 1)",
     ["Bed Linen (good condition)", "Side tables x2", "Lamps x2", "Pillows x2", "Towels x2"]),
    ("DOWNSTAIRS – Bedroom 2 (opposite Bathroom 1)",
     ["Bed Linen (good condition)", "Side tables x2", "Lamps x2", "Pillows x2", "Towels x2"]),
    ("DOWNSTAIRS – Bedroom 3 (opposite Bedroom 1)",
     ["Bed Linen (good condition)", "Side tables", "Lamp x2", "Pillows x2", "Towels x2"]),
    ("DOWNSTAIRS – Bathroom 2 (inside Bedroom 3)", ["Shower (good condition)", "Mats"]),
    ("UPSTAIRS – Main Bedroom",
     ["Bed Linen (good condition)", "Side tables x2", "Lamps x2", "Pillows x2",
      "Towels x2", "Big mats x2 (good condition)"]),
    ("UPSTAIRS – Bathroom (in Main Bedroom)",
     ["Shower (good condition)", "Laundry Basket", "Mats"]),
    ("UPSTAIRS – Kitchen",
     ["Big spoon", "Dishing spoon", "Teaspoon", "Fork", "Pots", "Pans",
      "Bread bins", "Plates", "Toaster", "Kettle", "Microwave"]),
    ("UPSTAIRS – Lounge",
     ["Couch (good condition)", "TV (working)", "Mat", "Tables x3", "Blanket x2"]),
    ("UPSTAIRS – Dining Area", ["Table", "Chairs"]),
]

def db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "ilitha_cove"),
        port=int(os.getenv("DB_PORT", 3306)),
    )

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
from flask import send_from_directory

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/guest-qr")
@login_required("owner")
def guest_qr():
    guest_url = url_for("guest", _external=True)
    qr = qrcode.make(guest_url)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    buffer.seek(0)
    response = make_response(buffer.read())
    response.headers["Content-Type"] = "image/png"
    return response

@app.route("/guest-qr-page")
@login_required("owner")
def guest_qr_page():
    return render_template("qr.html")

@app.route("/guest", methods=["GET", "POST"])
def guest():
    flat = [(ai, ji, area, item) for ai, (area, items) in enumerate(CHECKLIST) for ji, item in enumerate(items)]
    if request.method == "POST":
        save_inspection("guest")
        flash("Guest checklist submitted successfully.", "success")
        return redirect(url_for("guest"))
    return render_template("guest.html", checklist=flat)

@app.route("/worker", methods=["GET", "POST"])
@login_required("worker")
def worker():
    flat = [(ai, ji, area, item) for ai, (area, items) in enumerate(CHECKLIST) for ji, item in enumerate(items)]
    if request.method == "POST":
        save_inspection("worker")
        flash("Worker inspection report submitted successfully.", "success")
        return redirect(url_for("worker"))
    return render_template("worker.html", checklist=flat)

@app.route("/dashboard")
@login_required("owner")
def dashboard():
    conn = db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM inspections ORDER BY created_at DESC")
    inspections = cur.fetchall()
    cur.close(); conn.close()
    return render_template("dashboard.html", inspections=inspections)

@app.route("/report/<int:inspection_id>")
@login_required("owner")
def report(inspection_id):
    conn = db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM inspections WHERE id=%s", (inspection_id,))
    inspection = cur.fetchone()
    cur.execute("SELECT * FROM inspection_items WHERE inspection_id=%s ORDER BY id", (inspection_id,))
    items = cur.fetchall()
    cur.close(); conn.close()
    if not inspection:
        return "Report not found", 404
    return render_template("report.html", inspection=inspection, items=items)

@app.route("/report/<int:inspection_id>/pdf")
@login_required("owner")
def report_pdf(inspection_id):
    conn = db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM inspections WHERE id=%s", (inspection_id,))
    inspection = cur.fetchone()
    cur.execute("SELECT * FROM inspection_items WHERE inspection_id=%s ORDER BY id", (inspection_id,))
    items = cur.fetchall()
    cur.close(); conn.close()
    if not inspection:
        return "Report not found", 404

    for item in items:
        if item.get("photo_filename"):
            item["photo_path"] = os.path.join(app.config["UPLOAD_FOLDER"], item["photo_filename"])
        else:
            item["photo_path"] = None

    html = render_template("report_pdf.html", inspection=inspection, items=items)

    pdf_buffer = BytesIO()
    pisa.CreatePDF(html, dest=pdf_buffer)
    pdf_buffer.seek(0)

    response = make_response(pdf_buffer.read())
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"attachment; filename=Ilitha_Cove_Report_{inspection_id}.pdf"
    return response

def save_inspection(kind):
    conn = db()
    cur = conn.cursor()

    if kind == "guest":
        sql = """INSERT INTO inspections
        (inspection_type, guest_name, adults, children, checkin_date, checkout_date,
         inspection_date, comments, signature)
        VALUES ('guest', %s, %s, %s, %s, %s, %s, %s, %s)"""
        data = (
            request.form.get("guest_name"),
            request.form.get("adults") or 0,
            request.form.get("children") or 0,
            request.form.get("checkin_date") or None,
            request.form.get("checkout_date") or None,
            request.form.get("inspection_date") or date.today(),
            request.form.get("comments"),
            request.form.get("signature"),
        )
    else:
        sql = """INSERT INTO inspections
        (inspection_type, guest_name, checkout_date, inspection_date, worker_name,
         start_time, end_time, overall_condition, damage_reported,
         missing_items, maintenance_required, comments, signature)
        VALUES ('worker', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        data = (
            request.form.get("guest_name"),
            request.form.get("checkout_date") or None,
            request.form.get("inspection_date") or date.today(),
            request.form.get("worker_name"),
            request.form.get("start_time") or None,
            request.form.get("end_time") or None,
            request.form.get("overall_condition"),
            request.form.get("damage_reported", "No"),
            request.form.get("missing_items", "No"),
            request.form.get("maintenance_required", "No"),
            request.form.get("comments"),
            request.form.get("signature"),
        )

    cur.execute(sql, data)
    inspection_id = cur.lastrowid

    for idx, (area, item_names) in enumerate(CHECKLIST):
        for j, item in enumerate(item_names):
            key = f"item_{idx}_{j}"
            condition = request.form.get(f"{key}_condition")
            present = request.form.get(f"{key}_present")
            cleaned = request.form.get(f"{key}_cleaned")
            issue = request.form.get(f"{key}_issue")

            photo = request.files.get(f"{key}_photo")
            filename = None
            if photo and photo.filename and allowed_file(photo.filename):
                safe = secure_filename(photo.filename)
                filename = f"{inspection_id}_{idx}_{j}_{safe}"
                photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

            cur.execute("""INSERT INTO inspection_items
                (inspection_id, area, item, condition_status, present_status,
                 cleaned_status, issue_description, photo_filename)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (inspection_id, area, item, condition, present, cleaned, issue, filename))

    conn.commit()
    cur.close(); conn.close()

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        next_url = request.form.get("next") or url_for("home")

        if username == WORKER_USERNAME and password == WORKER_PASSWORD:
            session["role"] = "worker"
            flash("Logged in as worker.", "success")
            return redirect(next_url)
        elif username == OWNER_USERNAME and password == OWNER_PASSWORD:
            session["role"] = "owner"
            flash("Logged in as owner.", "success")
            return redirect(next_url)
        else:
            flash("Invalid username or password.", "error")

    next_url = request.args.get("next", url_for("home"))
    return render_template("login.html", next=next_url)

@app.route("/logout")
def logout():
    session.pop("role", None)
    flash("Logged out.", "success")
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=True)
