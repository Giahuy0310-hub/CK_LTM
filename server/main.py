import socket
import json
import threading
import uuid
import time
from typing import Optional
import database as db
from .config import HOST, PORT, LOCK_TTL
from .realtime import SeatLockManager, ClientManager, broadcast_event
from .utils import send_json, error_response
from . import handlers

client_manager = ClientManager()
seat_lock_manager = SeatLockManager(ttl=LOCK_TTL)


ACTION_HANDLERS = {
    "auth": {
        "actions": ["register", "login", "check_email", "check_phone", "reset_password"],
        "handler": lambda action, data: handlers.handle_auth(action, data)
    },
    "routes": {
        "actions": ["add_route", "update_route", "delete_route", "get_routes", 
                    "get_routes_list", "search_routes"],
        "handler": lambda action, data: handlers.handle_routes(action, data)
    },
    "trips": {
        "actions": ["get_trips_list", "update_trip", "delete_trip", "add_trip", 
                    "create_trip", "get_trips_by_route", "get_trips_by_filter", 
                    "assign_trip_staff"],
        "handler": lambda action, data: handlers.handle_trips(action, data)
    },
    "vehicles": {
        "actions": ["add_vehicle", "update_vehicle", "delete_vehicle", "get_vehicles", 
                    "get_vehicles_list", "assign_vehicle", "unassign_vehicle", 
                    "get_vehicle_detail", "get_vehicles_by_route", 
                    "check_vehicle_availability"],
        "handler": lambda action, data: handlers.handle_vehicles(action, data)
    },
    "showtimes": {
        "actions": ["get_showtimes_list", "add_showtime", "update_showtime", "delete_showtime",
                    "get_showtimes_by_movie", "get_showtimes_by_filter", "get_showtime_tickets",
                    "get_movies_list", "add_movie", "update_movie", "delete_movie",
                    "get_screens", "get_available_screens"],
        "handler": lambda action, data: handlers.handle_showtimes(action, data)
    },
    "employees": {
        "actions": ["add_employee", "get_employees", "update_employee", 
                    "delete_employee", "login_employee"],
        "handler": lambda action, data: handlers.handle_employees(action, data, db)
    },
    "customers": {
        "actions": ["get_customers", "search_ticket", "update_customer", 
                    "delete_customer", "get_customer_tickets"],
        "handler": lambda action, data: handlers.handle_customers(action, data)
    },
    "cinema_tickets": {
        "actions": ["book_cinema_ticket", "confirm_ticket_payment", "get_booked_seats_cinema", 
                    "cancel_cinema_ticket", "get_cinema_ticket_detail", 
                    "get_available_seats_cinema", "update_cinema_seat", "lock_cinema_seat",
                    "get_locked_seats"],
        "handler": lambda action, data: handlers.handle_cinema_tickets(
            action, data, seat_lock_manager,
            lambda event, exclude=None: broadcast_event(event, client_manager, exclude)
        )
    },
    "concessions": {
        "actions": ["get_concessions", "get_concession_by_id", "add_concession", 
                    "update_concession", "delete_concession", "order_concessions", 
                    "get_ticket_orders", "update_stock"],
        "handler": lambda action, data: handlers.handle_concessions(action, data)
    },
    "tickets": {
        "actions": ["book_ticket", "get_booked_seats", "get_tickets", 
                    "update_ticket", "cancel_ticket", "lock_seat", 
                    "get_ticket_detail", "get_available_times", 
                    "get_available_seats"],
        "handler": lambda action, data: handlers.handle_tickets(
            action, data, seat_lock_manager,
            lambda event, exclude=None: broadcast_event(event, client_manager, exclude)
        )
    },
    "statistics": {
        "actions": ["get_statistics", "get_revenue_stats", "get_booking_stats"],
        "handler": lambda action, data: handlers.handle_statistics(action, data)
    }
}


def process_request(req: dict) -> dict:
    """Xử lý request từ client"""
    try:
        action = req.get("action")
        data = req.get("data", {})
        
        if not action:
            return {"status": "error", "message": "Thiếu action"}
        
        print(f"[SERVER] 📨 Nhận request: action={action}")
        
        # Tìm handler phù hợp
        for handler_name, config in ACTION_HANDLERS.items():
            if action in config["actions"]:
                print(f"[SERVER] ✅ Tìm thấy handler: {handler_name}")
                result = config["handler"](action, data)
                print(f"[SERVER] 📤 Trả về: {result.get('status')}")
                return result
        
        print(f"[SERVER] ❌ Action không được hỗ trợ: {action}")
        return {"status": "error", "message": f"Unknown action: {action}"}
    
    except Exception as e:
        print(f"[ERROR] process_request: {e}")
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": f"Lỗi hệ thống: {str(e)}"}


