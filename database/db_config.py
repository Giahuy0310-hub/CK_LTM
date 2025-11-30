import os
import pyodbc
import hashlib
from dotenv import load_dotenv

load_dotenv()

DB_DRIVER = os.getenv("DB_DRIVER")
DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")

DB_USER = os.getenv("DB_USER", "sa") 
DB_PASSWORD = os.getenv("DB_PASSWORD", "your_password") 

CONN_STR = (
    f"DRIVER={{{DB_DRIVER}}};"
    f"SERVER={DB_SERVER};"
    f"DATABASE={DB_NAME};"
    "Trusted_Connection=yes;" 
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

def get_connection():
    """Tạo và trả về kết nối tới SQL Server."""
    return pyodbc.connect(CONN_STR)

def hash_password(password: str) -> str:
    """Hash mật khẩu bằng SHA256."""
    return hashlib.sha256(password.encode()).hexdigest()

__all__ = ['get_connection', 'hash_password']