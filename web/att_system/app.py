"""
Factory Attendance Dashboard - Flask Backend
=============================================
A minimal, industrial-grade dashboard for monitoring factory attendance.

Run with: python app.py
Database: attendance.db (SQLite)
"""

import sqlite3
import csv
import io
from datetime import datetime, date
from flask import Flask, render_template, jsonify, Response, g
from functools import wraps


from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = str(BASE_DIR / "attendance.db")

DEBUG_MODE = True
HOST = '0.0.0.0'
PORT = 5000

app = Flask(__name__)
app.config['DATABASE'] = DATABASE_PATH



def get_db():
    """
    Opens a new database connection if there is none yet for the current request.
    """
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row  # Enable dict-like row access
    return g.db


@app.teardown_appcontext
def close_db(error):
    """
    Closes the database connection at the end of request.
    """
    db = g.pop('db', None)
    if db is not None:
        db.close()


def query_db(query, args=(), one=False):
    """
    Execute a query and return results as list of dicts.
    
    Args:
        query: SQL query string
        args: Query parameters
        one: If True, return only first result
    
    Returns:
        List of dicts or single dict if one=True
    """
    try:
        cur = get_db().execute(query, args)
        rv = cur.fetchall()
        cur.close()
        
        if not rv:
            return None if one else []
        
        # Convert Row objects to dicts
        result = [dict(row) for row in rv]
        return result[0] if one else result
    except sqlite3.Error as e:
        app.logger.error(f"Database error: {e}")
        return None if one else []


def db_exists():
    """
    Check if database file exists and has required tables.
    """
    try:
        db = get_db()
        tables = query_db(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('operators', 'attendance_logs', 'system_logs')"
        )
        return len(tables) == 3
    except:
        return False


# =============================================================================
# API ENDPOINTS
# =============================================================================

@app.route('/api/status')
def api_status():
    """
    GET /api/status
    
    Returns currently ACTIVE operators.
    An operator is active if they have an 'IN' event without a corresponding later 'OUT'.
    
    Response:
        [
            {
                "operator_id": 1,
                "full_name": "John Doe",
                "department": "Assembly",
                "in_time": "2024-01-15 08:30:00"
            },
            ...
        ]
    """
    query = """
        SELECT 
            o.id as operator_id,
            o.full_name,
            o.department,
            al.timestamp as in_time
        FROM operators o
        INNER JOIN attendance_logs al ON o.id = al.operator_id
        WHERE al.event_type = 'IN'
        AND al.id = (
            SELECT MAX(al2.id) 
            FROM attendance_logs al2 
            WHERE al2.operator_id = o.id
        )
        AND NOT EXISTS (
            SELECT 1 FROM attendance_logs al3
            WHERE al3.operator_id = o.id
            AND al3.event_type = 'OUT'
            AND al3.timestamp > al.timestamp
        )
        AND o.is_active = 1
        ORDER BY al.timestamp DESC
    """
    
    active_operators = query_db(query)
    return jsonify(active_operators)

@app.route("/api/occupancy")
def api_occupancy():
    from raspberry_pi.occupancy_state import get_occupancy
    return jsonify({"occupancy": get_occupancy()})

@app.route('/api/logs/today')
def api_logs_today():
    """
    GET /api/logs/today
    
    Returns today's attendance logs grouped by operator.
    
    Response:
        [
            {
                "operator_id": 1,
                "full_name": "John Doe",
                "department": "Assembly",
                "first_in": "2024-01-15 08:30:00",
                "last_out": "2024-01-15 17:00:00",
                "total_minutes": 510
            },
            ...
        ]
    """
    today = date.today().isoformat()
    
    query = """
        SELECT 
            o.id as operator_id,
            o.full_name,
            o.department,
            MIN(CASE WHEN al.event_type = 'IN' THEN al.timestamp END) as first_in,
            MAX(CASE WHEN al.event_type = 'OUT' THEN al.timestamp END) as last_out
        FROM operators o
        INNER JOIN attendance_logs al ON o.id = al.operator_id
        WHERE DATE(al.timestamp) = ?
        AND o.is_active = 1
        GROUP BY o.id, o.full_name, o.department
        ORDER BY o.full_name
    """
    
    logs = query_db(query, [today])
    
    # Calculate duration for each operator
    for log in logs:
        if log['first_in'] and log['last_out']:
            try:
                in_time = datetime.fromisoformat(log['first_in'])
                out_time = datetime.fromisoformat(log['last_out'])
                duration = (out_time - in_time).total_seconds() / 60
                log['total_minutes'] = int(duration)
            except:
                log['total_minutes'] = None
        else:
            log['total_minutes'] = None
    
    return jsonify(logs)


