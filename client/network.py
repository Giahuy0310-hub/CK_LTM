import socket
import json
import threading
import time

HOST, PORT = "127.0.0.1", 65432

client_socket = None
socket_lock = threading.Lock()
listeners = {}
connected = threading.Event()
client_id = None
_listener_thread = None
_stop_reconnect = False
_cache_sync_enabled = False


def add_listener(event_type, callback):
    if event_type not in listeners:
        listeners[event_type] = []
    if callback not in listeners[event_type]:
        listeners[event_type].append(callback)


def remove_listener(event_type, callback):
    if event_type in listeners and callback in listeners[event_type]:
        listeners[event_type].remove(callback)


def stop_reconnect():
    global _stop_reconnect
    _stop_reconnect = True
    print("[Network] 🛑 Đã đặt cờ dừng reconnect")


def enable_reconnect():
    global _stop_reconnect
    _stop_reconnect = False
    print("[Network] ✅ Đã bật lại reconnect")


def init_realtime_connection():
    global client_socket, client_id, _listener_thread

    with socket_lock:
        if client_socket is not None:
            return True

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((HOST, PORT))
            client_socket = sock

            init_msg = {"action": "init_realtime"}
            sock.sendall((json.dumps(init_msg, ensure_ascii=False) + "\n").encode("utf-8"))

            sock.settimeout(5)
            buffer = ""
            try:
                while "\n" not in buffer:
                    chunk = sock.recv(1024)
                    if not chunk:
                        raise Exception("Server đóng kết nối khi chờ welcome")
                    buffer += chunk.decode("utf-8")

                if "\n" in buffer:
                    raw, _ = buffer.split("\n", 1)
                    welcome = json.loads(raw)
                    if welcome.get("type") == "welcome":
                        client_id = welcome.get("client_id")
                        print(f"[Realtime] ✅ Kết nối thành công! ID: {client_id[:12]}...")
            except socket.timeout:
                print("[Realtime] ⚠️ Timeout khi chờ welcome, nhưng vẫn tiếp tục...")

            connected.set()

            if _listener_thread is None or not _listener_thread.is_alive():
                _listener_thread = threading.Thread(target=listen_server, daemon=True)
                _listener_thread.start()
            
            setup_cache_realtime_sync()

            return True

        except Exception as e:
            print(f"[Realtime] ❌ Lỗi kết nối: {e}")
            if client_socket:
                try:
                    client_socket.close()
                except:
                    pass
            client_socket = None
            connected.clear()
            return False


def listen_server():
    global client_socket, _stop_reconnect
    buffer = ""
    incomplete_bytes = b""
    print("[Realtime] 🎧 Bắt đầu lắng nghe server...")

    while True:
        try:
            if client_socket is None:
                print("[Realtime] Socket is None, thoát listener")
                break

            client_socket.settimeout(60)
            data = client_socket.recv(4096)

            if not data:
                print("[Realtime] Server đóng kết nối")
                break

            try:
                if incomplete_bytes:
                    data = incomplete_bytes + data
                    incomplete_bytes = b""
                buffer += data.decode("utf-8")
            except UnicodeDecodeError:
                try:
                    buffer += data.decode("utf-8", errors="ignore")
                except:
                    incomplete_bytes = data[-10:]
                    buffer += data[:-10].decode("utf-8", errors="ignore")

            while "\n" in buffer:
                raw, buffer = buffer.split("\n", 1)
                if not raw.strip():
                    continue
                try:
                    msg = json.loads(raw)
                    event_type = msg.get("type")

                    if msg.get("status"):
                        if "response" in listeners:
                            for callback in list(listeners["response"]):
                                try:
                                    callback(msg)
                                except Exception as e:
                                    print(f"[Realtime] Lỗi callback: {e}")

                    if event_type and event_type in listeners:
                        for callback in list(listeners[event_type]):
                            try:
                                callback(msg)
                            except Exception as e:
                                print(f"[Realtime] Lỗi callback: {e}")

                    if event_type in ["seat_locked", "seat_unlocked"]:
                        print(f"[Realtime] 📢 {event_type}: Ghế {msg.get('seat')} - Showtime {msg.get('showtime_id')}")
                except json.JSONDecodeError:
                    print(f"[Realtime] JSON error: {raw[:100]}")

        except socket.timeout:
            continue
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError) as e:
            print(f"[Realtime] ⚠️ Mất kết nối: {type(e).__name__}")
            break
        except Exception as e:
            print(f"[Realtime] ❌ Lỗi: {e}")
            break

    with socket_lock:
        if client_socket:
            try:
                client_socket.close()
            except:
                pass
        client_socket = None
    connected.clear()
    print("[Realtime] 🔌 Đã ngắt kết nối")

    if not _stop_reconnect:
        time.sleep(3)
        if not connected.is_set():
            print("[Realtime] 🔄 Đang thử kết nối lại...")
            init_realtime_connection()
    else:
        print("[Realtime] 🚫 Reconnect đã bị dừng, không kết nối lại")


