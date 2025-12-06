from typing import Dict, List, Optional
from .db_config import get_connection



def book_cinema_ticket(showtime_id: int, customer_id: int, seat_number: str, 
                      payment_method: str = "cash") -> Dict:
    """Đặt vé xem phim"""
    print(f"\n{'='*60}")
    print(f"[DB] 🎬 book_cinema_ticket")
    print(f"[DB] showtime_id={showtime_id}, customer_id={customer_id}, seat={seat_number}")
    print(f"{'='*60}")
    
    conn = None
    cursor = None
    
    try:
        conn = get_connection()
        conn.autocommit = False
        cursor = conn.cursor()
        
        # ✅ 1. Kiểm tra suất chiếu tồn tại và lấy thông tin
        cursor.execute("""
            SELECT 
                s.price, 
                s.available_seats,
                sc.seat_capacity,
                m.title AS movie_title
            FROM showtimes s
            JOIN screens sc ON s.screen_id = sc.id
            JOIN movies m ON s.movie_id = m.id
            WHERE s.id = ?
        """, (showtime_id,))
        
        showtime = cursor.fetchone()
        
        if not showtime:
            print(f"[DB] ✗ Showtime {showtime_id} NOT FOUND")
            conn.rollback()
            return {"success": False, "error": "Suất chiếu không tồn tại"}
        
        price, available, capacity, movie_title = showtime
        print(f"[DB] ✓ Showtime: {movie_title}, available={available}/{capacity}")
        
        # ✅ 2. Kiểm tra còn chỗ không
        if available <= 0:
            print(f"[DB] ✗ NO SEATS AVAILABLE")
            conn.rollback()
            return {"success": False, "error": "Suất chiếu đã hết chỗ"}
        
        # ✅ 3. Kiểm tra ghế đã được đặt chưa
        cursor.execute("""
            SELECT id, status 
            FROM tickets 
            WHERE showtime_id = ? 
              AND seat_number = ? 
              AND status != 'cancelled'
        """, (showtime_id, seat_number))
        
        existing = cursor.fetchone()
        
        if existing:
            print(f"[DB] ✗ Seat {seat_number} ALREADY BOOKED (ticket_id={existing[0]})")
            conn.rollback()
            return {"success": False, "error": f"Ghế {seat_number} đã có người đặt"}
        
        # ✅ 4. Tạo vé mới (THÊM discount, final_price, payment_status)
        discount = 0  # Mặc định không giảm giá
        final_price = price * (1 - discount / 100)  # Tính giá cuối cùng
        
        cursor.execute("""
            INSERT INTO tickets (
                showtime_id, 
                customer_id, 
                seat_number, 
                price,
                discount,
                final_price,
                status,
                payment_method,
                payment_status
            )
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, ?, 'booked', ?, 'paid')
        """, (showtime_id, customer_id, seat_number, price, discount, final_price, payment_method))
        
        result = cursor.fetchone()
        
        if not result:
            print("[DB] ✗ INSERT FAILED")
            conn.rollback()
            return {"success": False, "error": "Không thể tạo vé"}
        
        ticket_id = int(result[0])
        
        # ✅ 5. Giảm số ghế còn trống
        cursor.execute("""
            UPDATE showtimes 
            SET available_seats = available_seats - 1
            WHERE id = ?
        """, (showtime_id,))
        
        conn.commit()
        
        print(f"[DB] ✅ SUCCESS: Ticket #{ticket_id} created for seat {seat_number}")
        print(f"{'='*60}\n")
        
        return {"success": True, "ticket_id": ticket_id}
    
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[DB] ❌ EXCEPTION: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_booked_seats_for_showtime(showtime_id: int) -> List[str]:
    """Lấy danh sách ghế đã đặt cho một suất chiếu"""
    print(f"[DB] get_booked_seats_for_showtime: showtime_id={showtime_id}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT seat_number 
            FROM tickets 
            WHERE showtime_id = ? 
              AND status != 'cancelled'
            ORDER BY seat_number
        """, (showtime_id,))
        
        seats = [row[0] for row in cursor.fetchall()]
        
        print(f"[DB] Found {len(seats)} booked seats: {seats}")
        return seats
    
    except Exception as e:
        print(f"[DB] ❌ Error get_booked_seats_for_showtime: {e}")
        import traceback
        traceback.print_exc()
        return []
    
    finally:
        cursor.close()
        conn.close()


def cancel_cinema_ticket(ticket_id: int) -> Dict:
    """Hủy vé xem phim"""
    print(f"[DB] cancel_cinema_ticket: ticket_id={ticket_id}")
    
    conn = None
    cursor = None
    
    try:
        conn = get_connection()
        conn.autocommit = False
        cursor = conn.cursor()
        
        # ✅ 1. Kiểm tra vé tồn tại
        cursor.execute("""
            SELECT showtime_id, status 
            FROM tickets 
            WHERE id = ?
        """, (ticket_id,))
        
        ticket = cursor.fetchone()
        
        if not ticket:
            print(f"[DB] ✗ Ticket {ticket_id} NOT FOUND")
            conn.rollback()
            return {"success": False, "error": "Không tìm thấy vé"}
        
        showtime_id, status = ticket
        
        if status == 'cancelled':
            print(f"[DB] ⚠️ Ticket already cancelled")
            return {"success": False, "error": "Vé đã bị hủy trước đó"}
        
        # ✅ 2. Cập nhật trạng thái vé
        cursor.execute("""
            UPDATE tickets 
            SET status = 'cancelled'
            WHERE id = ?
        """, (ticket_id,))
        
        # ✅ 3. Tăng số ghế còn trống
        cursor.execute("""
            UPDATE showtimes 
            SET available_seats = available_seats + 1
            WHERE id = ?
        """, (showtime_id,))
        
        conn.commit()
        
        print(f"[DB] ✅ Cancelled ticket #{ticket_id}")
        return {"success": True, "message": "Đã hủy vé thành công"}
    
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[DB] ❌ Error cancel_cinema_ticket: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def confirm_ticket_payment(ticket_id: int, payment_method: str = "cash") -> Dict:
    """✅ Xác nhận thanh toán và chuyển trạng thái từ pending → booked"""
    print(f"[DB] confirm_ticket_payment: ticket_id={ticket_id}, method={payment_method}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE tickets 
            SET status = 'booked', payment_method = ?
            WHERE id = ? AND status = 'pending'
        """, (payment_method, ticket_id))
        
        if cursor.rowcount == 0:
            return {"success": False, "error": "Không thể xác nhận thanh toán"}
        
        conn.commit()
        
        print(f"[DB] ✅ Payment confirmed for ticket #{ticket_id}")
        return {"success": True, "message": "Đã xác nhận thanh toán"}
    
    except Exception as e:
        print(f"[DB] ❌ Error confirm_ticket_payment: {e}")
        return {"success": False, "error": str(e)}
    
    finally:
        cursor.close()
        conn.close()


