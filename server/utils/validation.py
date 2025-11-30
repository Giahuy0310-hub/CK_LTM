import re
import hashlib
from typing import Tuple, Optional


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def validate_phone(phone: str) -> bool:
    pattern = r'^(0[3|5|7|8|9])+([0-9]{8})$'
    return re.match(pattern, phone) is not None


def validate_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_required_fields(data: dict, required_fields: list) -> Tuple[bool, str]:
    missing = []
    for field in required_fields:
        if not data.get(field):
            missing.append(field)
    
    if missing:
        return False, f"Thiếu dữ liệu: {', '.join(missing)}"
    
    return True, ""


def validate_integer(value, field_name: str) -> Tuple[bool, Optional[int], str]:
    try:
        return True, int(value), ""
    except (ValueError, TypeError):
        return False, None, f"{field_name} phải là số nguyên"