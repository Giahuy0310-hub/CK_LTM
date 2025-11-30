from typing import List, Dict, Optional
from .db_config import get_connection
import hashlib
import re

# ===== VALIDATION HELPERS =====
def validate_phone(phone: str) -> bool:
    """Validate số điện thoại Việt Nam"""
    pattern = r'^(0[3|5|7|8|9])+([0-9]{8})$'
    return bool(re.match(pattern, phone))

def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_name(name: str) -> bool:
    """Validate tên không rỗng và hợp lệ"""
    return bool(name and len(name.strip()) >= 2)


# ===== CUSTOMER FUNCTIONS =====

def get_all_customers() -> List[Dict]:
    """Lấy danh sách TẤT CẢ khách hàng với thông tin vé xem phim"""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT c.id, c.name, c.phone, c.email, c.membership_level
            FROM customers c
            ORDER BY c.name
        """)
        
        customers = []
        customer_rows = cursor.fetchall()  # ✅ Fetch all trước
        
        for row in customer_rows:
            customer = {
                "id": row[0],
                "name": row[1],
                "phone": row[2],
                "email": row[3] if len(row) > 3 else None,
                "membership_level": row[4] if len(row) > 4 else "regular",
                "tickets": []
            }
            
            # ✅ Dùng cursor riêng cho tickets
            ticket_cursor = conn.cursor()
            try:
                ticket_cursor.execute("""
                    SELECT 
                        t.id AS ticket_id,
                        t.seat_number,
                        t.status,
                        t.price,
                        CONVERT(NVARCHAR(19), t.booking_time, 120) AS booking_time,
                        CONVERT(NVARCHAR(10), s.show_date, 120) AS show_date,
                        CONVERT(NVARCHAR(5), s.show_time, 120) AS show_time,
                        m.title AS movie_title,
                        m.duration AS movie_duration,
                        m.rating AS movie_rating,
                        c.name AS cinema_name,
                        c.city AS cinema_city,
                        sc.screen_name,
                        sc.screen_type
                    FROM tickets t
                    JOIN showtimes s ON t.showtime_id = s.id
                    JOIN movies m ON s.movie_id = m.id
                    JOIN screens sc ON s.screen_id = sc.id
                    JOIN cinemas c ON sc.cinema_id = c.id
                    WHERE t.customer_id = ?
                    ORDER BY s.show_date DESC, s.show_time DESC
                """, (customer["id"],))
                
                columns = [col[0] for col in ticket_cursor.description]
                for ticket_row in ticket_cursor.fetchall():
                    ticket_dict = dict(zip(columns, ticket_row))
                    customer["tickets"].append(ticket_dict)
            
            finally:
                ticket_cursor.close()  # ✅ Close ticket cursor
            
            customers.append(customer)
        
        return customers
    
    except Exception as e:
        print(f"[DB] ❌ Error get_all_customers: {e}")
        import traceback
        traceback.print_exc()
        return []
    
    finally:
        if conn:
            conn.close()


def get_all_customers_paginated(page: int = 1, page_size: int = 50) -> Dict:
    """Lấy danh sách khách hàng CÓ PAGINATION (dùng cho admin panel)"""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # ✅ COUNT TOTAL
        cursor.execute("SELECT COUNT(*) FROM customers")
        total = cursor.fetchone()[0]
        
        # ✅ CALCULATE OFFSET
        offset = (page - 1) * page_size
        
        cursor.execute("""
            SELECT c.id, c.name, c.phone, c.email, c.membership_level
            FROM customers c
            ORDER BY c.name
            OFFSET ? ROWS
            FETCH NEXT ? ROWS ONLY
        """, (offset, page_size))
        
        customers = []
        customer_rows = cursor.fetchall()
        
        for row in customer_rows:
            customer = {
                "id": row[0],
                "name": row[1],
                "phone": row[2],
                "email": row[3] if len(row) > 3 else None,
                "membership_level": row[4] if len(row) > 4 else "regular",
                "tickets": []
            }
            
            # ✅ Lấy tickets cho mỗi customer
            ticket_cursor = conn.cursor()
            try:
                ticket_cursor.execute("""
                    SELECT 
                        t.id AS ticket_id,
                        t.seat_number,
                        t.status,
                        t.price,
                        CONVERT(NVARCHAR(19), t.booking_time, 120) AS booking_time,
                        CONVERT(NVARCHAR(10), s.show_date, 120) AS show_date,
                        CONVERT(NVARCHAR(5), s.show_time, 120) AS show_time,
                        m.title AS movie_title,
                        c.name AS cinema_name,
                        sc.screen_name
                    FROM tickets t
                    JOIN showtimes s ON t.showtime_id = s.id
                    JOIN movies m ON s.movie_id = m.id
                    JOIN screens sc ON s.screen_id = sc.id
                    JOIN cinemas c ON sc.cinema_id = c.id
                    WHERE t.customer_id = ?
                    ORDER BY s.show_date DESC, s.show_time DESC
                """, (customer["id"],))
                
                columns = [col[0] for col in ticket_cursor.description]
                for ticket_row in ticket_cursor.fetchall():
                    ticket_dict = dict(zip(columns, ticket_row))
                    customer["tickets"].append(ticket_dict)
            
            finally:
                ticket_cursor.close()
            
            customers.append(customer)
        
        return {
            "customers": customers,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size
        }
    
    except Exception as e:
        print(f"[DB] ❌ Error get_all_customers_paginated: {e}")
        import traceback
        traceback.print_exc()
        return {
            "customers": [], 
            "total": 0, 
            "page": 1, 
            "page_size": page_size, 
            "total_pages": 0
        }
    
    finally:
        if conn:
            conn.close()


def get_customer_tickets(customer_id: int) -> List[Dict]:
    """Lấy danh sách vé của khách hàng (dùng cho màn hình 'Vé của tôi')"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                t.id AS ticket_id,
                t.seat_number,
                t.status,
                t.price,
                t.payment_method,
                CONVERT(NVARCHAR(19), t.booking_time, 120) AS created_at,
                CONVERT(NVARCHAR(10), s.show_date, 120) AS show_date,
                CONVERT(NVARCHAR(5), s.show_time, 120) AS show_time,
                m.id AS movie_id,
                m.title AS movie_title,
                m.duration AS movie_duration,
                m.rating AS movie_rating,
                m.poster_url,
                c.id AS cinema_id,
                c.name AS cinema_name,
                c.address AS cinema_address,
                c.city AS cinema_city,
                sc.id AS screen_id,
                sc.screen_name,
                sc.screen_type
            FROM tickets t
            JOIN showtimes s ON t.showtime_id = s.id
            JOIN movies m ON s.movie_id = m.id
            JOIN screens sc ON s.screen_id = sc.id
            JOIN cinemas c ON sc.cinema_id = c.id
            WHERE t.customer_id = ?
            ORDER BY s.show_date DESC, s.show_time DESC
        """, (customer_id,))
        
        columns = [col[0] for col in cursor.description]
        tickets = []
        
        for row in cursor.fetchall():
            ticket = dict(zip(columns, row))
            
            # Format hiển thị đẹp hơn
            if ticket.get('show_date') and ticket.get('show_time'):
                ticket['departure_time'] = f"{ticket['show_date']} {ticket['show_time']}"
            
            # Thêm thông tin tương thích với UI cũ
            ticket['departure'] = ticket.get('cinema_city', 'N/A')
            ticket['destination'] = ticket.get('cinema_name', 'N/A')
            
            tickets.append(ticket)
        
        return tickets
    
    except Exception as e:
        print(f"[DB] ❌ Error get_customer_tickets: {e}")
        import traceback
        traceback.print_exc()
        return []
    
    finally:
        cursor.close()
        conn.close()


def add_customer(name: str, phone: str, email: str = None, password_hash: str = None) -> Dict:
    """Thêm khách hàng mới"""
    
    # ✅ VALIDATE INPUT
    if not validate_name(name):
        return {"success": False, "error": "Tên không hợp lệ (tối thiểu 2 ký tự)"}
    
    if not validate_phone(phone):
        return {"success": False, "error": "Số điện thoại không hợp lệ"}
    
    if email and not validate_email(email):
        return {"success": False, "error": "Email không hợp lệ"}
    
    conn = get_connection()
    cur = conn.cursor()
    try:
        # Kiểm tra số điện thoại đã tồn tại chưa
        cur.execute("SELECT id FROM customers WHERE phone = ?", (phone,))
        row = cur.fetchone()
        if row:
            return {"success": True, "id": int(row[0]), "message": "Khách hàng đã tồn tại"}
        
        # Thêm mới khách hàng
        if email and password_hash:
            cur.execute("""
                INSERT INTO customers (name, phone, email, password_hash)
                OUTPUT INSERTED.id
                VALUES (?, ?, ?, ?)
            """, (name, phone, email, password_hash))
        elif email:
            cur.execute("""
                INSERT INTO customers (name, phone, email)
                OUTPUT INSERTED.id
                VALUES (?, ?, ?)
            """, (name, phone, email))
        else:
            cur.execute("""
                INSERT INTO customers (name, phone)
                OUTPUT INSERTED.id
                VALUES (?, ?)
            """, (name, phone))
        
        customer_id = cur.fetchone()[0]
        conn.commit()
        
        print(f"[DB] ✅ Added customer: {name} ({phone})")
        
        return {"success": True, "id": int(customer_id), "message": "Thêm khách hàng thành công"}
    
    except Exception as e:
        conn.rollback()
        print(f"[DB] ❌ Error add_customer: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}
    finally:
        conn.close()


def get_customer_by_phone(phone: str) -> Optional[Dict]:
    """Lấy thông tin khách hàng theo số điện thoại"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, name, phone, email, membership_level, date_of_birth
            FROM customers 
            WHERE phone = ?
        """, (phone,))
        row = cur.fetchone()
        
        if not row:
            return None
        
        return {
            'id': row[0],
            'name': row[1],
            'phone': row[2],
            'email': row[3] if len(row) > 3 else None,
            'membership_level': row[4] if len(row) > 4 else 'regular',
            'date_of_birth': row[5] if len(row) > 5 else None
        }
    
    except Exception as e:
        print(f"[DB] ❌ Error get_customer_by_phone: {e}")
        return None
    finally:
        conn.close()


def get_customer_by_email(email: str) -> Optional[Dict]:
    """Lấy thông tin khách hàng theo email"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, name, phone, email, membership_level, password_hash
            FROM customers 
            WHERE email = ?
        """, (email,))
        row = cur.fetchone()
        
        if not row:
            return None
        
        return {
            'id': row[0],
            'name': row[1],
            'phone': row[2],
            'email': row[3],
            'membership_level': row[4] if len(row) > 4 else 'regular',
            'password_hash': row[5] if len(row) > 5 else None  # ✅ THÊM
        }
    
    except Exception as e:
        print(f"[DB] ❌ Error get_customer_by_email: {e}")
        return None
    finally:
        conn.close()

def get_employee_by_username(username: str) -> Optional[Dict]:
    """Lấy thông tin employee theo username (bao gồm password_hash)"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                e.id, e.name, e.username, e.phone, e.password_hash,
                e.role_id, r.role_name, e.user_type
            FROM employees e
            LEFT JOIN roles r ON e.role_id = r.id
            WHERE e.username = ?
        """, (username,))
        
        row = cursor.fetchone()
        
        if not row:
            return None
        
        return {
            "id": row[0],
            "name": row[1],
            "username": row[2],
            "phone": row[3],
            "password_hash": row[4],
            "role_id": row[5],
            "role_name": row[6],
            "user_type": row[7] if row[7] else "employee"
        }
    
    except Exception as e:
        print(f"[DB] ❌ Error get_employee_by_username: {e}")
        return None
    finally:
        conn.close()


def get_customer_by_id(customer_id: int) -> Optional[Dict]:
    """Lấy thông tin khách hàng theo ID"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, name, phone, email, membership_level, date_of_birth, password_hash
            FROM customers 
            WHERE id = ?
        """, (customer_id,))
        
        row = cur.fetchone()
        if row:
            return {
                'id': row[0],
                'name': row[1],
                'phone': row[2],
                'email': row[3] if len(row) > 3 else None,
                'membership_level': row[4] if len(row) > 4 else 'regular',
                'date_of_birth': row[5] if len(row) > 5 else None,
                'password_hash': row[6] if len(row) > 6 else None  # ✅ THÊM
            }
        return None
    
    except Exception as e:
        print(f"[DB] ❌ Error get_customer_by_id: {e}")
        return None
    finally:
        conn.close()

def update_customer(customer_id: int, name: str, phone: str, email: str = None) -> Dict:
    """Cập nhật thông tin khách hàng"""
    
    # ✅ VALIDATE INPUT
    if not validate_name(name):
        return {"success": False, "error": "Tên không hợp lệ"}
    
    if not validate_phone(phone):
        return {"success": False, "error": "Số điện thoại không hợp lệ"}
    
    if email and not validate_email(email):
        return {"success": False, "error": "Email không hợp lệ"}
    
    conn = get_connection()
    cur = conn.cursor()
    try:
        if email:
            cur.execute("""
                UPDATE customers
                SET name = ?, phone = ?, email = ?
                WHERE id = ?
            """, (name, phone, email, customer_id))
        else:
            cur.execute("""
                UPDATE customers
                SET name = ?, phone = ?
                WHERE id = ?
            """, (name, phone, customer_id))
        
        if cur.rowcount == 0:
            return {"success": False, "error": "Không tìm thấy khách hàng để cập nhật"}
        
        conn.commit()
        print(f"[DB] ✅ Updated customer {customer_id}: {name}")
        return {"success": True, "message": "Cập nhật thành công"}
    
    except Exception as e:
        conn.rollback()
        print(f"[DB] ❌ Error update_customer: {e}")
        return {"success": False, "error": str(e)}
    finally:
        conn.close()


def update_customer_password(customer_id: int, new_password_hash: str) -> bool:
    """Cập nhật mật khẩu khách hàng"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE customers 
            SET password_hash = ?
            WHERE id = ?
        """, (new_password_hash, customer_id))
        conn.commit()
        print(f"[DB] ✅ Updated password for customer {customer_id}")
        return True
    
    except Exception as e:
        print(f"[DB] ❌ Error updating password: {e}")
        return False
    finally:
        conn.close()


def delete_customer(customer_id: int) -> Dict:
    """Xóa khách hàng (và vé liên quan)"""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT name, phone FROM customers WHERE id = ?", (customer_id,))
        customer_info = cur.fetchone()
        
        if not customer_info:
            return {"success": False, "error": "Không tìm thấy khách hàng để xóa"}
        
        customer_name = customer_info[0]
        customer_phone = customer_info[1]
        
        cur.execute("DELETE FROM tickets WHERE customer_id = ?", (customer_id,))
        deleted_tickets = cur.rowcount
        
        cur.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
        
        conn.commit()
        
        print(f"[DB] ✅ Deleted customer: {customer_name} ({customer_phone}), {deleted_tickets} tickets")
        
        return {
            "success": True, 
            "message": f"Đã xóa khách hàng '{customer_name}' và {deleted_tickets} vé liên quan"
        }
    
    except Exception as e:
        conn.rollback()
        print(f"[DB] ❌ Error delete_customer: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}
    finally:
        conn.close()


def check_email_exists(email: str) -> bool:
    """Kiểm tra email đã tồn tại chưa"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM customers WHERE email = ?", (email,))
        count = cur.fetchone()[0]
        return count > 0
    
    except Exception as e:
        print(f"[DB] ❌ Error check_email_exists: {e}")
        return False
    finally:
        conn.close()


