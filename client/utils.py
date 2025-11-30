# utils.py
def normalize_seats(raw):
    """Chuyển list ghế sang int, bỏ giá trị không hợp lệ."""
    seats = []
    if not raw:
        return seats
    for s in raw:
        try:
            seats.append(int(s))
        except Exception:
            continue
    return seats

def normalize_movie_keys(movie: dict):
    """Đảm bảo luôn có movie_id, tránh lỗi KeyError."""
    if "movie_id" not in movie and "id" in movie:
        movie["movie_id"] = movie["id"]
    return movie

def normalize_route_keys(route: str) -> str:
    """
    Chuẩn hóa route để tránh lỗi khi đồng bộ cache hoặc gửi message realtime.
    """
    if not isinstance(route, str):
        return ""

    return route.strip().lower().replace("\\", "/")

def normalize_showtime_keys(showtime):
    """Chuẩn hóa keys của showtime dictionary"""
    if not isinstance(showtime, dict):
        print(f"⚠️ normalize_showtime_keys: Expected dict, got {type(showtime)}")
        return {}
    
    return {
        "id": showtime.get("id") or showtime.get("showtime_id"),
        "showtime_id": showtime.get("showtime_id") or showtime.get("id"),
        "movie_id": showtime.get("movie_id"),
        "movie_title": showtime.get("movie_title") or showtime.get("title"),
        "screen_id": showtime.get("screen_id"),
        "screen_name": showtime.get("screen_name"),
        "cinema_id": showtime.get("cinema_id"),
        "cinema_name": showtime.get("cinema_name"),
        "show_date": showtime.get("show_date"),
        "show_time": showtime.get("show_time"),
        "price": showtime.get("price"),
        "available_seats": showtime.get("available_seats"),
        "duration": showtime.get("duration"),
        "director": showtime.get("director"),
        "cast": showtime.get("cast"),
        "description": showtime.get("description"),
        "rating": showtime.get("rating")
    }