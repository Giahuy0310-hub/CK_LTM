from typing import List, Dict, Optional
from .db_config import get_connection
import pyodbc
from datetime import datetime


def parse_date(date_str):
    if not date_str:
        return None
    
    if isinstance(date_str, datetime):
        return date_str.strftime('%Y-%m-%d')
    
    try:
        formats = ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y']
        for fmt in formats:
            try:
                return datetime.strptime(str(date_str).strip(), fmt).strftime('%Y-%m-%d')
            except ValueError:
                continue
        return str(date_str).strip()
    except:
        return None


def add_movie(title: str, description: str, duration: int, release_date: str, 
             director: str, cast: str, rating: str, status: str = 'showing') -> Dict:
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        print(f"[DB] add_movie: '{title}' ({duration} phút) - {rating}")
        
        if duration <= 0:
            return {"success": False, "error": "Thời lượng phim phải lớn hơn 0"}
        
        release_date_formatted = parse_date(release_date)
        if not release_date_formatted:
            return {"success": False, "error": "Định dạng ngày phát hành không hợp lệ"}
        
        cur.execute("SELECT id FROM movies WHERE title = ?", (title,))
        existing = cur.fetchone()
        if existing:
            return {"success": False, "error": f"Phim '{title}' đã tồn tại"}
        
        cur.execute("""
            INSERT INTO movies (title, description, duration, release_date, 
                              director, cast, rating, status)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (title, description, duration, release_date_formatted, director, cast, rating, status))
        
        movie_id = cur.fetchone()[0]
        conn.commit()
        
        print(f"[DB] ✓ Movie created: ID={movie_id}")
        return {"success": True, "movie_id": movie_id}
        
    except pyodbc.IntegrityError as e:
        conn.rollback()
        print(f"[DB] ✗ IntegrityError: {e}")
        return {"success": False, "error": "Dữ liệu không hợp lệ hoặc vi phạm ràng buộc"}
        
    except Exception as e:
        conn.rollback()
        print(f"[DB] ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": f"Lỗi hệ thống: {str(e)}"}
        
    finally:
        conn.close()


def update_movie(movie_id: int, title: str, description: str, duration: int, 
                release_date: str, director: str, cast: str, rating: str, 
                status: str = 'showing') -> Dict:
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        print(f"[DB] update_movie: ID={movie_id} → '{title}' ({duration} phút)")
        
        if duration <= 0:
            return {"success": False, "error": "Thời lượng phim phải lớn hơn 0"}
        
        release_date_formatted = parse_date(release_date)
        if not release_date_formatted:
            return {"success": False, "error": "Định dạng ngày phát hành không hợp lệ"}
        
        cur.execute("SELECT id FROM movies WHERE id = ?", (movie_id,))
        if not cur.fetchone():
            return {"success": False, "error": f"Không tìm thấy phim với ID={movie_id}"}
        
        cur.execute("""
            SELECT id FROM movies 
            WHERE title = ? AND id != ?
        """, (title, movie_id))
        
        existing = cur.fetchone()
        if existing:
            return {"success": False, "error": f"Phim '{title}' đã tồn tại"}
        
        cur.execute("""
            UPDATE movies 
            SET title = ?, description = ?, duration = ?, release_date = ?,
                director = ?, cast = ?, rating = ?, status = ?
            WHERE id = ?
        """, (title, description, duration, release_date_formatted, director, cast, rating, status, movie_id))
        
        conn.commit()
        
        print(f"[DB] ✓ Movie updated: ID={movie_id}")
        return {"success": True}
        
    except pyodbc.IntegrityError as e:
        conn.rollback()
        print(f"[DB] ✗ IntegrityError: {e}")
        return {"success": False, "error": "Dữ liệu không hợp lệ hoặc vi phạm ràng buộc"}
        
    except Exception as e:
        conn.rollback()
        print(f"[DB] ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": f"Lỗi hệ thống: {str(e)}"}
        
    finally:
        conn.close()


def delete_movie(movie_id: int) -> Dict:
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        print(f"[DB] delete_movie: ID={movie_id}")
        
        cur.execute("SELECT title FROM movies WHERE id = ?", (movie_id,))
        movie = cur.fetchone()
        
        if not movie:
            return {"success": False, "error": f"Không tìm thấy phim với ID={movie_id}"}
        
        movie_title = movie[0]
        
        cur.execute("SELECT COUNT(*) FROM showtimes WHERE movie_id = ? AND show_date >= CAST(GETDATE() AS DATE)", (movie_id,))
        active_showtimes = cur.fetchone()[0]
        
        if active_showtimes > 0:
            return {
                "success": False, 
                "error": f"Không thể xóa phim '{movie_title}' vì còn {active_showtimes} suất chiếu sắp diễn ra."
            }
        
        cur.execute("DELETE FROM movie_genres WHERE movie_id = ?", (movie_id,))
        cur.execute("DELETE FROM movies WHERE id = ?", (movie_id,))
        conn.commit()
        
        print(f"[DB] ✓ Movie deleted: ID={movie_id}, Title='{movie_title}'")
        return {"success": True}
        
    except pyodbc.IntegrityError as e:
        conn.rollback()
        print(f"[DB] ✗ IntegrityError: {e}")
        return {"success": False, "error": "Không thể xóa phim do ràng buộc dữ liệu"}
        
    except Exception as e:
        conn.rollback()
        print(f"[DB] ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": f"Lỗi hệ thống: {str(e)}"}
        
    finally:
        conn.close()


def get_all_movies() -> List[Dict]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM movies ORDER BY id")
        columns = [col[0] for col in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def get_all_movies_brief() -> List[Dict]:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                id, title, duration, rating, status, 
                director, cast, description, release_date
            FROM movies
            ORDER BY id DESC
        """)
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    except Exception as e:
        print(f"[DB] ❌ Error get_all_movies_brief: {e}")
        return []
    finally:
        cursor.close()
        conn.close()


