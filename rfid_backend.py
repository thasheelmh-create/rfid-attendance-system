import json
import psycopg2
import paho.mqtt.client as mqtt
from datetime import date, datetime

# ---------- MQTT CONFIG ----------
MQTT_BROKER = "mqtt.local"  # YOUR IP
MQTT_PORT   = 1883
MQTT_TOPIC  = "rfidscan"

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

def uid_exists(uid):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM rfid_users WHERE uid = %s;", (uid,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result  # None if not exists

def attendance_exists_today(uid, venue_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT 1 FROM attendance
        WHERE uid = %s
        AND venue_id = %s
        AND DATE(timestamp) = %s;
    """, (uid, venue_id, date.today()))

    exists = cur.fetchone() is not None

    cur.close()
    conn.close()
    return exists

def add_new_user(uid):
    name = input(f"🆕 New card detected ({uid}). Enter name: ").strip()

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO rfid_users (uid, name) VALUES (%s, %s);",
        (uid, name)
    )
    conn.commit()
    cur.close()
    conn.close()

    print(f"✅ User '{name}' registered successfully")

def insert_attendance(uid, reader_id, venue_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO attendance (uid, reader_id, venue_id, timestamp)
        VALUES (%s, %s, %s, %s);
    """, (uid, reader_id, venue_id, datetime.now()))

    conn.commit()
    cur.close()
    conn.close()

    print("📝 Attendance logged")

    

# ---------- MQTT CALLBACKS ----------
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ Connected to MQTT broker")
        client.subscribe(MQTT_TOPIC)
        print(f"📡 Subscribed to topic: {MQTT_TOPIC}")
    else:
        print("❌ MQTT connection failed:", rc)

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)

        uid = data.get("uid")
        reader_id = data.get("reader_id")
        venue_id = data.get("venue_id")

        print("\n📥 RFID EVENT RECEIVED")
        print("UID       :", uid)
        print("Reader ID :", reader_id)
        print("Venue ID  :", venue_id)

        user = uid_exists(uid)

        if not user:
            add_new_user(uid)
        else:
            print(f"👤 Welcome back, {user[0]}")

        # 🚫 DUPLICATE CHECK
        if attendance_exists_today(uid, venue_id):
            print("⛔ ENTRY REJECTED: Already checked in today")
            return

        insert_attendance(uid, reader_id, venue_id)

    except Exception as e:
        print("⚠ Error processing message:", e)
        print("Raw payload:", msg.payload)

# ---------- MQTT CLIENT ----------
client = mqtt.Client(client_id="python_rfid_backend")
client.on_connect = on_connect
client.on_message = on_message

print("🔌 Connecting to MQTT broker...")
client.connect(MQTT_BROKER, MQTT_PORT, 60)

client.loop_forever()