@app.route('/api/operators')
def api_operators():
    """
    GET /api/operators
    
    Returns list of all active operators (is_active = true).
    
    Response:
        [
            {
                "id": 1,
                "badge_id": 101,
                "full_name": "John Doe",
                "department": "Assembly"
            },
            ...
        ]
    """
    query = """
        SELECT id, badge_id, full_name, department
        FROM operators
        WHERE is_active = 1
        ORDER BY full_name
    """
    
    operators = query_db(query)
    return jsonify(operators)


@app.route('/api/export/today')
def api_export_today():
    """
    GET /api/export/today
    
    Exports today's attendance summary as CSV.
    
    Returns:
        CSV file download with columns:
        - Operator Name
        - Department
        - First IN
        - Last OUT
        - Total Duration (minutes)
    """
    today = date.today().isoformat()
    
    query = """
        SELECT 
            o.full_name as "Operator Name",
            o.department as "Department",
            MIN(CASE WHEN al.event_type = 'IN' THEN al.timestamp END) as "First IN",
            MAX(CASE WHEN al.event_type = 'OUT' THEN al.timestamp END) as "Last OUT"
        FROM operators o
        INNER JOIN attendance_logs al ON o.id = al.operator_id
        WHERE DATE(al.timestamp) = ?
        AND o.is_active = 1
        GROUP BY o.id, o.full_name, o.department
        ORDER BY o.full_name
    """
    
    logs = query_db(query, [today])
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['Operator Name', 'Department', 'First IN', 'Last OUT', 'Total Duration (min)'])
    
    # Write data rows
    for log in logs:
        first_in = log.get('First IN', '')
        last_out = log.get('Last OUT', '')
        
        # Calculate duration
        duration = ''
        if first_in and last_out:
            try:
                in_time = datetime.fromisoformat(first_in)
                out_time = datetime.fromisoformat(last_out)
                duration = int((out_time - in_time).total_seconds() / 60)
            except:
                pass
        
        writer.writerow([
            log.get('Operator Name', ''),
            log.get('Department', ''),
            first_in,
            last_out,
            duration
        ])
    
    # Generate filename with date
    filename = f"attendance_report_{today}.csv"
    
    # Return CSV response
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


# =============================================================================
# WEB PAGES (HTML TEMPLATES)
# =============================================================================

@app.route('/')
def dashboard():
    """
    Main dashboard page showing:
    - Summary cards (active count, total operators, date)
    - Table of currently active operators
    """
    # Get active operators count
    active_query = """
        SELECT COUNT(DISTINCT o.id) as count
        FROM operators o
        INNER JOIN attendance_logs al ON o.id = al.operator_id
        WHERE al.event_type = 'IN'
        AND al.id = (
            SELECT MAX(al2.id) 
            FROM attendance_logs al2 
            WHERE al2.operator_id = o.id
        )
        AND NOT EXISTS (
            SELECT 1 FROM attendance_logs al3
            WHERE al3.operator_id = o.id
            AND al3.event_type = 'OUT'
            AND al3.timestamp > al.timestamp
        )
        AND o.is_active = 1
    """
    active_result = query_db(active_query, one=True)
    active_count = active_result['count'] if active_result else 0
    
    # Get total operators count
    total_result = query_db("SELECT COUNT(*) as count FROM operators WHERE is_active = 1", one=True)
    total_count = total_result['count'] if total_result else 0
    
    # Current date
    current_date = datetime.now().strftime('%A, %B %d, %Y')
    current_time = datetime.now().strftime('%H:%M:%S')
    
    return render_template(
        'dashboard.html',
        active_count=active_count,
        total_count=total_count,
        current_date=current_date,
        current_time=current_time
    )


@app.route('/daily-report')
def daily_report():
    """
    Daily report page showing:
    - Table of all attendance logs for today
    - Export CSV button
    """
    current_date = datetime.now().strftime('%A, %B %d, %Y')
    return render_template('daily_report.html', current_date=current_date)


# =============================================================================
# ERROR HANDLERS
# =============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Internal server error'}), 500


# =============================================================================
# STARTUP
# =============================================================================

if __name__ == '__main__':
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