def handle_realtime_action(conn: socket.socket, client_id: str, req: dict):
    """Xử lý realtime actions: lock_seat, unlock_seat, refresh_lock"""
    action = req.get("action")
    data = req.get("data", {})
    request_id = req.get("_request_id")
    
    print(f"[DEBUG] handle_realtime_action: action={action}, request_id={request_id}")
    
    try:
        if action == "lock_seat":
            showtime_id = data.get("showtime_id")
            seat = data.get("seat")
            
            if showtime_id is None or seat is None:
                send_json(conn, {"status": "error", "message": "Thiếu showtime_id hoặc seat."})
                return
            
            ok, msg = seat_lock_manager.try_lock(client_id, showtime_id, seat)
            response = {"status": "success" if ok else "error", "message": msg}
            if request_id:
                response["_request_id"] = request_id
            send_json(conn, response)
            
            if ok:
                broadcast_event(
                    {"type": "seat_locked", "showtime_id": str(showtime_id), "seat": str(seat)},
                    client_manager,
                    exclude_client_id=client_id
                )
        
        elif action == "unlock_seat":
            showtime_id = data.get("showtime_id")
            seat = data.get("seat")
            
            if showtime_id is None or seat is None:
                response = {"status": "error", "message": "Thiếu showtime_id hoặc seat."}
                if request_id:
                    response["_request_id"] = request_id
                send_json(conn, response)
                return
            
            ok, msg = seat_lock_manager.try_unlock(client_id, showtime_id, seat)
            response = {"status": "success" if ok else "error", "message": msg}
            if request_id:
                response["_request_id"] = request_id
            send_json(conn, response)
            
            if ok:
                broadcast_event(
                    {"type": "seat_unlocked", "showtime_id": str(showtime_id), "seat": str(seat)},
                    client_manager
                )
        
        elif action == "refresh_lock":
            showtime_id = data.get("showtime_id")
            seat = data.get("seat")
            
            if showtime_id is None or seat is None:
                response = {"status": "error", "message": "Thiếu showtime_id hoặc seat."}
                if request_id:
                    response["_request_id"] = request_id
                send_json(conn, response)
                return
            
            ok = seat_lock_manager.refresh_lock(client_id, showtime_id, seat)
            response = {"status": "success" if ok else "error", "message": "Đã refresh khóa." if ok else "Không thể refresh."}
            if request_id:
                response["_request_id"] = request_id
            send_json(conn, response)
        
        elif action == "get_locked_seats":
            showtime_id = data.get("showtime_id")
            
            if showtime_id is None:
                response = {"status": "error", "message": "Thiếu showtime_id."}
                if request_id:
                    response["_request_id"] = request_id
                send_json(conn, response)
                return
            
            locked = seat_lock_manager.get_locked_seats(showtime_id)
            response = {"status": "success", "data": locked}
            if request_id:
                response["_request_id"] = request_id
            send_json(conn, response)
    
    except Exception as e:
        print(f"[ERROR] handle_realtime_action: {e}")
        raise


def cleanup_client(client_id: str):
    """Cleanup khi client disconnect"""
    info = client_manager.remove_client(client_id)
    
    released = seat_lock_manager.cleanup_client_locks(client_id)
    
    for showtime_id, seat in released:
        broadcast_event(
            {"type": "seat_unlocked", "showtime_id": str(showtime_id), "seat": str(seat)},
            client_manager
        )
    
    if info:
        try:
            info["conn"].close()
        except Exception:
            pass
    
    print(f"[CLEANUP] Client {client_id[:8]}... cleaned up, released {len(released)} locks")