def get_ticket_detail(ticket_id: int) -> Optional[Dict]:
    """Lấy thông tin chi tiết vé xem phim"""
    print(f"[DB] get_ticket_detail: ticket_id={ticket_id}")
    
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
                CONVERT(NVARCHAR(19), t.booking_time, 120) AS booking_time,
                c.id AS customer_id,
                c.name AS customer_name,
                c.phone AS customer_phone,
                c.email AS customer_email,
                s.id AS showtime_id,
                CONVERT(NVARCHAR(10), s.show_date, 120) AS show_date,
                CONVERT(NVARCHAR(5), s.show_time, 120) AS show_time,
                m.id AS movie_id,
                m.title AS movie_title,
                m.duration AS movie_duration,
                m.rating AS movie_rating,
                m.poster_url,
                cn.id AS cinema_id,
                cn.name AS cinema_name,
                cn.address AS cinema_address,
                cn.city AS cinema_city,
                sc.id AS screen_id,
                sc.screen_name,
                sc.screen_type
            FROM tickets t
            JOIN customers c ON t.customer_id = c.id
            JOIN showtimes s ON t.showtime_id = s.id
            JOIN movies m ON s.movie_id = m.id
            JOIN screens sc ON s.screen_id = sc.id
            JOIN cinemas cn ON sc.cinema_id = cn.id
            WHERE t.id = ?
        """, (ticket_id,))
        
        row = cursor.fetchone()
        
        if not row:
            print(f"[DB] ✗ Ticket {ticket_id} NOT FOUND")
            return None
        
        columns = [col[0] for col in cursor.description]
        ticket = dict(zip(columns, row))
        
        print(f"[DB] ✓ Found ticket: {ticket['movie_title']} @ {ticket['cinema_name']}")
        return ticket
    
    except Exception as e:
        print(f"[DB] ❌ Error get_ticket_detail: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    finally:
        cursor.close()
        conn.close()


def get_available_seats_for_showtime(showtime_id: int) -> List[str]:
    """Lấy danh sách ghế còn trống cho suất chiếu"""
    print(f"[DB] get_available_seats_for_showtime: showtime_id={showtime_id}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # ✅ Lấy thông tin phòng chiếu
        cursor.execute("""
            SELECT sc.seat_capacity, sc.screen_type
            FROM showtimes s
            JOIN screens sc ON s.screen_id = sc.id
            WHERE s.id = ?
        """, (showtime_id,))
        
        result = cursor.fetchone()
        
        if not result:
            print(f"[DB] ✗ Showtime {showtime_id} NOT FOUND")
            return []
        
        capacity, screen_type = result
        
        # ✅ Lấy ghế đã đặt
        booked_seats = get_booked_seats_for_showtime(showtime_id)
        
        # ✅ Tạo danh sách ghế theo loại phòng
        if screen_type == "Standard":
            # Standard: A1-A10, B1-B10, C1-C10... (10 ghế/hàng)
            rows = capacity // 10
            all_seats = [f"{chr(65+r)}{c+1}" for r in range(rows) for c in range(10)]
        elif screen_type == "VIP":
            # VIP: A1-A8, B1-B8... (8 ghế/hàng, rộng hơn)
            rows = capacity // 8
            all_seats = [f"{chr(65+r)}{c+1}" for r in range(rows) for c in range(8)]
        elif screen_type == "IMAX":
            # IMAX: A1-A12, B1-B12... (12 ghế/hàng)
            rows = capacity // 12
            all_seats = [f"{chr(65+r)}{c+1}" for r in range(rows) for c in range(12)]
        else:
            # Default: Đánh số 1, 2, 3...
            all_seats = [str(i+1) for i in range(capacity)]
        
        # ✅ Lọc ghế còn trống
        available_seats = [s for s in all_seats if s not in booked_seats]
        
        print(f"[DB] Capacity: {capacity}, Booked: {len(booked_seats)}, Available: {len(available_seats)}")
        return available_seats
    
    except Exception as e:
        print(f"[DB] ❌ Error get_available_seats_for_showtime: {e}")
        import traceback
        traceback.print_exc()
        return []
    
    finally:
        cursor.close()
        conn.close()


def update_ticket_seat(ticket_id: int, new_seat: str) -> Dict:
    """✅ Đổi ghế cho vé (nếu ghế mới còn trống)"""
    print(f"[DB] update_ticket_seat: ticket_id={ticket_id}, new_seat={new_seat}")
    
    conn = None
    cursor = None
    
    try:
        conn = get_connection()
        conn.autocommit = False
        cursor = conn.cursor()
        
        # ✅ Lấy thông tin vé hiện tại
        cursor.execute("""
            SELECT showtime_id, seat_number, status
            FROM tickets
            WHERE id = ?
        """, (ticket_id,))
        
        ticket = cursor.fetchone()
        
        if not ticket:
            return {"success": False, "error": "Không tìm thấy vé"}
        
        showtime_id, current_seat, status = ticket
        
        if status == 'cancelled':
            return {"success": False, "error": "Không thể đổi ghế cho vé đã hủy"}
        
        # ✅ Kiểm tra ghế mới có trống không
        cursor.execute("""
            SELECT id FROM tickets
            WHERE showtime_id = ? 
              AND seat_number = ? 
              AND id != ?
              AND status != 'cancelled'
        """, (showtime_id, new_seat, ticket_id))
        
        if cursor.fetchone():
            return {"success": False, "error": f"Ghế {new_seat} đã có người đặt"}
        
        # ✅ Cập nhật ghế mới
        cursor.execute("""
            UPDATE tickets
            SET seat_number = ?
            WHERE id = ?
        """, (new_seat, ticket_id))
        
        conn.commit()
        
        print(f"[DB] ✅ Updated seat: {current_seat} → {new_seat}")
        return {"success": True, "message": f"Đã đổi ghế từ {current_seat} sang {new_seat}"}
    
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[DB] ❌ Error update_ticket_seat: {e}")
        return {"success": False, "error": str(e)}
    
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# ============================================
# THÊM NHỮNG HÀM NÀY VÀO CUỐI FILE db_tickets.py
# ============================================

def get_all_concessions() -> list:
    """Lấy danh sách tất cả concessions"""
    print(f"[DB] get_all_concessions")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                id,
                name,
                description,
                price,
                category,
                stock_quantity,
                status
            FROM concessions
            WHERE status = 'available'
            ORDER BY category, name
        """)
        
        columns = [col[0] for col in cursor.description]
        concessions = []
        
        for row in cursor.fetchall():
            concession = dict(zip(columns, row))
            concessions.append(concession)
        
        print(f"[DB] ✅ Found {len(concessions)} concessions")
        return concessions
    
    except Exception as e:
        print(f"[DB] ❌ Error get_all_concessions: {e}")
        import traceback
        traceback.print_exc()
        return []
    
    finally:
        cursor.close()
        conn.close()