def check_phone_exists(phone: str) -> bool:
    """Kiểm tra số điện thoại đã tồn tại chưa"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM customers WHERE phone = ?", (phone,))
        count = cur.fetchone()[0]
        return count > 0
    
    except Exception as e:
        print(f"[DB] ❌ Error check_phone_exists: {e}")
        return False
    finally:
        conn.close()


def search_customer_by_phone(phone: str) -> List[Dict]:
    """Tìm kiếm khách hàng theo số điện thoại (dùng cho search)"""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                c.id, c.name, c.phone, c.email, c.membership_level
            FROM customers c
            WHERE c.phone LIKE ?
            ORDER BY c.name
        """, (f"%{phone}%",))
        
        customers = []
        customer_rows = cursor.fetchall()
        
        for row in customer_rows:
            customer = {
                "id": row[0],
                "name": row[1],
                "phone": row[2],
                "email": row[3] if len(row) > 3 else None,
                "membership_level": row[4] if len(row) > 4 else "regular",
                "tickets": []
            }
            
            # Lấy vé của khách hàng
            ticket_cursor = conn.cursor()
            try:
                ticket_cursor.execute("""
                    SELECT 
                        t.id AS ticket_id,
                        t.seat_number,
                        t.status,
                        t.price,
                        CONVERT(NVARCHAR(19), t.booking_time, 120) AS booking_time,
                        CONVERT(NVARCHAR(10), s.show_date, 120) AS show_date,
                        CONVERT(NVARCHAR(5), s.show_time, 120) AS show_time,
                        m.title AS movie_title,
                        c.name AS cinema_name,
                        sc.screen_name
                    FROM tickets t
                    JOIN showtimes s ON t.showtime_id = s.id
                    JOIN movies m ON s.movie_id = m.id
                    JOIN screens sc ON s.screen_id = sc.id
                    JOIN cinemas c ON sc.cinema_id = c.id
                    WHERE t.customer_id = ?
                    ORDER BY s.show_date DESC, s.show_time DESC
                """, (customer["id"],))
                
                columns = [col[0] for col in ticket_cursor.description]
                for ticket_row in ticket_cursor.fetchall():
                    ticket_dict = dict(zip(columns, ticket_row))
                    customer["tickets"].append(ticket_dict)
            
            finally:
                ticket_cursor.close()
            
            customers.append(customer)
        
        return customers
    
    except Exception as e:
        print(f"[DB] ❌ Error search_customer_by_phone: {e}")
        import traceback
        traceback.print_exc()
        return []
    
    finally:
        if conn:
            conn.close()