def handle_realtime_client(conn: socket.socket, client_id: str, initial_buffer: str):
    """Xử lý client realtime connection"""
    buffer = initial_buffer
    
    try:
        while True:
            try:
                chunk = conn.recv(4096)
                if not chunk:
                    print(f"[REALTIME] Client {client_id[:8]}... disconnected")
                    break
            except socket.timeout:
                continue
            except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError) as e:
                print(f"[REALTIME] Client {client_id[:8]}... lost connection: {type(e).__name__}")
                break
            
            try:
                buffer += chunk.decode("utf-8")
            except UnicodeDecodeError:
                continue
            
            while "\n" in buffer:
                raw, buffer = buffer.split("\n", 1)
                if not raw.strip():
                    continue
                
                try:
                    req = json.loads(raw)
                    action = req.get("action")
                    request_id = req.get("_request_id")
                    
                    print(f"[REALTIME] Action: {action} from client {client_id[:8]}...")
                    
                    if action in ["lock_seat", "unlock_seat", "refresh_lock", "get_locked_seats"]:
                        handle_realtime_action(conn, client_id, req)
                    
                    elif action == "init_realtime":
                        print(f"[REALTIME] Client {client_id[:8]}... initialized")
                        continue
                    
                    else:
                        print(f"[API] Processing {action} for client {client_id[:8]}...")
                        response = process_request(req)
                        
                        if request_id:
                            response["_request_id"] = request_id
                        
                        print(f"[API] Response: {response.get('status')} for {action}")
                        send_json(conn, response)
                
                except json.JSONDecodeError as e:
                    print(f"[ERROR] JSON decode error from {client_id[:8]}...: {e}")
                    try:
                        send_json(conn, {"status": "error", "message": "Invalid JSON"})
                    except:
                        raise
                
                except Exception as e:
                    print(f"[ERROR] Processing message from {client_id[:8]}...: {e}")
                    import traceback
                    traceback.print_exc()
                    try:
                        send_json(conn, {"status": "error", "message": f"Server error: {str(e)}"})
                    except:
                        raise
    
    except Exception as e:
        print(f"[ERROR] Realtime loop for {client_id[:8]}...: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cleanup_client(client_id)


def handle_client(conn: socket.socket, addr: tuple):
    """Xử lý client connection (realtime hoặc API)"""
    client_id = str(uuid.uuid4())
    
    try:
        conn.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        conn.settimeout(60)
    except Exception as e:
        print(f"[ERROR] Cannot set socket options: {e}")
    
    buffer = ""
    is_realtime_connection = False
    remaining_buffer = ""
    
    try:
        first_chunk = conn.recv(4096)
        if not first_chunk:
            conn.close()
            return
        
        buffer += first_chunk.decode("utf-8")
        
        if "\n" in buffer:
            first_msg_raw, remaining_buffer = buffer.split("\n", 1)
            try:
                req = json.loads(first_msg_raw)
                action = req.get("action")
                
                print(f"[DEBUG] First message action: {action} from {addr}")
                
                if action in ["lock_seat", "unlock_seat", "refresh_lock", "get_locked_seats", "init_realtime"]:
                    is_realtime_connection = True
                    print(f"[CONNECT] Realtime connection from {addr}")
            
            except json.JSONDecodeError as e:
                print(f"[ERROR] JSON decode error for first message: {e}")
        
        if is_realtime_connection:
            client_manager.add_client(client_id, conn, addr)
            
            print(f"[CONNECT] Realtime: {addr} (client_id={client_id[:8]}...)")
            
            try:
                send_json(conn, {"type": "welcome", "client_id": client_id})
                print(f"[REALTIME] Sent welcome to {client_id[:8]}...")
            except Exception as e:
                print(f"[ERROR] Cannot send welcome: {e}")
                cleanup_client(client_id)
                return
            
            if "\n" in buffer:
                first_msg_raw = buffer.split("\n")[0]
                try:
                    req = json.loads(first_msg_raw)
                    if req.get("action") not in ["init_realtime"]:
                        print(f"[DEBUG] Processing first message: {req.get('action')}")
                        handle_realtime_action(conn, client_id, req)
                except Exception as e:
                    print(f"[ERROR] Error processing first message: {e}")
            
            print(f"[REALTIME] Entering loop for {client_id[:8]}...")
            handle_realtime_client(conn, client_id, remaining_buffer)
        
        else:
            print(f"[API] Request from: {addr}")
            
            if "\n" in buffer:
                first_msg_raw = buffer.split("\n")[0]
                try:
                    req = json.loads(first_msg_raw)
                    response = process_request(req)
                    send_json(conn, response)
                except Exception as e:
                    print(f"[ERROR] Processing API request: {e}")
            
            conn.close()
            print(f"[API] Request completed: {addr}")
    
    except Exception as e:
        print(f"[ERROR] Handling client {addr}: {e}")
        import traceback
        traceback.print_exc()
        
        if is_realtime_connection:
            cleanup_client(client_id)
        else:
            try:
                conn.close()
            except:
                pass


def lock_cleaner():
    """Background thread: Cleanup expired locks mỗi 10 giây"""
    while True:
        time.sleep(10)
        expired = seat_lock_manager.cleanup_expired()
        
        for showtime_id, seat in expired:
            broadcast_event(
                {"type": "seat_unlocked", "showtime_id": str(showtime_id), "seat": str(seat)},
                client_manager
            )
        
        if expired:
            print(f"[CLEANER] Released {len(expired)} expired locks")


def start_server():
    """Khởi động server"""
    cleaner_thread = threading.Thread(target=lock_cleaner, daemon=True)
    cleaner_thread.start()
    
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen()
        
        print(f"🚀 Server đang chạy tại {HOST}:{PORT}")
        print(f"⏱️  TTL khóa ghế: {LOCK_TTL} giây")
        print("="*50)
        
        while True:
            conn, addr = s.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            thread.start()