def get_all_movies_with_showtimes() -> List[Dict]:
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            query = """
            SELECT 
                m.id AS movie_id,
                m.title,
                m.duration,
                m.rating,
                m.status,
                s.id AS showtime_id,
                s.show_date,
                s.show_time,
                s.price,
                sc.screen_name,
                sc.seat_capacity AS total_seats,
                s.available_seats,
                e.name AS created_by
            FROM movies m
            INNER JOIN showtimes s ON m.id = s.movie_id
            LEFT JOIN screens sc ON s.screen_id = sc.id
            LEFT JOIN employees e ON s.created_by = e.id
            WHERE s.show_date >= CAST(GETDATE() AS DATE)
            ORDER BY s.show_date ASC, s.show_time ASC
            """
            cursor.execute(query)
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    except Exception as e:
        print(f"❌ Lỗi get_all_movies_with_showtimes: {e}")
        return []


def search_movies(title: str, genre: str = None) -> List[Dict]:
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            
            if genre:
                query = """
                SELECT DISTINCT
                    m.id AS movie_id,
                    m.title,
                    m.duration,
                    m.rating,
                    m.status,
                    STRING_AGG(g.name, ', ') AS genres
                FROM movies m
                LEFT JOIN movie_genres mg ON m.id = mg.movie_id
                LEFT JOIN genres g ON mg.genre_id = g.id
                WHERE m.title LIKE ? AND g.name LIKE ?
                GROUP BY m.id, m.title, m.duration, m.rating, m.status
                ORDER BY m.title
                """
                cursor.execute(query, (f"%{title.strip()}%", f"%{genre.strip()}%"))
            else:
                query = """
                SELECT 
                    m.id AS movie_id,
                    m.title,
                    m.duration,
                    m.rating,
                    m.status
                FROM movies m
                WHERE m.title LIKE ?
                ORDER BY m.title
                """
                cursor.execute(query, (f"%{title.strip()}%",))
            
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    except Exception as e:
        print(f"❌ Lỗi search_movies: {e}")
        import traceback
        traceback.print_exc()
        return []


def check_screen_availability(screen_id: int, show_date: str, show_time: str) -> bool:
    with get_connection() as conn:
        cur = conn.cursor()
        
        cur.execute("""
            SELECT COUNT(*) as count
            FROM showtimes
            WHERE screen_id = ? 
              AND show_date = ?
              AND show_time = ?
        """, (screen_id, show_date, show_time))
        
        result = cur.fetchone()
        conflict_count = result[0] if result else 0
        return conflict_count == 0


