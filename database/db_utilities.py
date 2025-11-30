from typing import List, Dict
from .db_config import get_connection


def get_system_statistics() -> Dict:
    """Lấy toàn bộ thống kê hệ thống rạp chiếu phim"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # ===== THỐNG KÊ TỔNG QUAN =====
        
        # Tổng số khách hàng
        cursor.execute("SELECT COUNT(*) FROM customers")
        stats["total_customers"] = cursor.fetchone()[0]
        
        # Tổng số vé đã đặt
        cursor.execute("SELECT COUNT(*) FROM tickets WHERE status IN ('booked', 'confirmed')")
        stats["total_tickets"] = cursor.fetchone()[0]
        
        # Tổng số phim đang chiếu
        cursor.execute("SELECT COUNT(*) FROM movies WHERE status = 'showing'")
        stats["total_movies"] = cursor.fetchone()[0]
        
        # Tổng số rạp
        cursor.execute("SELECT COUNT(*) FROM cinemas")
        stats["total_cinemas"] = cursor.fetchone()[0]
        
        # Tổng số phòng chiếu
        cursor.execute("SELECT COUNT(*) FROM screens WHERE status = 'active'")
        stats["total_screens"] = cursor.fetchone()[0]
        
        # Tổng số suất chiếu hôm nay
        cursor.execute("""
            SELECT COUNT(*) 
            FROM showtimes 
            WHERE show_date = CAST(GETDATE() AS DATE)
        """)
        stats["today_showtimes"] = cursor.fetchone()[0]
        
        # ===== THỐNG KÊ DOANH THU =====
        
        # Doanh thu hôm nay
        cursor.execute("""
            SELECT ISNULL(SUM(t.price), 0)
            FROM tickets t
            JOIN showtimes s ON t.showtime_id = s.id
            WHERE CAST(t.booking_time AS DATE) = CAST(GETDATE() AS DATE)
              AND t.status IN ('booked', 'confirmed')
        """)
        stats["today_revenue"] = cursor.fetchone()[0] or 0
        
        # Doanh thu tuần này
        cursor.execute("""
            SELECT ISNULL(SUM(t.price), 0)
            FROM tickets t
            WHERE DATEPART(WEEK, t.booking_time) = DATEPART(WEEK, GETDATE())
              AND DATEPART(YEAR, t.booking_time) = DATEPART(YEAR, GETDATE())
              AND t.status IN ('booked', 'confirmed')
        """)
        stats["week_revenue"] = cursor.fetchone()[0] or 0
        
        # Doanh thu tháng này
        cursor.execute("""
            SELECT ISNULL(SUM(t.price), 0)
            FROM tickets t
            WHERE MONTH(t.booking_time) = MONTH(GETDATE())
              AND YEAR(t.booking_time) = YEAR(GETDATE())
              AND t.status IN ('booked', 'confirmed')
        """)
        stats["month_revenue"] = cursor.fetchone()[0] or 0
        
        # ===== TOP 5 PHIM BÁN CHẠY NHẤT =====
        cursor.execute("""
            SELECT TOP 5
                m.title,
                m.rating,
                COUNT(t.id) AS ticket_count,
                SUM(t.price) AS revenue
            FROM tickets t
            JOIN showtimes s ON t.showtime_id = s.id
            JOIN movies m ON s.movie_id = m.id
            WHERE t.status IN ('booked', 'confirmed')
            GROUP BY m.id, m.title, m.rating
            ORDER BY ticket_count DESC
        """)
        
        top_movies = []
        for row in cursor.fetchall():
            top_movies.append({
                "title": row[0],
                "rating": row[1],
                "ticket_count": row[2],
                "revenue": row[3] or 0
            })
        stats["top_movies"] = top_movies
        
        # ===== THỐNG KÊ NHÂN VIÊN THEO VAI TRÒ =====
        cursor.execute("""
            SELECT r.role_name, COUNT(e.id)
            FROM employees e
            JOIN roles r ON e.role_id = r.id
            GROUP BY r.role_name
        """)
        
        for row in cursor.fetchall():
            role_name = row[0]
            count = row[1]
            if role_name == "Quản lý":
                stats["total_managers"] = count
            elif role_name == "Nhân viên bán vé":
                stats["total_staff"] = count
            elif role_name == "Kỹ thuật viên":
                stats["total_technicians"] = count
        
        # Set default nếu không có data
        stats.setdefault("total_managers", 0)
        stats.setdefault("total_staff", 0)
        stats.setdefault("total_technicians", 0)
        
        # ===== THỐNG KÊ RẠP CHIẾU =====
        cursor.execute("""
            SELECT TOP 5
                c.name,
                c.city,
                COUNT(t.id) AS ticket_count,
                SUM(t.price) AS revenue
            FROM tickets t
            JOIN showtimes s ON t.showtime_id = s.id
            JOIN screens sc ON s.screen_id = sc.id
            JOIN cinemas c ON sc.cinema_id = c.id
            WHERE t.status IN ('booked', 'confirmed')
            GROUP BY c.id, c.name, c.city
            ORDER BY revenue DESC
        """)
        
        top_cinemas = []
        for row in cursor.fetchall():
            top_cinemas.append({
                "name": row[0],
                "city": row[1],
                "ticket_count": row[2],
                "revenue": row[3] or 0
            })
        stats["top_cinemas"] = top_cinemas
        
        # ===== THỐNG KÊ THEO LOẠI VÉ =====
        cursor.execute("""
            SELECT 
                COUNT(CASE WHEN status = 'pending' THEN 1 END) AS pending_tickets,
                COUNT(CASE WHEN status = 'booked' THEN 1 END) AS booked_tickets,
                COUNT(CASE WHEN status = 'confirmed' THEN 1 END) AS confirmed_tickets,
                COUNT(CASE WHEN status = 'cancelled' THEN 1 END) AS cancelled_tickets
            FROM tickets
        """)
        
        row = cursor.fetchone()
        stats["pending_tickets"] = row[0] or 0
        stats["booked_tickets"] = row[1] or 0
        stats["confirmed_tickets"] = row[2] or 0
        stats["cancelled_tickets"] = row[3] or 0
        
        cursor.close()
        conn.close()
        
        print(f"[DB] ✅ Cinema statistics loaded successfully")
        return stats
        
    except Exception as e:
        print(f"[DB] ❌ Error in get_system_statistics: {e}")
        import traceback
        traceback.print_exc()
        return {}