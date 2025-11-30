import time
import threading
from typing import Tuple, List, Union


class SeatLockManager:
    """
    Quản lý khóa tạm ghế
    Hỗ trợ cả:
    - Ghế số (xe khách): 1, 2, 3...
    - Ghế chữ (rạp phim): "A1", "B5", "C10"...
    """
    
    def __init__(self, ttl: int = 300):
        self.seat_locks = {}
        self.lock = threading.Lock()
        self.ttl = ttl
    
    def try_lock(self, client_id: str, trip_id: int, seat: Union[int, str]) -> Tuple[bool, str]:
        """
        Khóa ghế tạm
        
        Args:
            client_id: ID client
            trip_id: ID chuyến/suất chiếu
            seat: Số ghế (int hoặc string như "A1", "B5")
        """
        # ✅ Chuẩn hóa: giữ seat dạng string
        key = (str(trip_id), str(seat))
        
        with self.lock:
            existing = self.seat_locks.get(key)
            now = time.time()
            
            if existing:
                if existing["expires"] > now:
                    if existing["client_id"] != client_id:
                        return False, "Ghế đang bị khóa bởi người khác."
                    else:
                        # Refresh lock
                        existing["expires"] = now + self.ttl
                        return True, "Đã refresh khóa ghế."
            
            # Tạo lock mới
            self.seat_locks[key] = {"client_id": client_id, "expires": now + self.ttl}
            print(f"[LOCK] Client {client_id[:8]}... khóa ghế {seat} (trip {trip_id})")
        
        return True, "Đã khóa ghế tạm."
    
    def try_unlock(self, client_id: str, trip_id: int, seat: Union[int, str]) -> Tuple[bool, str]:
        """
        Mở khóa ghế
        
        Args:
            client_id: ID client
            trip_id: ID chuyến/suất chiếu
            seat: Số ghế (int hoặc string)
        """
        # ✅ Chuẩn hóa: giữ seat dạng string
        key = (str(trip_id), str(seat))
        
        with self.lock:
            existing = self.seat_locks.get(key)
            if not existing:
                # ⚠️ Không báo lỗi nếu ghế chưa lock (có thể đã hết hạn)
                print(f"[UNLOCK] ⚠️ Ghế {seat} chưa bị khóa hoặc đã hết hạn")
                return True, "Ghế không bị khóa (có thể đã hết hạn)."
            
            if existing["client_id"] != client_id:
                print(f"[UNLOCK] ❌ Client {client_id[:8]} không có quyền mở khóa ghế {seat}")
                return False, "Bạn không có quyền mở khóa ghế này."
            
            # Xóa lock
            self.seat_locks.pop(key, None)
            print(f"[UNLOCK] ✅ Client {client_id[:8]}... mở khóa ghế {seat} (trip {trip_id})")
        
        return True, "Đã mở khóa ghế."
    
    def refresh_lock(self, client_id: str, trip_id: int, seat: Union[int, str]) -> bool:
        """Refresh thời gian khóa ghế"""
        # ✅ Chuẩn hóa
        key = (str(trip_id), str(seat))
        
        with self.lock:
            existing = self.seat_locks.get(key)
            if existing and existing["client_id"] == client_id:
                existing["expires"] = time.time() + self.ttl
                return True
        return False
    
    def cleanup_client_locks(self, client_id: str) -> List[tuple]:
        """Xóa tất cả lock của một client (khi disconnect)"""
        released = []
        with self.lock:
            for key, lockinfo in list(self.seat_locks.items()):
                if lockinfo.get("client_id") == client_id:
                    self.seat_locks.pop(key, None)
                    released.append(key)
        
        if released:
            print(f"[CLEANUP] Đã xóa {len(released)} ghế của client {client_id[:8]}...")
        
        return released
    
    def cleanup_expired(self) -> List[tuple]:
        """Xóa các lock đã hết hạn"""
        expired = []
        now = time.time()
        
        with self.lock:
            for key, info in list(self.seat_locks.items()):
                if info["expires"] <= now:
                    self.seat_locks.pop(key, None)
                    expired.append(key)
        
        if expired:
            print(f"[CLEANUP] Đã xóa {len(expired)} ghế hết hạn: {expired}")
        
        return expired
    
    def get_locked_seats(self, trip_id: int) -> List[str]:
        """
        Lấy danh sách ghế đang bị khóa
        
        Returns:
            List ghế dạng string ["1", "2", "A5", "B10"...]
        """
        locked_seats = []
        now = time.time()
        
        with self.lock:
            for (t_id, seat), lock_info in self.seat_locks.items():
                if str(t_id) == str(trip_id) and lock_info["expires"] > now:
                    locked_seats.append(seat)  # ✅ Trả về string
        
        return locked_seats
    
    def is_seat_locked(self, trip_id: int, seat: Union[int, str]) -> bool:
        """Kiểm tra ghế có bị khóa không"""
        key = (str(trip_id), str(seat))
        now = time.time()
        
        with self.lock:
            existing = self.seat_locks.get(key)
            if existing and existing["expires"] > now:
                return True
        
        return False
    
    def get_lock_info(self, trip_id: int, seat: Union[int, str]) -> dict:
        """Lấy thông tin chi tiết về lock"""
        key = (str(trip_id), str(seat))
        now = time.time()
        
        with self.lock:
            existing = self.seat_locks.get(key)
            if existing and existing["expires"] > now:
                return {
                    "locked": True,
                    "client_id": existing["client_id"],
                    "expires_in": int(existing["expires"] - now)
                }
        
        return {"locked": False}
    
    def force_unlock(self, trip_id: int, seat: Union[int, str]) -> bool:
        """Force unlock (dùng cho admin/system)"""
        key = (str(trip_id), str(seat))
        
        with self.lock:
            if key in self.seat_locks:
                self.seat_locks.pop(key)
                print(f"[FORCE_UNLOCK] Admin unlock ghế {seat} (trip {trip_id})")
                return True
        
        return False
    
    def get_stats(self) -> dict:
        """Lấy thống kê về locks"""
        now = time.time()
        
        with self.lock:
            active_locks = sum(1 for info in self.seat_locks.values() if info["expires"] > now)
            expired_locks = len(self.seat_locks) - active_locks
            
            locks_by_trip = {}
            for (trip_id, seat), info in self.seat_locks.items():
                if info["expires"] > now:
                    locks_by_trip[trip_id] = locks_by_trip.get(trip_id, 0) + 1
            
            return {
                "total_locks": len(self.seat_locks),
                "active_locks": active_locks,
                "expired_locks": expired_locks,
                "locks_by_trip": locks_by_trip
            }