def get_screens_by_cinema(cinema_id: int) -> List[Dict]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, screen_name, seat_capacity, screen_type, status
            FROM screens
            WHERE cinema_id = ? AND status = 'active'
            ORDER BY screen_name
        """, (cinema_id,))
        
        columns = [c[0] for c in cur.description]
        rows = cur.fetchall()
        print(f"[DB] Found {len(rows)} screens for cinema {cinema_id}")
        return [dict(zip(columns, r)) for r in rows]


def get_all_screens(cinema_id: Optional[int] = None) -> List[Dict]:
    with get_connection() as conn:
        cur = conn.cursor()
        if cinema_id is not None:
            print(f"[DB] get_all_screens - cinema_id = {cinema_id}")
            cur.execute("""
                SELECT id, screen_name, seat_capacity, screen_type, status, cinema_id
                FROM screens
                WHERE cinema_id = ? AND status = 'active'
                ORDER BY screen_name
            """, (cinema_id,))
        else:
            print("[DB] get_all_screens - all screens")
            cur.execute("""
                SELECT id, screen_name, seat_capacity, screen_type, status, cinema_id
                FROM screens
                WHERE status = 'active'
                ORDER BY screen_name
            """)
        
        columns = [c[0] for c in cur.description]
        rows = cur.fetchall()
        print(f"[DB] Fetched {len(rows)} screens")
        return [dict(zip(columns, r)) for r in rows]


def get_available_screens(movie_id: int, show_date: str, show_time: str) -> List[Dict]:
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            query = """
            SELECT 
                s.id,
                s.screen_name,
                s.seat_capacity,
                s.screen_type,
                c.name AS cinema_name
            FROM screens s
            LEFT JOIN cinemas c ON s.cinema_id = c.id
            WHERE s.status = 'active'
              AND s.id NOT IN (
                  SELECT screen_id 
                  FROM showtimes 
                  WHERE show_date = ? AND show_time = ?
              )
            ORDER BY s.screen_name
            """
            cursor.execute(query, (show_date, show_time))
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    except Exception as e:
        print(f"❌ Lỗi get_available_screens: {e}")
        return []


def get_showtimes_list() -> List[Dict]:
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        print("[DB] get_showtimes_list")
        
        cur.execute("""
            SELECT 
                s.id,
                s.movie_id,
                m.title AS movie_title,
                m.duration,
                s.screen_id,
                sc.screen_name,
                s.show_date,
                s.show_time,
                s.price,
                s.available_seats,
                sc.seat_capacity AS total_seats,
                s.created_by
            FROM showtimes s
            LEFT JOIN movies m ON s.movie_id = m.id
            LEFT JOIN screens sc ON s.screen_id = sc.id
            WHERE s.show_date >= CAST(GETDATE() AS DATE)
            ORDER BY s.show_date DESC, s.show_time DESC
        """)
        
        rows = cur.fetchall()
        showtimes = []
        
        for row in rows:
            showtimes.append({
                "id": row[0],
                "movie_id": row[1],
                "movie_title": row[2] or "N/A",
                "duration": row[3] or 0,
                "screen_id": row[4],
                "screen_name": row[5] or "N/A",
                "show_date": row[6] or "N/A",
                "show_time": row[7] or "N/A",
                "price": row[8] or 0,
                "available_seats": row[9] or 0,
                "total_seats": row[10] or 0,
                "created_by": row[11]
            })
        
        print(f"[DB] ✓ Found {len(showtimes)} showtimes")
        return showtimes
        
    except Exception as e:
        print(f"[DB] ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return []
        
    finally:
        conn.close()


def get_showtimes_by_movie(movie_id: int) -> List[Dict]:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                s.id,
                s.show_date,
                s.show_time,
                s.price,
                s.available_seats,
                sc.screen_name,
                c.name AS cinema_name
            FROM showtimes s
            LEFT JOIN screens sc ON s.screen_id = sc.id
            LEFT JOIN cinemas c ON sc.cinema_id = c.id
            WHERE s.movie_id = ? AND s.show_date >= CAST(GETDATE() AS DATE)
            ORDER BY s.show_date, s.show_time
        """, (movie_id,))
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return [
            {
                "id": r[0],
                "show_date": r[1],
                "show_time": r[2],
                "price": r[3],
                "available_seats": r[4],
                "screen_name": r[5],
                "cinema_name": r[6]
            }
            for r in rows
        ]
    except Exception as e:
        print(f"❌ Lỗi get_showtimes_by_movie: {e}")
        return []


