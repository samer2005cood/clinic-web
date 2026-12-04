import os
import sqlite3
import uuid
from datetime import datetime
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
)
from werkzeug.utils import secure_filename

app = Flask(__name__, template_folder=".")
app.secret_key = os.environ.get("SECRET_KEY", "clinic_secret_key_change_me")

DB_NAME = os.environ.get("DB_NAME", "clinic_database.db")
UPLOAD_FOLDER = os.path.join("static", "uploads")
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}


# =========================================================
# قاموس الترجمة (عربي / إنجليزي)
# =========================================================

TRANSLATIONS = {
    "ar": {
        "app_title": "نظام إدارة العيادة الشامل",
        "sidebar_title": "إدارة العيادة",
        "login_sub": "مرحباً بك — سجل دخولك للمتابعة",
        "username": "اسم المستخدم",
        "password": "كلمة المرور",
        "login_btn": "تسجيل الدخول",
        "default_creds": "بيانات الدخول الافتراضية: admin / 1234",
        "bad_login": "اسم المستخدم أو كلمة المرور غير صحيحة",
        "nav_dashboard": "لوحة التحكم",
        "nav_patients": "المرضى",
        "nav_doctors": "الأطباء",
        "nav_appointments": "الحجوزات",
        "nav_records": "السجلات الطبية",
        "nav_prescriptions": "الروشتات",
        "nav_invoices": "الفواتير",
        "nav_users": "المستخدمين",
        "logout": "تسجيل الخروج",
        "lang_toggle": "English",
        "light_mode": "الوضع الفاتح",
        "dark_mode": "الوضع الداكن",
        "stat_patients": "إجمالي المرضى",
        "stat_doctors": "إجمالي الأطباء",
        "stat_appointments": "الحجوزات",
        "stat_prescriptions": "الروشتات",
        "stat_revenue": "إجمالي الإيرادات",
        "today_appointments": "مواعيد اليوم وأحدث الحجوزات",
        "currency": "ج.م",
        "add": "إضافة",
        "save": "حفظ",
        "edit": "تعديل",
        "delete": "حذف",
        "search": "بحث",
        "actions": "إجراءات",
        "print": "طباعة / PDF",
        "col_id": "#",
        "col_name": "الاسم",
        "col_patient": "المريض",
        "col_doctor": "الطبيب",
        "col_age": "العمر",
        "col_gender": "النوع",
        "col_phone": "الهاتف",
        "col_address": "العنوان",
        "col_specialty": "التخصص",
        "col_fee": "سعر الكشف",
        "col_photo": "صورة الطبيب",
        "col_date": "التاريخ",
        "col_time": "الوقت",
        "col_status": "الحالة",
        "col_diagnosis": "التشخيص",
        "col_treatment": "العلاج",
        "col_notes": "ملاحظات",
        "col_medicines": "الأدوية والجرعة",
        "col_service": "الخدمة",
        "col_amount": "المبلغ",
        "col_role": "الصلاحية",
        "male": "ذكر",
        "female": "أنثى",
        "booked": "محجوز",
        "done": "تم",
        "cancelled": "ملغي",
        "paid": "مدفوع",
        "pending": "معلق",
        "all": "الكل",
        "confirm_del": "هل أنت متأكد من الحذف؟",
        "no_data": "لا توجد بيانات حالياً",
        "rx_title": "روشتة طبية",
        "toggle_paid": "تغيير الحالة",
        "saved_ok": "تم الحفظ بنجاح",
    },
    "en": {
        "app_title": "Comprehensive Clinic System",
        "sidebar_title": "Clinic System",
        "login_sub": "Welcome back — Sign in to continue",
        "username": "Username",
        "password": "Password",
        "login_btn": "Sign In",
        "default_creds": "Default credentials: admin / 1234",
        "bad_login": "Invalid username or password",
        "nav_dashboard": "Dashboard",
        "nav_patients": "Patients",
        "nav_doctors": "Doctors",
        "nav_appointments": "Appointments",
        "nav_records": "Medical Records",
        "nav_prescriptions": "Prescriptions",
        "nav_invoices": "Invoices",
        "nav_users": "Users",
        "logout": "Sign Out",
        "lang_toggle": "العربية",
        "light_mode": "Light Mode",
        "dark_mode": "Dark Mode",
        "stat_patients": "Total Patients",
        "stat_doctors": "Total Doctors",
        "stat_appointments": "Appointments",
        "stat_prescriptions": "Prescriptions",
        "stat_revenue": "Total Revenue",
        "today_appointments": "Today's & Recent Appointments",
        "currency": "EGP",
        "add": "Add",
        "save": "Save",
        "edit": "Edit",
        "delete": "Delete",
        "search": "Search",
        "actions": "Actions",
        "print": "Print / PDF",
        "col_id": "#",
        "col_name": "Name",
        "col_patient": "Patient",
        "col_doctor": "Doctor",
        "col_age": "Age",
        "col_gender": "Gender",
        "col_phone": "Phone",
        "col_address": "Address",
        "col_specialty": "Specialty",
        "col_fee": "Fee",
        "col_photo": "Doctor Photo",
        "col_date": "Date",
        "col_time": "Time",
        "col_status": "Status",
        "col_diagnosis": "Diagnosis",
        "col_treatment": "Treatment",
        "col_notes": "Notes",
        "col_medicines": "Medicines & Dosage",
        "col_service": "Service",
        "col_amount": "Amount",
        "col_role": "Role",
        "male": "Male",
        "female": "Female",
        "booked": "Booked",
        "done": "Completed",
        "cancelled": "Cancelled",
        "paid": "Paid",
        "pending": "Pending",
        "all": "All",
        "confirm_del": "Are you sure you want to delete this?",
        "no_data": "No records found",
        "rx_title": "Medical Prescription",
        "toggle_paid": "Toggle Status",
        "saved_ok": "Saved successfully",
    },
}


