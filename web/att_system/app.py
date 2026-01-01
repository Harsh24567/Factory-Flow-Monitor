import sqlite3
import csv
import io
from datetime import datetime, date
from flask import Flask, render_template, jsonify, Response, g
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = BASE_DIR / "attendance.db"

DEBUG_MODE = True
HOST = "0.0.0.0"
PORT = 5000

app = Flask(__name__)
app.config["DATABASE"] = DATABASE_PATH

print("FLASK USING DB:", DATABASE_PATH)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_db(query, args=(), one=False):
    try:
        cur = get_db().execute(query, args)
        rows = cur.fetchall()
        cur.close()
        data = [dict(r) for r in rows]
        return data[0] if one else data
    except sqlite3.Error as e:
        app.logger.error(f"Database error: {e}")
        return None if one else []


def reset_runtime_state():
    """
    Reset volatile runtime values on server startup.
    Attendance logs remain untouched.
    """
    db = sqlite3.connect(app.config["DATABASE"])
    cur = db.cursor()

    cur.execute("""
        UPDATE system_state
        SET value = 0
        WHERE key IN ('occupancy', 'active_badges')
    """)

    db.commit()
    db.close()

    print("System state reset: occupancy & active_badges set to 0")


@app.route("/api/live-state")
def api_live_state():
    rows = query_db("SELECT key, value FROM system_state")
    data = {r["key"]: r["value"] for r in rows}
    return jsonify({
        "active": data.get("active_badges", 0),
        "count": data.get("occupancy", 0)
    })


@app.route("/api/status")
def api_status():
    """
    Active operators = last event is IN
    """
    query = """
        SELECT 
            o.id AS operator_id,
            o.full_name,
            o.department,
            al.event_time AS in_time
        FROM operators o
        JOIN attendance_logs al ON al.id = (
            SELECT id FROM attendance_logs
            WHERE operator_id = o.id
            ORDER BY event_time DESC
            LIMIT 1
        )
        WHERE al.event_type = 'IN'
        AND o.is_active = 1
        ORDER BY al.event_time DESC
    """
    return jsonify(query_db(query))


@app.route("/api/logs/today")
def api_logs_today():
    today = date.today().isoformat()

    query = """
        SELECT
            o.full_name,
            o.department,
            MIN(CASE WHEN al.event_type='IN' THEN al.event_time END) AS first_in,
            MAX(CASE WHEN al.event_type='OUT' THEN al.event_time END) AS last_out
        FROM operators o
        JOIN attendance_logs al ON o.id = al.operator_id
        WHERE DATE(al.event_time) = ?
        AND o.is_active = 1
        GROUP BY o.id
        ORDER BY o.full_name
    """

    logs = query_db(query, [today])

    for r in logs:
        if r["first_in"] and r["last_out"]:
            t1 = datetime.fromisoformat(r["first_in"])
            t2 = datetime.fromisoformat(r["last_out"])
            r["total_minutes"] = int((t2 - t1).total_seconds() / 60)
        else:
            r["total_minutes"] = None

    return jsonify(logs)


@app.route("/api/operators")
def api_operators():
    return jsonify(query_db(
        "SELECT id, badge_id, full_name, department FROM operators WHERE is_active=1"
    ))


@app.route("/api/export/today")
def api_export_today():
    today = date.today().isoformat()

    query = """
        SELECT
            o.full_name,
            o.department,
            MIN(CASE WHEN al.event_type='IN' THEN al.event_time END),
            MAX(CASE WHEN al.event_type='OUT' THEN al.event_time END)
        FROM operators o
        JOIN attendance_logs al ON o.id = al.operator_id
        WHERE DATE(al.event_time)=?
        GROUP BY o.id
    """

    rows = query_db(query, [today])

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Department", "First IN", "Last OUT", "Total Minutes"])

    for r in rows:
        duration = ""
        if r[2] and r[3]:
            t1 = datetime.fromisoformat(r[2])
            t2 = datetime.fromisoformat(r[3])
            duration = int((t2 - t1).total_seconds() / 60)

        writer.writerow([r[0], r[1], r[2], r[3], duration])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=attendance_{today}.csv"}
    )


@app.route("/")
def dashboard():
    total = query_db(
        "SELECT COUNT(*) AS c FROM operators WHERE is_active=1",
        one=True
    )["c"]

    return render_template(
        "dashboard.html",
        total_count=total,
        current_date=datetime.now().strftime("%A, %B %d, %Y"),
        current_time=datetime.now().strftime("%H:%M:%S")
    )


@app.route("/daily-report")
def daily_report():
    return render_template(
        "daily_report.html",
        current_date=datetime.now().strftime("%A, %B %d, %Y")
    )


if __name__ == "__main__":
    print("=" * 60)
    print("FACTORY ATTENDANCE DASHBOARD")
    print("=" * 60)
    print("Database:", DATABASE_PATH)
    print("Server: http://localhost:5000")
    print("=" * 60)

    reset_runtime_state()

    app.run(host=HOST, port=PORT, debug=DEBUG_MODE)
