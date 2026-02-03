from flask import Flask, render_template, request
import psycopg2
from datetime import datetime

app = Flask(__name__)

# ---------- DATABASE CONFIG ----------
DB_CONFIG = {
    "host": "localhost",
    "database": "rfid_attendance",
    "user": "postgres",
    "password": "Root",
    "port": 5432
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

# ---------- HOME ROUTE ----------
@app.route("/", methods=["GET", "POST"])
def index():
    search_uid = request.form.get("uid", "").strip()
    search_name = request.form.get("name", "").strip()
    search_date = request.form.get("date", "").strip()

    conn = get_connection()
    cur = conn.cursor()

    # Base query
    query = """
        SELECT a.uid, u.name, a.timestamp
        FROM attendance a
        JOIN rfid_users u ON a.uid = u.uid
        WHERE 1=1
    """
    params = []

    if search_uid:
        query += " AND a.uid ILIKE %s"
        params.append(f"%{search_uid}%")
    if search_name:
        query += " AND u.name ILIKE %s"
        params.append(f"%{search_name}%")
    if search_date:
        query += " AND DATE(a.timestamp) = %s"
        params.append(search_date)

    query += " ORDER BY a.timestamp DESC LIMIT 100"

    cur.execute(query, params)
    rows = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("index.html", attendance=rows,
                           uid=search_uid, name=search_name, date=search_date)

if __name__ == "__main__":
    app.run(debug=True)
