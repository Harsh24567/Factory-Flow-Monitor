-- Factory Attendance System Database Schema

-- Operators table
CREATE TABLE IF NOT EXISTS operators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    badge_id INTEGER UNIQUE NOT NULL,
    employee_id TEXT UNIQUE,
    full_name TEXT NOT NULL,
    department TEXT,
    shift_pattern TEXT CHECK(shift_pattern IN ('Morning', 'Evening', 'Night')),
    is_active BOOLEAN DEFAULT 1,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Attendance logs
CREATE TABLE IF NOT EXISTS attendance_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operator_id INTEGER NOT NULL,
    event_type TEXT CHECK(event_type IN ('IN', 'OUT', 'BREAK_START', 'BREAK_END')) NOT NULL,
    event_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    detection_confidence REAL DEFAULT 1.0,
    camera_id INTEGER DEFAULT 1,
    badge_position_x INTEGER,
    badge_position_y INTEGER,
    snapshot_path TEXT,
    notes TEXT,
    FOREIGN KEY (operator_id) REFERENCES operators(id) ON DELETE CASCADE
);

-- System events and audit log
CREATE TABLE IF NOT EXISTS system_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_level TEXT CHECK(log_level IN ('INFO', 'WARNING', 'ERROR', 'CRITICAL')),
    component TEXT,
    message TEXT,
    details TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Shifts schedule
CREATE TABLE IF NOT EXISTS shift_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operator_id INTEGER,
    scheduled_date DATE NOT NULL,
    shift_type TEXT NOT NULL,
    scheduled_start TIME,
    scheduled_end TIME,
    actual_start TIME,
    actual_end TIME,
    FOREIGN KEY (operator_id) REFERENCES operators(id) ON DELETE CASCADE
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_attendance_operator ON attendance_logs(operator_id);
CREATE INDEX IF NOT EXISTS idx_attendance_time ON attendance_logs(event_time);
CREATE INDEX IF NOT EXISTS idx_shift_schedule ON shift_schedule(scheduled_date, operator_id);
CREATE INDEX IF NOT EXISTS idx_system_logs_time ON system_logs(timestamp);

-- Trigger to update operator modification timestamp
CREATE TRIGGER IF NOT EXISTS update_operator_timestamp 
AFTER UPDATE ON operators
BEGIN
    UPDATE operators SET updated_date = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;