def get_showtimes_by_filter(movie_title: str, show_date: str, cinema_id: int = None) -> List[Dict]:
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        if cinema_id:
            query = """
            SELECT 
                s.id AS showtime_id,
                m.title AS movie_title,
                m.duration,
                m.rating,
                s.show_date,
                s.show_time,
                s.price,
                s.available_seats,
                sc.screen_name,
                c.name AS cinema_name
            FROM showtimes s
            JOIN movies m ON m.id = s.movie_id
            LEFT JOIN screens sc ON s.screen_id = sc.id
            LEFT JOIN cinemas c ON sc.cinema_id = c.id
            WHERE m.title LIKE ? 
              AND s.show_date = ?
              AND c.id = ?
            ORDER BY s.show_time
            """
            cur.execute(query, (f"%{movie_title}%", show_date, cinema_id))
        else:
            query = """
            SELECT 
                s.id AS showtime_id,
                m.title AS movie_title,
                m.duration,
                m.rating,
                s.show_date,
                s.show_time,
                s.price,
                s.available_seats,
                sc.screen_name,
                c.name AS cinema_name
            FROM showtimes s
            JOIN movies m ON m.id = s.movie_id
            LEFT JOIN screens sc ON s.screen_id = sc.id
            LEFT JOIN cinemas c ON sc.cinema_id = c.id
            WHERE m.title LIKE ? 
              AND s.show_date = ?
            ORDER BY s.show_time
            """
            cur.execute(query, (f"%{movie_title}%", show_date))
            
        columns = [col[0] for col in cur.description]
        results = [dict(zip(columns, row)) for row in cur.fetchall()]
        cur.close()
        conn.close()
        return results
    except Exception as e:
        print(f"❌ Lỗi get_showtimes_by_filter: {e}")
        return []


