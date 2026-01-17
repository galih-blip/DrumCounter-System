from flask import Flask, request, jsonify
from flask_cors import CORS
import uuid, datetime, smtplib
from email.message import EmailMessage

app = Flask(__name__)
CORS(app)

users = {}      # simulasi database
login_logs = []


# ================= SIGNUP =================
@app.route("/signup", methods=["POST"])
def signup():
    data = request.json

    token = str(uuid.uuid4())
    expire = datetime.datetime.now() + datetime.timedelta(hours=24)

    users[token] = {
        "data": data,
        "expire": expire,
        "active": False,
        "approved": None    # None = menunggu admin
    }

    send_email(data["email"], token)

    return jsonify({
        "success": True,
        "message": "Email aktivasi telah dikirim. Silakan cek email Anda."
    })


# ================= AKTIVASI USER =================
@app.route("/activate/<token>")
def activate(token):
    user = users.get(token)

    if not user:
        return "Token tidak valid"

    if datetime.datetime.now() > user["expire"]:
        return "Link aktivasi kadaluarsa"

    user["active"] = True

    # kirim email ke admin untuk persetujuan
    send_email_admin(user["data"]["email"], token)

    return "Akun berhasil diaktivasi. Menunggu persetujuan admin."


# ================= LOGIN =================
@app.route("/login", methods=["POST"])
def login():
    data = request.json

    for u in users.values():

        # === JIKA DITOLAK ADMIN ===
        if (
            u["active"] and
            u["approved"] is False and
            u["data"]["nip"] == data["nip"]
        ):
            return jsonify({
                "success": False,
                "message": "anda tidak diizinkan masuk"
            })

        # === JIKA DIIZINKAN ADMIN ===
        if (
            u["active"] and
            u["approved"] is True and
            u["data"]["nip"] == data["nip"] and
            u["data"]["password"] == data["password"]
        ):
            login_logs.append({
                "nip": data["nip"],
                "email": u["data"]["email"],
                "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            return jsonify({"success": True})

    return jsonify({
        "success": False,
        "message": "Akun belum disetujui admin"
    })


# ================= EMAIL AKTIVASI USER =================
def send_email(to, token):
    msg = EmailMessage()
    msg.set_content(
        f"""
Aktivasi Akun Drum Counter System

Klik link berikut untuk aktivasi:
http://10.181.39.24:5000/activate/{token}

Link berlaku 24 jam.
"""
    )
    msg["Subject"] = "Aktivasi Akun Drum Counter"
    msg["From"] = "noreply@drumcounter.com"
    msg["To"] = to

    with smtplib.SMTP("smtp.gmail.com", 587) as s:
        s.starttls()
        s.login("drumcountersystem@gmail.com", "alfrgfkrwawwjcic")
        s.send_message(msg)


# ================= EMAIL KE ADMIN =================
def send_email_admin(user_email, token):
    msg = EmailMessage()
    msg.set_content(f"""
User baru telah mengaktivasi akun Drum Counter System.

Email User : {user_email}

PILIHAN ADMIN:

IZINKAN:
http://10.181.39.24:5000/admin/approve/{token}

TOLAK:
http://10.181.39.24:5000/admin/reject/{token}
""")

    msg["Subject"] = "Persetujuan Akun Drum Counter"
    msg["From"] = "noreply@drumcounter.com"
    msg["To"] = "drumcountersystem@gmail.com"

    with smtplib.SMTP("smtp.gmail.com", 587) as s:
        s.starttls()
        s.login("drumcountersystem@gmail.com", "alfrgfkrwawwjcic")
        s.send_message(msg)


# ================= EMAIL KE USER =================
def send_email_user(to, subject, content):
    msg = EmailMessage()
    msg.set_content(content)
    msg["Subject"] = subject
    msg["From"] = "noreply@drumcounter.com"
    msg["To"] = to

    with smtplib.SMTP("smtp.gmail.com", 587) as s:
        s.starttls()
        s.login("drumcountersystem@gmail.com", "alfrgfkrwawwjcic")
        s.send_message(msg)


# ================= ADMIN IZINKAN =================
@app.route("/admin/approve/<token>")
def admin_approve(token):
    user = users.get(token)
    if not user:
        return "Token tidak valid"

    user["approved"] = True

    send_email_user(
        user["data"]["email"],
        "Akun Disetujui",
        "Anda diizinkan masuk halaman monitoring, silakan login."
    )

    return "AKUN USER TELAH DIIZINKAN"


# ================= ADMIN TOLAK =================
@app.route("/admin/reject/<token>")
def admin_reject(token):
    user = users.get(token)
    if not user:
        return "Token tidak valid"

    user["approved"] = False

    send_email_user(
        user["data"]["email"],
        "Akun Ditolak",
        "Anda tidak diizinkan masuk halaman monitoring karena bukan pegawai perusahaan."
    )

    return "AKUN USER TELAH DITOLAK"


# ================= LIST USERS =================
@app.route("/users")
def list_users():
    data = []
    for u in users.values():
        data.append({
            "nama": u["data"]["nama"],
            "nip": u["data"]["nip"],
            "email": u["data"]["email"],
            "jabatan": u["data"]["jabatan"],
            "active": u["active"],
            "approved": u["approved"]
        })
    return jsonify(data)


# ================= LOGIN LOG =================
@app.route("/logins")
def list_logins():
    return jsonify(login_logs)


if __name__ == "__main__":
    app.run()
