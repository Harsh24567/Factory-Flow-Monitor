import sqlite3
from datetime import datetime, timedelta
import random

DATABASE_PATH = 'attendance.db'

def init_database():
    """
    Initialize the database with schema and sample data.
    """
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS operators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            badge_id INTEGER,
            full_name TEXT NOT NULL,
            department TEXT,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            operator_id INTEGER NOT NULL,
            event_type TEXT NOT NULL CHECK(event_type IN ('IN', 'OUT')),
            badge_position_x INTEGER,
            badge_position_y INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (operator_id) REFERENCES operators(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_level TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    
    operators = [
        (101, 'John Smith', 'Assembly'),
        (102, 'Maria Garcia', 'Quality Control'),
        (103, 'Robert Johnson', 'Packaging'),
        (104, 'Emily Chen', 'Assembly'),
        (105, 'Michael Brown', 'Maintenance'),
        (106, 'Sarah Williams', 'Quality Control'),
        (107, 'David Lee', 'Warehouse'),
        (108, 'Jennifer Taylor', 'Assembly'),
        (109, 'James Wilson', 'Packaging'),
        (110, 'Lisa Anderson', 'Maintenance'),
    ]
    
    cursor.execute('SELECT COUNT(*) FROM operators')
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            'INSERT INTO operators (badge_id, full_name, department) VALUES (?, ?, ?)',
            operators
        )
        print(f"✓ Inserted {len(operators)} sample operators")
    
    
    today = datetime.now().date()
    
    cursor.execute('SELECT COUNT(*) FROM attendance_logs WHERE DATE(timestamp) = ?', 
                   (today.isoformat(),))
    
    if cursor.fetchone()[0] == 0:
        base_time = datetime.combine(today, datetime.min.time())
        
        logs = []
        
        for op_id in range(1, 6):
            in_hour = random.randint(6, 9)
            in_minute = random.randint(0, 59)
            in_time = base_time + timedelta(hours=in_hour, minutes=in_minute)
            
            out_hour = in_hour + random.randint(6, 10)
            out_minute = random.randint(0, 59)
            out_time = base_time + timedelta(hours=out_hour, minutes=out_minute)
            
            logs.append((op_id, 'IN', random.randint(100, 500), random.randint(100, 400), in_time))
            
            if out_time < datetime.now():
                logs.append((op_id, 'OUT', random.randint(100, 500), random.randint(100, 400), out_time))
        
        for op_id in range(6, 9):
            in_hour = random.randint(7, 10)
            in_minute = random.randint(0, 59)
            in_time = base_time + timedelta(hours=in_hour, minutes=in_minute)
            
            if in_time < datetime.now():
                logs.append((op_id, 'IN', random.randint(100, 500), random.randint(100, 400), in_time))
        
        cursor.executemany(
            '''INSERT INTO attendance_logs 
               (operator_id, event_type, badge_position_x, badge_position_y, timestamp) 
               VALUES (?, ?, ?, ?, ?)''',
            logs
        )
        print(f"✓ Inserted {len(logs)} sample attendance logs for today")
    
    
    cursor.execute('SELECT COUNT(*) FROM system_logs')
    if cursor.fetchone()[0] == 0:
        system_logs = [
            ('INFO', 'System started'),
            ('INFO', 'Camera initialized successfully'),
            ('INFO', 'ArUco detection module loaded'),
            ('INFO', 'Database connection established'),
        ]
        cursor.executemany(
            'INSERT INTO system_logs (log_level, message) VALUES (?, ?)',
            system_logs
        )
        print(f"✓ Inserted {len(system_logs)} sample system logs")
    
    conn.commit()
    conn.close()
    
    print()
    print("=" * 50)
    print("  DATABASE INITIALIZED SUCCESSFULLY")
    print("=" * 50)
    print(f"  File: {DATABASE_PATH}")
    print("=" * 50)


if __name__ == '__main__':
    init_database()