def add_showtime(movie_id: int, screen_id: int, show_date: str, show_time: str, 
                price: float, created_by: Optional[int] = None) -> Dict:
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        print(f"[DB] add_showtime: movie={movie_id}, screen={screen_id}, date={show_date}, time={show_time}")
        
        cur.execute("SELECT id FROM movies WHERE id = ?", (movie_id,))
        if not cur.fetchone():
            return {"success": False, "error": f"Phim với ID={movie_id} không tồn tại"}
        
        cur.execute("SELECT seat_capacity FROM screens WHERE id = ?", (screen_id,))
        screen = cur.fetchone()
        if not screen:
            return {"success": False, "error": f"Phòng chiếu với ID={screen_id} không tồn tại"}
        
        total_seats = screen[0]
        available_seats = total_seats
        
        cur.execute("""
            SELECT id FROM showtimes 
            WHERE screen_id = ? AND show_date = ? AND show_time = ?
        """, (screen_id, show_date, show_time))
        
        if cur.fetchone():
            return {"success": False, "error": "Đã có suất chiếu khác trong phòng này vào thời gian này"}
        
        if created_by:
            cur.execute("""
                INSERT INTO showtimes (movie_id, screen_id, show_date, show_time, 
                                     price, available_seats, created_by)
                OUTPUT INSERTED.id
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (movie_id, screen_id, show_date, show_time, price, available_seats, created_by))
        else:
            cur.execute("""
                INSERT INTO showtimes (movie_id, screen_id, show_date, show_time, 
                                     price, available_seats)
                OUTPUT INSERTED.id
                VALUES (?, ?, ?, ?, ?, ?)
            """, (movie_id, screen_id, show_date, show_time, price, available_seats))
        
        showtime_id = cur.fetchone()[0]
        conn.commit()
        
        print(f"[DB] ✓ Showtime added: ID={showtime_id}")
        return {"success": True, "showtime_id": showtime_id}
        
    except pyodbc.IntegrityError as e:
        conn.rollback()
        print(f"[DB] ✗ IntegrityError: {e}")
        return {"success": False, "error": "Dữ liệu không hợp lệ hoặc vi phạm ràng buộc"}
        
    except Exception as e:
        conn.rollback()
        print(f"[DB] ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": f"Lỗi hệ thống: {str(e)}"}
        
    finally:
        conn.close()


def update_showtime(showtime_id: int, movie_id: int, screen_id: int, show_date: str, 
                   show_time: str, price: float) -> Dict:
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        print(f"[DB] update_showtime: ID={showtime_id} → movie={movie_id}, screen={screen_id}, date={show_date}, time={show_time}")
        
        cur.execute("SELECT id FROM showtimes WHERE id = ?", (showtime_id,))
        if not cur.fetchone():
            return {"success": False, "error": f"Không tìm thấy suất chiếu với ID={showtime_id}"}
        
        cur.execute("SELECT id FROM movies WHERE id = ?", (movie_id,))
        if not cur.fetchone():
            return {"success": False, "error": f"Phim với ID={movie_id} không tồn tại"}
        
        cur.execute("SELECT id, seat_capacity FROM screens WHERE id = ?", (screen_id,))
        screen = cur.fetchone()
        if not screen:
            return {"success": False, "error": f"Phòng chiếu với ID={screen_id} không tồn tại"}
        
        cur.execute("""
            SELECT id FROM showtimes 
            WHERE screen_id = ? AND show_date = ? AND show_time = ? AND id != ?
        """, (screen_id, show_date, show_time, showtime_id))
        
        if cur.fetchone():
            return {"success": False, "error": "Đã tồn tại suất chiếu khác với cùng phòng và thời gian"}
        
        cur.execute("""
            UPDATE showtimes 
            SET movie_id = ?, screen_id = ?, show_date = ?, show_time = ?, price = ?
            WHERE id = ?
        """, (movie_id, screen_id, show_date, show_time, price, showtime_id))
        
        conn.commit()
        
        print(f"[DB] ✓ Showtime updated: ID={showtime_id}")
        return {"success": True}
        
    except pyodbc.IntegrityError as e:
        conn.rollback()
        print(f"[DB] ✗ IntegrityError: {e}")
        return {"success": False, "error": "Dữ liệu không hợp lệ hoặc vi phạm ràng buộc"}
        
    except Exception as e:
        conn.rollback()
        print(f"[DB] ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": f"Lỗi hệ thống: {str(e)}"}
        
    finally:
        conn.close()


def delete_showtime(showtime_id: int) -> Dict:
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        print(f"[DB] delete_showtime: ID={showtime_id}")
        
        cur.execute("""
            SELECT s.id, m.title, s.show_date, s.show_time
            FROM showtimes s
            LEFT JOIN movies m ON s.movie_id = m.id
            WHERE s.id = ?
        """, (showtime_id,))
        
        showtime = cur.fetchone()
        
        if not showtime:
            return {"success": False, "error": f"Không tìm thấy suất chiếu với ID={showtime_id}"}
        
        movie_title = showtime[1] or "N/A"
        show_date = showtime[2]
        show_time = showtime[3]
        
        cur.execute("SELECT COUNT(*) FROM tickets WHERE showtime_id = ?", (showtime_id,))
        ticket_count = cur.fetchone()[0]
        
        if ticket_count > 0:
            return {
                "success": False,
                "error": f"Không thể xóa suất chiếu '{movie_title}' vào {show_date} {show_time} vì có {ticket_count} vé đã đặt. Vui lòng hủy các vé trước."
            }
        
        cur.execute("DELETE FROM showtimes WHERE id = ?", (showtime_id,))
        conn.commit()
        
        print(f"[DB] ✓ Showtime deleted: ID={showtime_id}, Movie='{movie_title}', Time={show_date} {show_time}")
        return {"success": True}
        
    except pyodbc.IntegrityError as e:
        conn.rollback()
        print(f"[DB] ✗ IntegrityError: {e}")
        return {"success": False, "error": "Không thể xóa suất chiếu do ràng buộc dữ liệu"}
        
    except Exception as e:
        conn.rollback()
        print(f"[DB] ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": f"Lỗi hệ thống: {str(e)}"}
        
    finally:
        conn.close()


def get_showtime_tickets(showtime_id: int) -> List[Dict]:
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            query = """
            SELECT 
                t.id,
                t.seat_number,
                t.price,
                t.status,
                t.booking_time,
                c.name AS customer_name,
                c.phone AS customer_phone
            FROM tickets t
            LEFT JOIN customers c ON t.customer_id = c.id
            WHERE t.showtime_id = ?
            ORDER BY t.seat_number
            """
            cursor.execute(query, (showtime_id,))
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
    except Exception as e:
        print(f"❌ Lỗi get_showtime_tickets: {e}")
        return []