# =====================================================
# EMPLOYEE FUNCTIONS
# =====================================================

def login_employee(db, data: dict) -> dict:
    """Đăng nhập nhân viên"""
    import bcrypt
    
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return {"status": "error", "message": "Thiếu thông tin đăng nhập"}

    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                e.id, e.name, e.username, e.phone, e.role_id, 
                r.role_name, e.password_hash
            FROM employees e
            LEFT JOIN roles r ON e.role_id = r.id
            WHERE e.username = ?
        """, (username,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return {"status": "error", "message": "Username hoặc mật khẩu không đúng"}

        stored_hash = row[6]
        
        try:
            if not bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                return {"status": "error", "message": "Username hoặc mật khẩu không đúng"}
        except Exception as e:
            print(f"[ERROR] Password verification failed: {e}")
            return {"status": "error", "message": "Lỗi xác thực"}

        return {
            "status": "success",
            "message": "Đăng nhập thành công",
            "data": {
                "id": row[0],
                "name": row[1],
                "username": row[2],
                "phone": row[3],
                "role_id": row[4],
                "role_name": row[5],
                "user_type": "employee"
            }
        }

    except Exception as e:
        print(f"[ERROR] login_employee: {e}")
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": f"Lỗi server: {str(e)}"}


def get_roles() -> List[str]:
    """Lấy danh sách chức vụ từ bảng roles"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT role_name FROM roles ORDER BY id")
        roles = [row[0] for row in cursor.fetchall()]
        return roles if roles else ["Quản lý", "Nhân viên bán vé", "Kỹ thuật viên"]
    
    except Exception as e:
        print(f"[DB] ❌ Error get_roles: {e}")
        return ["Quản lý", "Nhân viên bán vé", "Kỹ thuật viên"]
    finally:
        conn.close()