def get_concession_by_id(concession_id: int) -> dict:
    """Lấy thông tin chi tiết một concession"""
    print(f"[DB] get_concession_by_id: {concession_id}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                id,
                name,
                description,
                price,
                cost,
                category,
                image_url,
                stock_quantity,
                status
            FROM concessions
            WHERE id = ?
        """, (concession_id,))
        
        row = cursor.fetchone()
        
        if not row:
            print(f"[DB] ✗ Concession {concession_id} NOT FOUND")
            return None
        
        columns = [col[0] for col in cursor.description]
        concession = dict(zip(columns, row))
        
        print(f"[DB] ✅ Found concession: {concession['name']}")
        return concession
    
    except Exception as e:
        print(f"[DB] ❌ Error get_concession_by_id: {e}")
        return None
    
    finally:
        cursor.close()
        conn.close()


def add_concession(name: str, description: str, price: float, category: str, 
                   stock_quantity: int = 0) -> dict:
    """Thêm concession mới"""
    print(f"[DB] add_concession: {name}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO concessions (name, description, price, category, stock_quantity, status)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, 'available')
        """, (name, description, price, category, stock_quantity))
        
        result = cursor.fetchone()
        
        if result:
            concession_id = int(result[0])
            conn.commit()
            print(f"[DB] ✅ Created concession #{concession_id}")
            return {"success": True, "concession_id": concession_id}
        
        conn.rollback()
        return {"success": False, "error": "Không thể tạo concession"}
    
    except Exception as e:
        print(f"[DB] ❌ Error add_concession: {e}")
        return {"success": False, "error": str(e)}
    
    finally:
        cursor.close()
        conn.close()


