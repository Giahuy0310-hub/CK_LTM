import json
from datetime import date, datetime, time

def send_json(conn, obj):
    """Send JSON data over socket with date/time handling"""
    def default_converter(o):
        if isinstance(o, (date, datetime)):
            return o.isoformat() 
        if isinstance(o, time):
            return o.strftime('%H:%M:%S') 
        raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")
    
    raw = json.dumps(obj, ensure_ascii=False, default=default_converter) + "\n"
    conn.sendall(raw.encode('utf-8'))