def get_all_employees() -> List[Dict]:
    """Lấy danh sách tất cả nhân viên"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                e.id, 
                e.name, 
                e.phone, 
                r.role_name AS role,
                e.username,
                c.name AS cinema_name
            FROM employees e
            LEFT JOIN roles r ON e.role_id = r.id
            LEFT JOIN cinemas c ON e.cinema_id = c.id
            ORDER BY e.id DESC
        """)
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    except Exception as e:
        print(f"[DB] ❌ Error get_all_employees: {e}")
        return []
    finally:
        conn.close()


def add_employee(name: str, phone: str, role_name: str, username: str, password: str) -> Dict:
    """Thêm nhân viên mới"""
    import bcrypt  # ✅ Import bcrypt
    
    conn = get_connection()
    cur = conn.cursor()
    try:
        # Tìm role_id
        cur.execute("SELECT id FROM roles WHERE role_name = ?", (role_name,))
        role_row = cur.fetchone()
        
        if not role_row:
            return {"success": False, "error": f"Không tìm thấy vai trò '{role_name}'"}
        
        role_id = role_row[0]

        # Kiểm tra username trùng
        cur.execute("SELECT id FROM employees WHERE username = ?", (username,))
        if cur.fetchone():
            return {"success": False, "error": "Tên đăng nhập đã tồn tại"}

        # ✅ HASH PASSWORD TRƯỚC KHI LƯU
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

        # Thêm nhân viên mới
        cur.execute("""
            INSERT INTO employees (name, phone, role_id, username, password_hash)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?)
        """, (name, phone, role_id, username, password_hash))  # ✅ LƯU HASH

        emp_id = cur.fetchone()[0]
        conn.commit()
        
        return {"success": True, "employee_id": emp_id, "message": "Thêm nhân viên thành công"}
        
    except Exception as e:
        conn.rollback()
        print(f"[DB] ❌ Error add_employee: {e}")
        return {"success": False, "error": str(e)}
    finally:
        conn.close()


