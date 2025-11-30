from typing import Dict, List, Optional
from .db_config import get_connection

# ==========================================
# CINEMA TICKET FUNCTIONS
# ==========================================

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
        
        # ✅ 4. Tạo vé mới
        cursor.execute("""
            INSERT INTO tickets (
                showtime_id, 
                customer_id, 
                seat_number, 
                price, 
                status,
                payment_method
            )
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, 'pending', ?)
        """, (showtime_id, customer_id, seat_number, price, payment_method))
        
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