def send_request(req, timeout=30):
    """Gửi request và chờ response (dùng cho lock_seat, unlock_seat, get_locked_seats)"""
    global client_socket

    if not connected.is_set():
        print("[Realtime] Chưa kết nối, đang khởi tạo...")
        if not init_realtime_connection():
            return {"status": "error", "message": "Không thể kết nối tới server"}
        connected.wait(5)

    if not connected.is_set():
        return {"status": "error", "message": "Không thể kết nối tới server"}

    request_id = f"{time.time()}_{threading.current_thread().ident}"
    req["_request_id"] = request_id

    response_event = threading.Event()
    response_data = {}

    def response_handler(msg):
        if msg.get("_request_id") == request_id:
            response_data.update(msg)
            response_event.set()

    add_listener("response", response_handler)

    try:
        with socket_lock:
            if client_socket:
                client_socket.sendall((json.dumps(req, ensure_ascii=False) + "\n").encode("utf-8"))
            else:
                return {"status": "error", "message": "Socket không khả dụng"}

        if response_event.wait(timeout):
            return response_data
        else:
            print(f"[Realtime] ⏱️ Timeout cho {req.get('action')}")
            return {"status": "error", "message": "Timeout"}

    except Exception as e:
        print(f"[Realtime] ❌ Lỗi gửi request: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        remove_listener("response", response_handler)


def send_socket_message(data: dict):
    """Gửi message realtime (lock_seat, unlock_seat cho rạp phim)"""
    global client_socket

    if not connected.is_set():
        print("[Realtime] Chưa kết nối, đang khởi tạo...")
        if not init_realtime_connection():
            return False
        connected.wait(3)

    if not connected.is_set():
        print("[Realtime] Không thể kết nối")
        return False

    try:
        msg = {
            "action": data.get("type"),
            "data": {
                "showtime_id": data.get("showtime_id"),
                "seat": data.get("seat")
            }
        }

        with socket_lock:
            if client_socket:
                client_socket.sendall((json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
                print(f"[Realtime] 📤 Gửi {data.get('type')}: Ghế {data.get('seat')}")
                return True
            else:
                print("[Realtime] Socket không khả dụng")
                return False

    except Exception as e:
        print(f"[Realtime] ❌ Lỗi gửi: {e}")
        with socket_lock:
            if client_socket:
                try:
                    client_socket.close()
                except:
                    pass
            client_socket = None
        connected.clear()
        return False


def close_connection():
    global client_socket
    
    stop_reconnect()
    
    with socket_lock:
        if client_socket:
            try:
                client_socket.close()
            except:
                pass
            client_socket = None
    
    connected.clear()
    listeners.clear()
    print("[Realtime] Đã đóng kết nối thủ công")


def setup_cache_realtime_sync():
    global _cache_sync_enabled
    
    if _cache_sync_enabled:
        print("[Realtime→Cache] ⚠️ Cache sync đã được setup")
        return
    
    try:
        from cache_manager import get_cache_manager
        cache_manager = get_cache_manager()
        
        INVALIDATION_MAP = {
            'route_added': ['routes'],
            'route_updated': ['routes'],
            'route_deleted': ['routes'],
            'trip_added': ['routes'],
            'trip_updated': ['routes'],
            'trip_deleted': ['routes'],
            'vehicle_added': ['vehicles'],
            'vehicle_updated': ['vehicles'],
            'vehicle_deleted': ['vehicles'],
            'vehicle_assigned': ['routes', 'vehicles'],
            'vehicle_unassigned': ['routes', 'vehicles'],
            'seat_locked': ['showtimes'],
            'seat_unlocked': ['showtimes'],
            'ticket_booked': ['showtimes', 'tickets'],
            'ticket_updated': ['tickets'],
            'ticket_cancelled': ['showtimes', 'tickets'],
            'customer_added': ['customers'],
            'customer_updated': ['customers'],
            'customer_deleted': ['customers'],
            'employee_added': ['employees'],
            'employee_updated': ['employees'],
            'employee_deleted': ['employees'],
        }
        
        def handle_cache_invalidation(event_type, data):
            cache_keys = INVALIDATION_MAP.get(event_type, [])
            if cache_keys:
                print(f"[Realtime→Cache] 🔔 Event '{event_type}' → Invalidate {cache_keys}")
                for key in cache_keys:
                    cache_manager.invalidate(key)
        
        for event_type in INVALIDATION_MAP.keys():
            add_listener(event_type, lambda data, et=event_type: handle_cache_invalidation(et, data))
        
        _cache_sync_enabled = True
        print("[Realtime→Cache] ✅ Đã setup cache-realtime sync")
        
    except ImportError:
        print("[Realtime→Cache] ⚠️ Không tìm thấy cache_manager, bỏ qua sync")
    except Exception as e:
        print(f"[Realtime→Cache] ❌ Lỗi setup sync: {e}")