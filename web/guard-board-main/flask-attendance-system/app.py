"""
Factory Attendance Dashboard - Flask Backend
Database: attendance.db 
"""

import sqlite3
import csv
import io
from datetime import datetime, date
from flask import Flask, render_template, jsonify, Response, g
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = str(BASE_DIR / "attendance.db")

DEBUG_MODE = True
HOST = "127.0.0.1"   # IMPORTANT: use localhost for browser
PORT = 5000

app = Flask(__name__)
app.config["DATABASE"] = DATABASE_PATH



def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_db(query, args=(), one=False):
    try:
        cur = get_db().execute(query, args)
        rows = cur.fetchall()
        cur.close()
        results = [dict(row) for row in rows]
        return results[0] if one and results else results
    except Exception as e:
        app.logger.error(f"DB error: {e}")
        return None if one else []


@app.route("/api/status")
def api_status():
    """
    Active operators (IN without later OUT)
    """
    query = """
        SELECT
            o.id AS operator_id,
            o.full_name,
            o.department,
            al.timestamp AS in_time
        FROM operators o
        JOIN attendance_logs al ON o.id = al.operator_id
        WHERE al.event_type = 'IN'
          AND al.id = (
              SELECT MAX(id)
              FROM attendance_logs
              WHERE operator_id = o.id
          )
          AND NOT EXISTS (
              SELECT 1 FROM attendance_logs
              WHERE operator_id = o.id
                AND event_type = 'OUT'
                AND timestamp > al.timestamp
          )
          AND o.is_active = 1
        ORDER BY al.timestamp DESC
    """
    return jsonify(query_db(query))


@app.route("/api/logs/today")
def api_logs_today():
    """
    Today's attendance summary
    """
    today = date.today().isoformat()

    query = """
        SELECT
            o.id AS operator_id,
            o.full_name,
            o.department,
            MIN(CASE WHEN al.event_type = 'IN' THEN al.timestamp END) AS first_in,
            MAX(CASE WHEN al.event_type = 'OUT' THEN al.timestamp END) AS last_out
        FROM operators o
        JOIN attendance_logs al ON o.id = al.operator_id
        WHERE DATE(al.timestamp) = ?
          AND o.is_active = 1
        GROUP BY o.id, o.full_name, o.department
        ORDER BY o.full_name
    """

    logs = query_db(query, [today])

    for row in logs:
        if row["first_in"] and row["last_out"]:
            try:
                start = datetime.fromisoformat(row["first_in"])
                end = datetime.fromisoformat(row["last_out"])
                row["total_minutes"] = int((end - start).total_seconds() / 60)
            except Exception:
                row["total_minutes"] = None
        else:
            row["total_minutes"] = None

    return jsonify(logs)


@app.route("/api/operators")
def api_operators():
    query = """
        SELECT id, badge_id, full_name, department
        FROM operators
        WHERE is_active = 1
        ORDER BY full_name
    """
    return jsonify(query_db(query))


@app.route("/api/export/today")
def api_export_today():
    today = date.today().isoformat()

    query = """
        SELECT
            o.full_name,
            o.department,
            MIN(CASE WHEN al.event_type = 'IN' THEN al.timestamp END) AS first_in,
            MAX(CASE WHEN al.event_type = 'OUT' THEN al.timestamp END) AS last_out
        FROM operators o
        JOIN attendance_logs al ON o.id = al.operator_id
        WHERE DATE(al.timestamp) = ?
          AND o.is_active = 1
        GROUP BY o.id, o.full_name, o.department
        ORDER BY o.full_name
    """

    rows = query_db(query, [today])

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Operator Name", "Department", "First IN", "Last OUT", "Total Duration (min)"])

    for r in rows:
        duration = ""
        if r["first_in"] and r["last_out"]:
            try:
                start = datetime.fromisoformat(r["first_in"])
                end = datetime.fromisoformat(r["last_out"])
                duration = int((end - start).total_seconds() / 60)
            except Exception:
                pass

        writer.writerow([
            r["full_name"],
            r["department"],
            r["first_in"],
            r["last_out"],
            duration
        ])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=attendance_{today}.csv"}
    )


@app.route("/")
def dashboard():
    active_query = """
        SELECT COUNT(DISTINCT o.id) AS count
        FROM operators o
        JOIN attendance_logs al ON o.id = al.operator_id
        WHERE al.event_type = 'IN'
          AND al.id = (
              SELECT MAX(id) FROM attendance_logs WHERE operator_id = o.id
          )
          AND NOT EXISTS (
              SELECT 1 FROM attendance_logs
              WHERE operator_id = o.id
                AND event_type = 'OUT'
                AND timestamp > al.timestamp
          )
          AND o.is_active = 1
    """

    active_count = query_db(active_query, one=True)
    total_count = query_db(
        "SELECT COUNT(*) AS count FROM operators WHERE is_active = 1",
        one=True
    )

    return render_template(
        "dashboard.html",
        active_count=active_count["count"] if active_count else 0,
        total_count=total_count["count"] if total_count else 0,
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
    print("  FACTORY ATTENDANCE DASHBOARD")
    print("=" * 60)
    print(f"  Database: {DATABASE_PATH}")
    print(f"  Server:   http://{HOST}:{PORT}")
    print("=" * 60)
    print()
    print("  Endpoints:")
    print("  - GET /                  Dashboard")
    print("  - GET /daily-report      Daily Report")
    print("  - GET /api/status        Active Operators")
    print("  - GET /api/logs/today    Today's Logs")
    print("  - GET /api/operators     All Operators")
    print("  - GET /api/export/today  Export CSV")
    print()
    print("=" * 60)

    app.run(host=HOST, port=PORT, debug=DEBUG_MODE)