def update_employee(emp_id: int, name: str, phone: str, role_name: str, username: str) -> Dict:
    """Cập nhật thông tin nhân viên"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Lấy role_id
        cursor.execute("SELECT id FROM roles WHERE role_name = ?", (role_name,))
        role_row = cursor.fetchone()
        if not role_row:
            return {"success": False, "error": f"Không tìm thấy vai trò '{role_name}'"}
        
        role_id = role_row[0]
        
        # Update employee
        cursor.execute("""
            UPDATE employees 
            SET name=?, phone=?, role_id=?, username=?
            WHERE id=?
        """, (name, phone, role_id, username, emp_id))
        
        if cursor.rowcount == 0:
            return {"success": False, "error": "Không tìm thấy nhân viên"}
        
        conn.commit()
        return {"success": True, "message": "Cập nhật thành công"}
    
    except Exception as e:
        conn.rollback()
        print(f"[DB] ❌ Error update_employee: {e}")
        return {"success": False, "error": str(e)}
    finally:
        conn.close()


def delete_employee(emp_id: int) -> Dict:
    """Xóa nhân viên"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM employees WHERE id=?", (emp_id,))
        if not cursor.fetchone():
            return {"success": False, "error": "Không tìm thấy nhân viên"}
        
        cursor.execute("DELETE FROM employees WHERE id=?", (emp_id,))
        conn.commit()
        return {"success": True, "message": "Xóa nhân viên thành công"}
    
    except Exception as e:
        conn.rollback()
        print(f"[DB] ❌ Error delete_employee: {e}")
        return {"success": False, "error": str(e)}
    finally:
        conn.close()