def update_concession(concession_id: int, name: str = None, description: str = None, 
                     price: float = None, category: str = None, 
                     stock_quantity: int = None, status: str = None) -> dict:
    """Cập nhật concession"""
    print(f"[DB] update_concession: {concession_id}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Kiểm tra concession tồn tại
        cursor.execute("SELECT id FROM concessions WHERE id = ?", (concession_id,))
        if not cursor.fetchone():
            return {"success": False, "error": "Concession không tồn tại"}
        
        # Build query động
        updates = []
        params = []
        
        if name is not None:
            updates.append("name = ?")
            params.append(name)
        if description is not None:
            updates.append("description = ?")
            params.append(description)
        if price is not None:
            updates.append("price = ?")
            params.append(price)
        if category is not None:
            updates.append("category = ?")
            params.append(category)
        if stock_quantity is not None:
            updates.append("stock_quantity = ?")
            params.append(stock_quantity)
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        
        if not updates:
            return {"success": False, "error": "Không có dữ liệu để cập nhật"}
        
        params.append(concession_id)
        
        query = f"UPDATE concessions SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)
        
        conn.commit()
        print(f"[DB] ✅ Updated concession #{concession_id}")
        return {"success": True}
    
    except Exception as e:
        print(f"[DB] ❌ Error update_concession: {e}")
        return {"success": False, "error": str(e)}
    
    finally:
        cursor.close()
        conn.close()


def delete_concession(concession_id: int) -> dict:
    """Xóa concession"""
    print(f"[DB] delete_concession: {concession_id}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Kiểm tra concession tồn tại
        cursor.execute("SELECT id FROM concessions WHERE id = ?", (concession_id,))
        if not cursor.fetchone():
            return {"success": False, "error": "Concession không tồn tại"}
        
        # Xóa concession
        cursor.execute("DELETE FROM concessions WHERE id = ?", (concession_id,))
        
        conn.commit()
        print(f"[DB] ✅ Deleted concession #{concession_id}")
        return {"success": True}
    
    except Exception as e:
        print(f"[DB] ❌ Error delete_concession: {e}")
        return {"success": False, "error": str(e)}
    
    finally:
        cursor.close()
        conn.close()


def add_concession_order(ticket_id: int, concession_id: int, quantity: int) -> dict:
    """Thêm order concession (bắp nước, đồ ăn)"""
    print(f"[DB] add_concession_order: ticket_id={ticket_id}, concession_id={concession_id}, qty={quantity}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # ✅ 1. Kiểm tra vé tồn tại
        cursor.execute("SELECT id FROM tickets WHERE id = ?", (ticket_id,))
        if not cursor.fetchone():
            return {"success": False, "error": "Vé không tồn tại"}
        
        # ✅ 2. Lấy thông tin concession
        cursor.execute("""
            SELECT price, stock_quantity 
            FROM concessions 
            WHERE id = ?
        """, (concession_id,))
        
        concession = cursor.fetchone()
        
        if not concession:
            return {"success": False, "error": "Đồ ăn không tồn tại"}
        
        unit_price, stock = concession
        
        # ✅ 3. Kiểm tra stock
        if stock < quantity:
            return {"success": False, "error": f"Chỉ còn {stock} cái"}
        
        total_price = unit_price * quantity
        
        # ✅ 4. Tạo order
        cursor.execute("""
            INSERT INTO concession_orders (ticket_id, concession_id, quantity, unit_price, total_price)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?)
        """, (ticket_id, concession_id, quantity, unit_price, total_price))
        
        result = cursor.fetchone()
        
        if result:
            order_id = int(result[0])
            
            # ✅ 5. Giảm stock
            cursor.execute("""
                UPDATE concessions 
                SET stock_quantity = stock_quantity - ?
                WHERE id = ?
            """, (quantity, concession_id))
            
            conn.commit()
            print(f"[DB] ✅ Created concession order #{order_id}")
            return {"success": True, "order_id": order_id}
        
        conn.rollback()
        return {"success": False, "error": "Không thể tạo order"}
    
    except Exception as e:
        print(f"[DB] ❌ Error add_concession_order: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}
    
    finally:
        cursor.close()
        conn.close()


def get_concession_orders_by_ticket(ticket_id: int) -> list:
    """Lấy danh sách đồ ăn của một vé"""
    print(f"[DB] get_concession_orders_by_ticket: {ticket_id}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                co.id AS order_id,
                co.concession_id,
                co.quantity,
                co.unit_price,
                co.total_price,
                c.name AS concession_name,
                c.category
            FROM concession_orders co
            JOIN concessions c ON co.concession_id = c.id
            WHERE co.ticket_id = ?
            ORDER BY co.id
        """, (ticket_id,))
        
        columns = [col[0] for col in cursor.description]
        orders = []
        
        for row in cursor.fetchall():
            order = dict(zip(columns, row))
            orders.append(order)
        
        print(f"[DB] ✅ Found {len(orders)} orders")
        return orders
    
    except Exception as e:
        print(f"[DB] ❌ Error get_concession_orders_by_ticket: {e}")
        return []
    
    finally:
        cursor.close()
        conn.close()


def update_concession_stock(concession_id: int, new_quantity: int) -> dict:
    """Cập nhật stock concession"""
    print(f"[DB] update_concession_stock: {concession_id}, qty={new_quantity}")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Kiểm tra concession tồn tại
        cursor.execute("SELECT id FROM concessions WHERE id = ?", (concession_id,))
        if not cursor.fetchone():
            return {"success": False, "error": "Concession không tồn tại"}
        
        # Cập nhật stock
        cursor.execute("""
            UPDATE concessions 
            SET stock_quantity = ?
            WHERE id = ?
        """, (new_quantity, concession_id))
        
        conn.commit()
        print(f"[DB] ✅ Updated stock for concession #{concession_id}")
        return {"success": True}
    
    except Exception as e:
        print(f"[DB] ❌ Error update_concession_stock: {e}")
        return {"success": False, "error": str(e)}
    
    finally:
        cursor.close()
        conn.close()