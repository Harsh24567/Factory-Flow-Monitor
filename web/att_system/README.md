# Factory Attendance Dashboard

A minimal, industrial-grade Flask dashboard for monitoring factory operator attendance.

## Features

- **Real-time Dashboard**: View currently active operators with auto-refresh (10s)
- **Daily Reports**: View attendance logs with IN/OUT times and duration
- **CSV Export**: Download daily attendance reports as CSV
- **RESTful API**: Clean API endpoints for integration

---

## Quick Start

### 1. Install Dependencies

```bash
pip install flask
```

### 2. Initialize Database (Optional - for testing)

```bash
python init_db.py
```

This creates `attendance.db` with sample data.

### 3. Run the Server

```bash
python app.py
```

Server starts at: `http://localhost:5000`

---

## File Structure

```
flask-attendance-system/
├── app.py              # Main Flask application
├── init_db.py          # Database initialization script
├── attendance.db       # SQLite database (created on first run)
├── templates/
│   ├── base.html       # Base template with navigation
│   ├── dashboard.html  # Main dashboard page
│   └── daily_report.html  # Daily report page
└── README.md           # This file
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/status` | GET | Currently active operators |
| `/api/logs/today` | GET | Today's attendance logs |
| `/api/operators` | GET | All active operators |
| `/api/export/today` | GET | Export CSV |

### Example: Get Active Operators

```bash
curl http://localhost:5000/api/status
```

Response:
```json
[
  {
    "operator_id": 1,
    "full_name": "John Smith",
    "department": "Assembly",
    "in_time": "2024-01-15 08:30:00"
  }
]
```

---

## Configuration

Edit `app.py` to change:

```python
DATABASE_PATH = 'attendance.db'  # Database file path
DEBUG_MODE = True                # Debug mode
HOST = '0.0.0.0'                 # Server host
PORT = 5000                      # Server port
```

---

## Database Schema

### operators
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| badge_id | INTEGER | Badge identifier |
| full_name | TEXT | Operator name |
| department | TEXT | Department |
| is_active | BOOLEAN | Active status |

### attendance_logs
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| operator_id | INTEGER | FK to operators |
| event_type | TEXT | 'IN' or 'OUT' |
| badge_position_x | INTEGER | X coordinate |
| badge_position_y | INTEGER | Y coordinate |
| timestamp | DATETIME | Event time |

### system_logs
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| log_level | TEXT | Log level |
| message | TEXT | Log message |
| timestamp | DATETIME | Log time |

---

## Production Deployment

For production, use a WSGI server:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

---

## Notes

- This dashboard is READ-ONLY
- Does not include authentication
- Designed for factory floor displays
- High contrast, large text for readability
- Auto-refresh keeps data current

---

## License

Internal use only.