# =========================================================
# قاعدة البيانات
# =========================================================

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def create_database():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'Admin'
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            phone TEXT,
            address TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialty TEXT,
            phone TEXT,
            fee REAL DEFAULT 0,
            photo_path TEXT DEFAULT ''
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS medical_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            diagnosis TEXT NOT NULL,
            treatment TEXT,
            notes TEXT,
            date TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            diagnosis TEXT NOT NULL,
            medicines TEXT NOT NULL,
            notes TEXT,
            date TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER,
            service TEXT NOT NULL,
            amount REAL NOT NULL,
            status TEXT NOT NULL,
            date TEXT NOT NULL
        )
    """)

    for sql in [
        "ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'Admin'",
        "ALTER TABLE doctors ADD COLUMN fee REAL DEFAULT 0",
        "ALTER TABLE doctors ADD COLUMN photo_path TEXT DEFAULT ''",
    ]:
        try:
            c.execute(sql)
        except sqlite3.OperationalError:
            pass

    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("admin", "1234", "Admin"))

    conn.commit()
    conn.close()


create_database()


# =========================================================
# مساعدات القوالب والجلسة
# =========================================================

@app.context_processor
def inject_globals():
    lang = session.get("lang", "ar")
    theme = session.get("theme", "dark")
    return {
        "lang": lang,
        "dir": "rtl" if lang == "ar" else "ltr",
        "theme": theme,
        "t": TRANSLATIONS[lang],
        "current_user": session.get("user", ""),
    }


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def save_uploaded_photo(file_storage):
    if not file_storage or not file_storage.filename:
        return ""
    ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
    if ext not in ALLOWED_EXT:
        return ""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    filename = secure_filename(f"doc_{uuid.uuid4().hex[:10]}.{ext}")
    file_storage.save(os.path.join(UPLOAD_FOLDER, filename))
    return f"uploads/{filename}"


# =========================================================
# مسارات اللغة والمظهر والدخول
# =========================================================

@app.route("/toggle-lang")
def toggle_lang():
    session["lang"] = "en" if session.get("lang", "ar") == "ar" else "ar"
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/toggle-theme")
def toggle_theme():
    session["theme"] = "light" if session.get("theme", "dark") == "dark" else "dark"
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "").strip()
        conn = get_db()
        row = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p)).fetchone()
        conn.close()
        if row:
            session["user"] = row["username"]
            session["role"] = row["role"]
            return redirect(url_for("dashboard"))
        lang = session.get("lang", "ar")
        flash(TRANSLATIONS[lang]["bad_login"], "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("user", None)
    session.pop("role", None)
    return redirect(url_for("login"))


# =========================================================
# لوحة التحكم
# =========================================================

@app.route("/")
@login_required
def dashboard():
    conn = get_db()
    today = datetime.now().strftime("%Y-%m-%d")
    stats = {
        "patients": conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
        "doctors": conn.execute("SELECT COUNT(*) FROM doctors").fetchone()[0],
        "appointments": conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0],
        "prescriptions": conn.execute("SELECT COUNT(*) FROM prescriptions").fetchone()[0],
        "revenue": conn.execute("SELECT COALESCE(SUM(amount), 0) FROM invoices WHERE status IN ('مدفوع', 'Paid')").fetchone()[0],
    }
    appointments = conn.execute("""
        SELECT a.id, COALESCE(p.name, '-') AS patient_name, COALESCE(d.name, '-') AS doctor_name,
               a.date, a.time, a.status
        FROM appointments a
        LEFT JOIN patients p ON a.patient_id = p.id
        LEFT JOIN doctors d ON a.doctor_id = d.id
        ORDER BY CASE WHEN a.date = ? THEN 0 ELSE 1 END, a.id DESC
        LIMIT 15
    """, (today,)).fetchall()
    conn.close()
    return render_template("dashboard.html", stats=stats, appointments=appointments, active="dashboard")


# =========================================================
# المرضى
# =========================================================

@app.route("/patients", methods=["GET", "POST"])
@login_required
def patients():
    conn = get_db()
    if request.method == "POST":
        pid = request.form.get("id")
        name = request.form.get("name", "").strip()
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "")
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        if name:
            if pid:
                conn.execute("UPDATE patients SET name=?, age=?, gender=?, phone=?, address=? WHERE id=?",
                             (name, age, gender, phone, address, pid))
            else:
                conn.execute("INSERT INTO patients (name, age, gender, phone, address) VALUES (?, ?, ?, ?, ?)",
                             (name, age, gender, phone, address))
            conn.commit()
        return redirect(url_for("patients"))

    q = request.args.get("q", "").strip()
    if q:
        rows = conn.execute("SELECT * FROM patients WHERE name LIKE ? OR phone LIKE ? ORDER BY id DESC",
                            (f"%{q}%", f"%{q}%")).fetchall()
    else:
        rows = conn.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("patients.html", rows=rows, q=q, active="patients")


@app.route("/patients/delete/<int:pid>", methods=["POST"])
@login_required
def delete_patient(pid):
    conn = get_db()
    conn.execute("DELETE FROM patients WHERE id=?", (pid,))
    conn.commit()
    conn.close()
    return redirect(url_for("patients"))


# =========================================================
# الأطباء (مع الصور)
# =========================================================

@app.route("/doctors", methods=["GET", "POST"])
@login_required
def doctors():
    conn = get_db()
    if request.method == "POST":
        did = request.form.get("id")
        name = request.form.get("name", "").strip()
        specialty = request.form.get("specialty", "").strip()
        phone = request.form.get("phone", "").strip()
        try:
            fee = float(request.form.get("fee") or 0)
        except ValueError:
            fee = 0.0

        photo = save_uploaded_photo(request.files.get("photo"))
        remove_photo = request.form.get("remove_photo") == "1"

        if name:
            if did:
                existing = conn.execute("SELECT photo_path FROM doctors WHERE id=?", (did,)).fetchone()
                final_photo = "" if remove_photo else (photo or (existing["photo_path"] if existing else ""))
                conn.execute("UPDATE doctors SET name=?, specialty=?, phone=?, fee=?, photo_path=? WHERE id=?",
                             (name, specialty, phone, fee, final_photo, did))
            else:
                conn.execute("INSERT INTO doctors (name, specialty, phone, fee, photo_path) VALUES (?, ?, ?, ?, ?)",
                             (name, specialty, phone, fee, photo))
            conn.commit()
        return redirect(url_for("doctors"))

    q = request.args.get("q", "").strip()
    if q:
        rows = conn.execute("SELECT * FROM doctors WHERE name LIKE ? OR specialty LIKE ? ORDER BY id DESC",
                            (f"%{q}%", f"%{q}%")).fetchall()
    else:
        rows = conn.execute("SELECT * FROM doctors ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("doctors.html", rows=rows, q=q, active="doctors")


@app.route("/doctors/delete/<int:did>", methods=["POST"])
@login_required
def delete_doctor(did):
    conn = get_db()
    conn.execute("DELETE FROM doctors WHERE id=?", (did,))
    conn.commit()
    conn.close()
    return redirect(url_for("doctors"))


# =========================================================
# الحجوزات
# =========================================================

@app.route("/appointments", methods=["GET", "POST"])
@login_required
def appointments():
    conn = get_db()
    if request.method == "POST":
        aid = request.form.get("id")
        status = request.form.get("status", "محجوز")
        if aid:
            conn.execute("UPDATE appointments SET status=? WHERE id=?", (status, aid))
        else:
            p_id = request.form.get("patient_id")
            d_id = request.form.get("doctor_id")
            date = request.form.get("date", "")
            time = request.form.get("time", "")
            if p_id and d_id and date and time:
                conn.execute("INSERT INTO appointments (patient_id, doctor_id, date, time, status) VALUES (?, ?, ?, ?, ?)",
                             (p_id, d_id, date, time, status))
        conn.commit()
        return redirect(url_for("appointments"))

    q = request.args.get("q", "").strip()
    status_f = request.args.get("status", "").strip()
    query = """
        SELECT a.id, COALESCE(p.name, '-') AS patient_name, COALESCE(d.name, '-') AS doctor_name,
               a.date, a.time, a.status
        FROM appointments a
        LEFT JOIN patients p ON a.patient_id = p.id
        LEFT JOIN doctors d ON a.doctor_id = d.id
        WHERE 1=1
    """
    params = []
    if q:
        query += " AND (p.name LIKE ? OR d.name LIKE ? OR a.date LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    if status_f:
        query += " AND a.status = ?"
        params.append(status_f)
    query += " ORDER BY a.id DESC"

    rows = conn.execute(query, params).fetchall()
    patients_list = conn.execute("SELECT id, name FROM patients ORDER BY name").fetchall()
    doctors_list = conn.execute("SELECT id, name FROM doctors ORDER BY name").fetchall()
    conn.close()
    return render_template("appointments.html", rows=rows, patients=patients_list, doctors=doctors_list,
                           q=q, status_f=status_f, today=datetime.now().strftime("%Y-%m-%d"), active="appointments")


@app.route("/appointments/delete/<int:aid>", methods=["POST"])
@login_required
def delete_appointment(aid):
    conn = get_db()
    conn.execute("DELETE FROM appointments WHERE id=?", (aid,))
    conn.commit()
    conn.close()
    return redirect(url_for("appointments"))


# =========================================================
# السجلات الطبية
# =========================================================

@app.route("/records", methods=["GET", "POST"])
@login_required
def records():
    conn = get_db()
    if request.method == "POST":
        p_id = request.form.get("patient_id")
        diag = request.form.get("diagnosis", "").strip()
        treat = request.form.get("treatment", "").strip()
        notes = request.form.get("notes", "").strip()
        if p_id and diag:
            conn.execute("INSERT INTO medical_records (patient_id, diagnosis, treatment, notes, date) VALUES (?, ?, ?, ?, ?)",
                         (p_id, diag, treat, notes, datetime.now().strftime("%Y-%m-%d")))
            conn.commit()
        return redirect(url_for("records"))

    q = request.args.get("q", "").strip()
    query = """
        SELECT r.id, COALESCE(p.name, '-') AS patient_name, r.diagnosis, r.treatment, r.notes, r.date
        FROM medical_records r
        LEFT JOIN patients p ON r.patient_id = p.id
        WHERE 1=1
    """
    params = []
    if q:
        query += " AND (p.name LIKE ? OR r.diagnosis LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    query += " ORDER BY r.id DESC"

    rows = conn.execute(query, params).fetchall()
    patients_list = conn.execute("SELECT id, name FROM patients ORDER BY name").fetchall()
    conn.close()
    return render_template("records.html", rows=rows, patients=patients_list, q=q, active="records")


@app.route("/records/delete/<int:rid>", methods=["POST"])
@login_required
def delete_record(rid):
    conn = get_db()
    conn.execute("DELETE FROM medical_records WHERE id=?", (rid,))
    conn.commit()
    conn.close()
    return redirect(url_for("records"))


# =========================================================
# الروشتات الطبية
# =========================================================

@app.route("/prescriptions", methods=["GET", "POST"])
@login_required
def prescriptions():
    conn = get_db()
    if request.method == "POST":
        rx_id = request.form.get("id")
        p_id = request.form.get("patient_id")
        d_id = request.form.get("doctor_id")
        diag = request.form.get("diagnosis", "").strip()
        meds = request.form.get("medicines", "").strip()
        notes = request.form.get("notes", "").strip()
        if p_id and d_id and diag and meds:
            if rx_id:
                conn.execute("UPDATE prescriptions SET patient_id=?, doctor_id=?, diagnosis=?, medicines=?, notes=? WHERE id=?",
                             (p_id, d_id, diag, meds, notes, rx_id))
            else:
                conn.execute("INSERT INTO prescriptions (patient_id, doctor_id, diagnosis, medicines, notes, date) VALUES (?, ?, ?, ?, ?, ?)",
                             (p_id, d_id, diag, meds, notes, datetime.now().strftime("%Y-%m-%d")))
            conn.commit()
        return redirect(url_for("prescriptions"))

    q = request.args.get("q", "").strip()
    query = """
        SELECT rx.id, rx.patient_id, rx.doctor_id,
               COALESCE(p.name, '-') AS patient_name,
               COALESCE(d.name, '-') AS doctor_name,
               rx.diagnosis, rx.medicines, COALESCE(rx.notes, '') AS notes, rx.date
        FROM prescriptions rx
        LEFT JOIN patients p ON rx.patient_id = p.id
        LEFT JOIN doctors d ON rx.doctor_id = d.id
        WHERE 1=1
    """
    params = []
    if q:
        query += " AND (p.name LIKE ? OR d.name LIKE ? OR rx.diagnosis LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    query += " ORDER BY rx.id DESC"

    rows = conn.execute(query, params).fetchall()
    patients_list = conn.execute("SELECT id, name FROM patients ORDER BY name").fetchall()
    doctors_list = conn.execute("SELECT id, name FROM doctors ORDER BY name").fetchall()
    conn.close()
    return render_template("prescriptions.html", rows=rows, patients=patients_list, doctors=doctors_list, q=q, active="prescriptions")


@app.route("/prescriptions/print/<int:rx_id>")
@login_required
def print_prescription(rx_id):
    conn = get_db()
    rx = conn.execute("""
        SELECT rx.*, COALESCE(p.name, '-') AS patient_name, COALESCE(d.name, '-') AS doctor_name,
               COALESCE(d.specialty, '') AS doctor_specialty
        FROM prescriptions rx
        LEFT JOIN patients p ON rx.patient_id = p.id
        LEFT JOIN doctors d ON rx.doctor_id = d.id
        WHERE rx.id = ?
    """, (rx_id,)).fetchone()
    conn.close()
    if not rx:
        return redirect(url_for("prescriptions"))
    return render_template("prescription_print.html", rx=rx)


@app.route("/prescriptions/delete/<int:rx_id>", methods=["POST"])
@login_required
def delete_prescription(rx_id):
    conn = get_db()
    conn.execute("DELETE FROM prescriptions WHERE id=?", (rx_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("prescriptions"))


# =========================================================
# الفواتير والحسابات
# =========================================================

@app.route("/invoices", methods=["GET", "POST"])
@login_required
def invoices():
    conn = get_db()
    if request.method == "POST":
        p_id = request.form.get("patient_id")
        d_id = request.form.get("doctor_id") or None
        service = request.form.get("service", "").strip()
        try:
            amount = float(request.form.get("amount") or 0)
        except ValueError:
            amount = 0.0
        status = request.form.get("status", "مدفوع")
        if p_id and service and amount > 0:
            conn.execute("INSERT INTO invoices (patient_id, doctor_id, service, amount, status, date) VALUES (?, ?, ?, ?, ?, ?)",
                         (p_id, d_id, service, amount, status, datetime.now().strftime("%Y-%m-%d")))
            conn.commit()
        return redirect(url_for("invoices"))

    q = request.args.get("q", "").strip()
    query = """
        SELECT i.id, COALESCE(p.name, '-') AS patient_name, COALESCE(d.name, '-') AS doctor_name,
               i.service, i.amount, i.status, i.date
        FROM invoices i
        LEFT JOIN patients p ON i.patient_id = p.id
        LEFT JOIN doctors d ON i.doctor_id = d.id
        WHERE 1=1
    """
    params = []
    if q:
        query += " AND (p.name LIKE ? OR i.service LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    query += " ORDER BY i.id DESC"

    rows = conn.execute(query, params).fetchall()
    patients_list = conn.execute("SELECT id, name FROM patients ORDER BY name").fetchall()
    doctors_list = conn.execute("SELECT id, name FROM doctors ORDER BY name").fetchall()
    conn.close()
    return render_template("invoices.html", rows=rows, patients=patients_list, doctors=doctors_list, q=q, active="invoices")


@app.route("/invoices/toggle/<int:inv_id>", methods=["POST"])
@login_required
def toggle_invoice(inv_id):
    conn = get_db()
    row = conn.execute("SELECT status FROM invoices WHERE id=?", (inv_id,)).fetchone()
    if row:
        lang = session.get("lang", "ar")
        new_st = TRANSLATIONS[lang]["pending"] if row["status"] in ("مدفوع", "Paid") else TRANSLATIONS[lang]["paid"]
        conn.execute("UPDATE invoices SET status=? WHERE id=?", (new_st, inv_id))
        conn.commit()
    conn.close()
    return redirect(url_for("invoices"))


@app.route("/invoices/delete/<int:inv_id>", methods=["POST"])
@login_required
def delete_invoice(inv_id):
    conn = get_db()
    conn.execute("DELETE FROM invoices WHERE id=?", (inv_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("invoices"))


# =========================================================
# المستخدمين
# =========================================================

@app.route("/users", methods=["GET", "POST"])
@login_required
def users():
    conn = get_db()
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "").strip()
        r = request.form.get("role", "Receptionist")
        if u and p:
            try:
                conn.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (u, p, r))
                conn.commit()
            except sqlite3.IntegrityError:
                pass
        return redirect(url_for("users"))

    rows = conn.execute("SELECT id, username, COALESCE(role, 'Admin') AS role FROM users ORDER BY id").fetchall()
    conn.close()
    return render_template("users.html", rows=rows, active="users")


@app.route("/users/delete/<int:uid>", methods=["POST"])
@login_required
def delete_user(uid):
    conn = get_db()
    row = conn.execute("SELECT username FROM users WHERE id=?", (uid,)).fetchone()
    if row and row["username"] != "admin":
        conn.execute("DELETE FROM users WHERE id=?", (uid,))
        conn.commit()
    conn.close()
    return redirect(url_for("users"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
