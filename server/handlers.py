from typing import Dict
import database as db
import hashlib
from database import login_employee  
import bcrypt

def handle_routes(action: str, data: dict) -> dict:
    """Xử lý các request liên quan đến routes."""
    
    if action == "get_routes":
        routes = db.get_all_routes_with_trips()
        return {"status": "success", "data": routes}
    
    elif action == "get_routes_list":
        routes = db.get_all_routes_brief()
        return {"status": "success", "data": routes}
    

    elif action == "update_route":
        route_id = data.get("route_id")
        route_name = data.get("route_name", "").strip()
        departure = data.get("departure", "").strip()
        destination = data.get("destination", "").strip()
        price = data.get("price", 0)
        
        if not route_id:
            return {
                "status": "error",
                "message": "Thiếu route_id"
            }
        
        if not all([route_name, departure, destination]):
            return {
                "status": "error",
                "message": "Thiếu thông tin: tên tuyến, điểm đi, điểm đến"
            }
        
        try:
            route_id = int(route_id)
            price = float(price)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "route_id hoặc giá vé không hợp lệ"
            }
        
        result = db.update_route(
            route_id=route_id,
            route_name=route_name,
            departure=departure,
            destination=destination,
            price=price
        )
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Cập nhật tuyến thành công"
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    
    elif action == "delete_route":
        route_id = data.get("route_id")
        
        if not route_id:
            return {
                "status": "error",
                "message": "Thiếu route_id"
            }
        
        try:
            route_id = int(route_id)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "route_id không hợp lệ"
            }
        
        result = db.delete_route(route_id=route_id)
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Xóa tuyến thành công"
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    

    elif action == "add_route":
        result = db.add_route(
            route_name=data.get("route_name", "").strip(),
            departure=data.get("departure", "").strip(),
            destination=data.get("destination", "").strip(),
            price=data.get("price", 0)
        )
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Thêm tuyến thành công",
                "data": {"route_id": result["route_id"]}
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    
    elif action == "search_routes":
        departure = data.get("departure")
        destination = data.get("destination")
        
        if not all([departure, destination]):
            return {"status": "error", "message": "Thiếu điểm đi hoặc điểm đến."}
        
        routes = db.search_routes(departure, destination)
        
        # Format departure_time
        for r in routes:
            dep_time = r.get("departure_time")
            if dep_time:
                r["departure_time"] = (
                    dep_time.strftime("%Y-%m-%d %H:%M:%S")
                    if hasattr(dep_time, "strftime")
                    else str(dep_time)
                )
        
        return {"status": "success", "data": routes}
    
    return {"status": "error", "message": f"Unknown routes action: {action}"}


def handle_auth(action: str, data: dict) -> dict:
    try:
        if action == "register":
            name = data.get("name", "").strip()
            phone = data.get("phone", "").strip()
            email = data.get("email", "").strip().lower()
            password = data.get("password", "")  # ✅ SỬA: Nhận plain password
            
            if not name or not phone or not email or not password:
                return {"status": "error", "message": "Thiếu thông tin bắt buộc!"}
            
            if len(name) < 2:
                return {"status": "error", "message": "Tên phải có ít nhất 2 ký tự!"}
            
            if db.check_email_exists(email):
                return {"status": "error", "message": "Email đã được đăng ký!"}
            
            if db.check_phone_exists(phone):
                return {"status": "error", "message": "Số điện thoại đã được đăng ký!"}
            
            # ✅ THÊM: Hash password bằng bcrypt
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            
            result = db.add_customer(name=name, phone=phone, email=email, password_hash=password_hash)
            
            if result.get("success"):
                print(f"[AUTH] ✓ Registered: {email}")
                return {
                    "status": "success",
                    "message": "Đăng ký thành công!",
                    "data": {
                        "id": result.get("id"),
                        "name": name,
                        "email": email,
                        "phone": phone,
                        "user_type": "customer"
                    }
                }
            else:
                return {"status": "error", "message": result.get("error", "Lỗi đăng ký!")}
        
        elif action == "login":
                    email = data.get("email", "").strip().lower()
                    password = data.get("password", "")  # ✅ SỬA: Nhận plain password
                    
                    if not email or not password:
                        return {"status": "error", "message": "Vui lòng nhập đầy đủ thông tin!"}
                    
                    # ✅ SỬA: Lấy customer với password_hash
                    customer = db.get_customer_by_email(email)  # Lấy full customer info
                    
                    if customer:
                        stored_hash = customer.get("password_hash")
                        
                        # ✅ THÊM: Verify bcrypt password
                        if stored_hash and bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                            print(f"[AUTH] ✓ Customer Login: {email}")
                            return {
                                "status": "success",
                                "message": "Đăng nhập thành công!",
                                "data": {
                                    "id": customer["id"],
                                    "name": customer["name"],
                                    "email": customer["email"],
                                    "phone": customer["phone"],
                                    "membership_level": customer.get("membership_level"),
                                    "user_type": "customer"
                                }
                            }
                    
                    print(f"[AUTH] ✗ Login failed: {email}")
                    return {"status": "error", "message": "Email hoặc mật khẩu không đúng!"}
        
        elif action == "check_email":
            email = data.get("email", "").strip().lower()
            if not email:
                return {"status": "error", "message": "Email không được để trống!"}
            return {"status": "success", "exists": db.check_email_exists(email)}
        
        elif action == "check_phone":
            phone = data.get("phone", "").strip()
            if not phone:
                return {"status": "error", "message": "Số điện thoại không được để trống!"}
            return {"status": "success", "exists": db.check_phone_exists(phone)}
        
        elif action == "reset_password":
            email = data.get("email", "").strip().lower()
            new_password = data.get("new_password", "")  # ✅ SỬA: Nhận plain password
            
            if not email or not new_password:
                return {"status": "error", "message": "Thiếu thông tin bắt buộc!"}
            
            # Kiểm tra email có tồn tại không
            if not db.check_email_exists(email):
                return {"status": "error", "message": "Email không tồn tại trong hệ thống!"}
            
            # Lấy thông tin customer để có customer_id
            customer = db.get_customer_by_email(email)
            
            if not customer:
                return {"status": "error", "message": "Không tìm thấy thông tin khách hàng!"}
            
            # ✅ THÊM: Hash password mới bằng bcrypt
            new_password_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            
            # Update password
            success = db.update_customer_password(customer['id'], new_password_hash)
            
            if success:
                print(f"[AUTH] ✓ Password reset: {email}")
                return {
                    "status": "success",
                    "message": "Đổi mật khẩu thành công!"
                }
            else:
                return {"status": "error", "message": "Không thể cập nhật mật khẩu!"}
        
        else:
            return {"status": "error", "message": f"Unknown auth action: {action}"}
    
    except Exception as e:
        print(f"[AUTH] ❌ Error: {e}")
        return {"status": "error", "message": f"Lỗi xử lý request: {e}"}

def handle_employees(action: str, data: dict, db) -> dict:
    """Xử lý TẤT CẢ các action liên quan đến employees"""
    
    # ✅ SỬA: XỬ LÝ LOGIN EMPLOYEE
    if action == "login_employee":
        username = data.get("username", "").strip()
        password = data.get("password", "")  # ✅ Plain password
        
        if not username or not password:
            return {"status": "error", "message": "Vui lòng nhập đầy đủ thông tin!"}
        
        # Lấy employee info
        employee = db.get_employee_by_username(username)  # ✅ Cần hàm này trong database.py
        
        if employee:
            stored_hash = employee.get("password_hash")
            
            # ✅ Verify bcrypt password
            if stored_hash and bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                print(f"[AUTH] ✓ Employee Login: {username}")
                return {
                    "status": "success",
                    "message": "Đăng nhập thành công!",
                    "data": {
                        "id": employee["id"],
                        "name": employee["name"],
                        "username": employee["username"],
                        "phone": employee.get("phone"),
                        "role_id": employee.get("role_id"),
                        "role_name": employee.get("role_name"),
                        "user_type": "employee"
                    }
                }
        
        print(f"[AUTH] ✗ Employee login failed: {username}")
        return {"status": "error", "message": "Username hoặc mật khẩu không đúng!"}
    

    # ✅ XỬ LÝ GET EMPLOYEES
    elif action == "get_employees":
        return {"status": "success", "data": db.get_all_employees()}

    # ✅ XỬ LÝ UPDATE EMPLOYEE
    elif action == "update_employee":
        emp_id = data.get("id")
        name = data.get("name")
        phone = data.get("phone")
        role = data.get("role")
        username = data.get("username")

        if not all([emp_id, name, phone, role, username]):
            return {"status": "error", "message": "Thiếu thông tin."}

        result = db.update_employee(emp_id, name, phone, role, username)
        if result.get("success"):
            return {"status": "success", "message": "Cập nhật thành công."}
        return {"status": "error", "message": result.get("error", "Không thể cập nhật.")}

    # ✅ XỬ LÝ DELETE EMPLOYEE
    elif action == "delete_employee":
        emp_id = data.get("id")
        if not emp_id:
            return {"status": "error", "message": "Thiếu ID nhân viên."}

        result = db.delete_employee(emp_id)
        if result.get("success"):
            return {"status": "success", "message": "Đã xóa nhân viên."}
        return {"status": "error", "message": result.get("error", "Không thể xóa.")}

    return {"status": "error", "message": f"Unknown employees action: {action}"}



def handle_customers(action: str, data: dict) -> dict:
    """Xử lý các request liên quan đến customers."""
    
    if action == "get_customers":
        customers = db.get_all_customers()
        return {"status": "success", "data": customers}
    
    elif action == "get_customer_tickets":
        """✅ Lấy vé của khách hàng (cho màn hình 'Vé của tôi')"""
        customer_id = data.get("customer_id")
        
        if not customer_id:
            return {"status": "error", "message": "Thiếu customer_id"}
        
        try:
            tickets = db.get_customer_tickets(customer_id)
            return {"status": "success", "data": tickets}
        except Exception as e:
            print(f"[ERROR] get_customer_tickets: {e}")
            import traceback
            traceback.print_exc()
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "search_ticket":
        """✅ Tìm kiếm khách hàng theo SĐT"""
        phone = data.get("phone")
        
        if not phone:
            return {"status": "error", "message": "Thiếu số điện thoại"}
        
        try:
            customers = db.search_customer_by_phone(phone)
            
            if not customers:
                return {"status": "success", "data": []}
            
            return {"status": "success", "data": customers}
        
        except Exception as e:
            print(f"[ERROR] search_ticket: {e}")
            import traceback
            traceback.print_exc()
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "update_customer":
        cid = data.get("id")
        name = data.get("name")
        phone = data.get("phone")
        email = data.get("email")
        
        if not all([cid, name, phone]):
            return {"status": "error", "message": "Thiếu thông tin khách hàng"}
        
        result = db.update_customer(cid, name, phone, email)
        if result.get("success"):
            return {"status": "success", "message": "Cập nhật khách hàng thành công"}
        return {"status": "error", "message": result.get("error", "Không thể cập nhật")}
    
    elif action == "delete_customer":
        cid = data.get("id")
        if not cid:
            return {"status": "error", "message": "Thiếu ID khách hàng"}
        
        result = db.delete_customer(cid)
        if result.get("success"):
            return {"status": "success", "message": result.get("message", "Đã xóa khách hàng")}
        return {"status": "error", "message": result.get("error", "Không thể xóa khách hàng")}
    
    return {"status": "error", "message": f"Unknown customers action: {action}"}

def handle_showtimes(action: str, data: dict) -> dict:
    
    if action == "get_showtimes_list":
        showtimes = db.get_showtimes_list()
        return {"status": "success", "data": showtimes}
    
    elif action == "add_showtime":
        movie_id = data.get("movie_id")
        screen_id = data.get("screen_id")
        show_date = data.get("show_date")
        show_time = data.get("show_time")
        price = data.get("price")
        
        if not all([movie_id, screen_id, show_date, show_time, price]):
            return {
                "status": "error",
                "message": "Thiếu thông tin: movie_id, screen_id, show_date, show_time, price"
            }
        
        try:
            movie_id = int(movie_id)
            screen_id = int(screen_id)
            price = float(price)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "Dữ liệu không hợp lệ"
            }
        
        result = db.add_showtime(
            movie_id=movie_id,
            screen_id=screen_id,
            show_date=show_date,
            show_time=show_time,
            price=price,
            created_by=data.get("created_by")
        )
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Tạo suất chiếu thành công",
                "data": {"showtime_id": result["showtime_id"]}
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    
    elif action == "update_showtime":
        showtime_id = data.get("showtime_id")
        movie_id = data.get("movie_id")
        screen_id = data.get("screen_id")
        show_date = data.get("show_date")
        show_time = data.get("show_time")
        price = data.get("price")
        
        if not all([showtime_id, movie_id, screen_id, show_date, show_time, price]):
            return {
                "status": "error",
                "message": "Thiếu thông tin: showtime_id, movie_id, screen_id, show_date, show_time, price"
            }
        
        try:
            showtime_id = int(showtime_id)
            movie_id = int(movie_id)
            screen_id = int(screen_id)
            price = float(price)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "Dữ liệu không hợp lệ"
            }
        
        result = db.update_showtime(
            showtime_id=showtime_id,
            movie_id=movie_id,
            screen_id=screen_id,
            show_date=show_date,
            show_time=show_time,
            price=price
        )
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Cập nhật suất chiếu thành công"
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    
    elif action == "delete_showtime":
        showtime_id = data.get("showtime_id")
        
        if not showtime_id:
            return {
                "status": "error",
                "message": "Thiếu showtime_id"
            }
        
        try:
            showtime_id = int(showtime_id)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "showtime_id không hợp lệ"
            }
        
        result = db.delete_showtime(showtime_id=showtime_id)
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Xóa suất chiếu thành công"
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    
    elif action == "get_showtimes_by_movie":
        movie_id = data.get("movie_id")
        
        if not movie_id:
            return {
                "status": "error",
                "message": "Thiếu movie_id"
            }
        
        showtimes = db.get_showtimes_by_movie(movie_id)
        return {"status": "success", "data": showtimes}
    
    elif action == "get_showtimes_by_filter":
        movie_title = data.get("movie_title", "")
        show_date = data.get("show_date", "")
        cinema_id = data.get("cinema_id")
        
        showtimes = db.get_showtimes_by_filter(
            movie_title=movie_title,
            show_date=show_date,
            cinema_id=cinema_id
        )
        return {"status": "success", "data": showtimes}
    
    elif action == "get_screens":
        cinema_id = data.get("cinema_id")
        movie_id = data.get("movie_id")
        show_date = data.get("show_date")
        show_time = data.get("show_time")
        
        if movie_id and show_date and show_time:
            screens = db.get_available_screens(movie_id, show_date, show_time)
        elif cinema_id:
            screens = db.get_all_screens(cinema_id)
        else:
            screens = db.get_all_screens()
        
        return {"status": "success", "data": screens}
    
    elif action == "get_showtime_tickets":
        showtime_id = data.get("showtime_id")
        
        if not showtime_id:
            return {
                "status": "error",
                "message": "Thiếu showtime_id"
            }
        
        try:
            showtime_id = int(showtime_id)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "showtime_id không hợp lệ"
            }
        
        tickets = db.get_showtime_tickets(showtime_id)
        return {"status": "success", "data": tickets}
    
    elif action == "get_movies_list":
        movies = db.get_all_movies_brief()
        return {"status": "success", "data": movies}
    
    elif action == "add_movie":
        title = data.get("title")
        description = data.get("description")
        duration = data.get("duration")
        release_date = data.get("release_date")
        director = data.get("director")
        cast = data.get("cast")
        rating = data.get("rating")
        status = data.get("status", "showing")
        
        if not all([title, duration, release_date]):
            return {
                "status": "error",
                "message": "Thiếu thông tin bắt buộc: title, duration, release_date"
            }
        
        try:
            duration = int(duration)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "Thời lượng phim không hợp lệ"
            }
        
        result = db.add_movie(
            title=title,
            description=description,
            duration=duration,
            release_date=release_date,
            director=director,
            cast=cast,
            rating=rating,
            status=status
        )
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Thêm phim mới thành công",
                "data": {"movie_id": result["movie_id"]}
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    
    elif action == "update_movie":
        movie_id = data.get("movie_id")
        title = data.get("title")
        description = data.get("description")
        duration = data.get("duration")
        release_date = data.get("release_date")
        director = data.get("director")
        cast = data.get("cast")
        rating = data.get("rating")
        status = data.get("status", "showing")
        
        if not all([movie_id, title, duration, release_date]):
            return {
                "status": "error",
                "message": "Thiếu thông tin bắt buộc: movie_id, title, duration, release_date"
            }
        
        try:
            movie_id = int(movie_id)
            duration = int(duration)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "movie_id hoặc duration không hợp lệ"
            }
        
        result = db.update_movie(
            movie_id=movie_id,
            title=title,
            description=description,
            duration=duration,
            release_date=release_date,
            director=director,
            cast=cast,
            rating=rating,
            status=status
        )
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Cập nhật phim thành công"
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    
    elif action == "delete_movie":
        movie_id = data.get("movie_id")
        
        if not movie_id:
            return {
                "status": "error",
                "message": "Thiếu movie_id"
            }
        
        try:
            movie_id = int(movie_id)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "movie_id không hợp lệ"
            }
        
        result = db.delete_movie(movie_id=movie_id)
        
        if result["success"]:
            return {
                "status": "success",
                "message": "Xóa phim thành công"
            }
        else:
            return {
                "status": "error",
                "message": result["error"]
            }
    
    return {"status": "error", "message": f"Unknown showtimes action: {action}"}


def handle_vehicles(action: str, data: dict) -> dict:
    """Xử lý các request liên quan đến vehicles."""
    
    if action == "add_vehicle":
        """Thêm xe mới"""
        license_plate = data.get("license_plate")
        vehicle_type = data.get("vehicle_type")
        seat_count = data.get("seat_count")
        note = data.get("note")
        
        if not all([license_plate, vehicle_type, seat_count]):
            missing = []
            if not license_plate: missing.append("license_plate")
            if not vehicle_type: missing.append("vehicle_type")
            if not seat_count: missing.append("seat_count")
            return {"status": "error", "message": f"Thiếu dữ liệu: {', '.join(missing)}"}
        
        try:
            seat_count = int(seat_count)
        except ValueError:
            return {"status": "error", "message": "Số ghế phải là số nguyên."}
        
        result = db.add_vehicle(license_plate, vehicle_type, seat_count, "available", None, note)
        
        if result.get("success"):
            return {
                "status": "success",
                "message": "✅ Thêm xe thành công!",
                "data": {"vehicle_id": result.get("vehicle_id")}
            }
        else:
            return {"status": "error", "message": result.get("error", "Không thể thêm xe.")}
    
    elif action == "update_vehicle":
        """Cập nhật thông tin xe"""
        vehicle_id = data.get("vehicle_id")
        license_plate = data.get("license_plate")
        vehicle_type = data.get("vehicle_type")
        seat_count = data.get("seat_count")
        status = data.get("status")
        note = data.get("note")
        
        if not all([vehicle_id, license_plate, vehicle_type, seat_count]):
            missing = []
            if not vehicle_id: missing.append("vehicle_id")
            if not license_plate: missing.append("license_plate")
            if not vehicle_type: missing.append("vehicle_type")
            if not seat_count: missing.append("seat_count")
            return {"status": "error", "message": f"Thiếu dữ liệu: {', '.join(missing)}"}
        
        try:
            vehicle_id = int(vehicle_id)
            seat_count = int(seat_count)
        except ValueError:
            return {"status": "error", "message": "vehicle_id và seat_count phải là số nguyên."}
        
        result = db.update_vehicle(vehicle_id, license_plate, vehicle_type, seat_count, note, status)
        
        if result.get("success"):
            return {
                "status": "success",
                "message": "✅ Cập nhật xe thành công!"
            }
        else:
            return {"status": "error", "message": result.get("error", "Không thể cập nhật xe.")}
    
    elif action == "delete_vehicle":
        """Xóa xe"""
        vehicle_id = data.get("vehicle_id")
        
        if not vehicle_id:
            return {"status": "error", "message": "Thiếu dữ liệu: vehicle_id"}
        
        try:
            vehicle_id = int(vehicle_id)
        except ValueError:
            return {"status": "error", "message": "vehicle_id phải là số nguyên."}
        
        result = db.delete_vehicle(vehicle_id)
        
        if result.get("success"):
            return {
                "status": "success",
                "message": "✅ Xóa xe thành công!"
            }
        else:
            return {"status": "error", "message": result.get("error", "Không thể xóa xe.")}
    
    elif action == "assign_vehicle":
        """Gán xe cho tuyến"""
        route_id = data.get("route_id")
        vehicle_id = data.get("vehicle_id")
        
        if not all([route_id, vehicle_id]):
            missing = []
            if not route_id: missing.append("route_id")
            if not vehicle_id: missing.append("vehicle_id")
            return {"status": "error", "message": f"Thiếu dữ liệu: {', '.join(missing)}"}
        
        try:
            route_id = int(route_id)
            vehicle_id = int(vehicle_id)
        except ValueError:
            return {"status": "error", "message": "route_id và vehicle_id phải là số nguyên."}
        
        result = db.assign_vehicle_to_route(route_id, vehicle_id)
        
        if result.get("success"):
            return {"status": "success", "message": "✅ Gán xe cho tuyến thành công!"}
        else:
            return {"status": "error", "message": result.get("error", "Không thể gán xe.")}
    
    elif action == "unassign_vehicle":
        """Gỡ xe khỏi tuyến"""
        vehicle_id = data.get("vehicle_id")
        
        if not vehicle_id:
            return {"status": "error", "message": "Thiếu dữ liệu: vehicle_id"}
        
        try:
            vehicle_id = int(vehicle_id)
        except ValueError:
            return {"status": "error", "message": "vehicle_id phải là số nguyên."}
        
        result = db.unassign_vehicle_from_route(vehicle_id)
        
        if result.get("success"):
            return {"status": "success", "message": "✅ Gỡ xe khỏi tuyến thành công!"}
        else:
            return {"status": "error", "message": result.get("error", "Không thể gỡ xe.")}
    
    elif action == "get_vehicles":
        """Lấy danh sách xe (có thể lọc theo tuyến)"""
        route_id = data.get("route_id")
        
        if route_id:
            try:
                route_id = int(route_id)
            except ValueError:
                return {"status": "error", "message": "route_id phải là số nguyên."}
        
        vehicles = db.get_all_vehicles(route_id)
        return {"status": "success", "data": vehicles}
    
    elif action == "get_vehicles_list":
        """Alias cho get_vehicles - lấy tất cả xe"""
        vehicles = db.get_all_vehicles()
        return {"status": "success", "data": vehicles}
    
    elif action == "get_vehicle_detail":
        """Lấy thông tin chi tiết một xe"""
        vehicle_id = data.get("vehicle_id")
        
        if not vehicle_id:
            return {"status": "error", "message": "Thiếu dữ liệu: vehicle_id"}
        
        try:
            vehicle_id = int(vehicle_id)
        except ValueError:
            return {"status": "error", "message": "vehicle_id phải là số nguyên."}
        
        vehicle = db.get_vehicle_by_id(vehicle_id)
        
        if vehicle:
            return {"status": "success", "data": vehicle}
        else:
            return {"status": "error", "message": "Không tìm thấy xe."}
    
    elif action == "get_vehicles_by_route":
        """Lấy danh sách xe theo tuyến"""
        route_id = data.get("route_id")
        
        if not route_id:
            return {"status": "error", "message": "Thiếu dữ liệu: route_id"}
        
        try:
            route_id = int(route_id)
        except ValueError:
            return {"status": "error", "message": "route_id phải là số nguyên."}
        
        vehicles = db.get_vehicles_by_route(route_id)
        return {"status": "success", "data": vehicles}
    
    elif action == "check_vehicle_availability":
        """Kiểm tra xe có khả dụng không"""
        vehicle_id = data.get("vehicle_id")
        trip_date = data.get("trip_date")
        departure_time = data.get("departure_time")
        
        if not all([vehicle_id, trip_date, departure_time]):
            missing = []
            if not vehicle_id: missing.append("vehicle_id")
            if not trip_date: missing.append("trip_date")
            if not departure_time: missing.append("departure_time")
            return {"status": "error", "message": f"Thiếu dữ liệu: {', '.join(missing)}"}
        
        try:
            vehicle_id = int(vehicle_id)
        except ValueError:
            return {"status": "error", "message": "vehicle_id phải là số nguyên."}
        
        is_available = db.check_vehicle_availability(vehicle_id, trip_date, departure_time)
        
        return {
            "status": "success",
            "data": {
                "is_available": is_available,
                "message": "Xe có sẵn" if is_available else "Xe đang bận"
            }
        }
    
    else:
        return {"status": "error", "message": f"Unknown vehicles action: {action}"}


def handle_cinema_tickets(action: str, data: dict, seat_lock_manager=None, broadcast_fn=None) -> dict:
    """Xử lý các request liên quan đến vé xem phim"""
    
    if action == "book_cinema_ticket":
        print(f"\n{'='*60}")
        print(f"[HANDLER] 🎬 book_cinema_ticket")
        print(f"[HANDLER] Data: {data}")
        print(f"{'='*60}\n")
        
        showtime_id = data.get("showtime_id")
        seats = data.get("seat_number")
        payment_method = data.get("payment_method", "cash")
        customer_id = data.get("customer_id")
        
        if not showtime_id or not seats:
            return {"status": "error", "message": "Thiếu showtime_id hoặc seat_number"}
        
        if isinstance(seats, str):
            seats = [seats]
        elif not isinstance(seats, list):
            seats = [str(seats)]
        
        booked, failed = [], []
        
        for seat in seats:
            result = db.book_cinema_ticket(
                showtime_id=showtime_id,
                customer_id=customer_id,
                seat_number=seat,
                payment_method=payment_method
            )
            
            if result["success"]:
                ticket_id = result["ticket_id"]
                booked.append(ticket_id)
                print(f"[HANDLER] ✅ Booked ticket_id: {ticket_id} (seat {seat})")
            else:
                error_msg = result.get("error", "Unknown error")
                failed.append(f"Ghế {seat}: {error_msg}")
                print(f"[HANDLER] ❌ Failed to book seat {seat}: {error_msg}")
        
        if booked and not failed:
            return {
                "status": "success",
                "message": "✅ Đặt vé thành công!",
                "data": {"ticket_ids": booked}
            }
        elif booked and failed:
            return {
                "status": "warning",
                "message": f"Đặt được {len(booked)}/{len(seats)} ghế.",
                "data": {"ticket_ids": booked, "failed": failed}
            }
        else:
            return {
                "status": "error",
                "message": "Tất cả ghế đặt thất bại.",
                "data": {"failed": failed}
            }
    
    elif action == "confirm_ticket_payment":
        ticket_id = data.get("ticket_id")
        payment_method = data.get("payment_method", "cash")
        
        if not ticket_id:
            return {"status": "error", "message": "Thiếu ticket_id"}
        
        try:
            ticket_id = int(ticket_id)
        except (ValueError, TypeError):
            return {"status": "error", "message": "ticket_id không hợp lệ"}
        
        try:
            result = db.confirm_ticket_payment(ticket_id, payment_method)
            
            if result.get("success"):
                return {
                    "status": "success",
                    "message": result.get("message", "Đã xác nhận thanh toán")
                }
            return {
                "status": "error",
                "message": result.get("error", "Không thể xác nhận thanh toán")
            }
        except Exception as e:
            print(f"[HANDLER] ❌ confirm_ticket_payment error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "get_showtime_tickets":
        showtime_id = data.get("showtime_id")
        
        if not showtime_id:
            return {"status": "error", "message": "Thiếu showtime_id"}
        
        try:
            showtime_id = int(showtime_id)
        except (ValueError, TypeError):
            return {"status": "error", "message": "showtime_id không hợp lệ"}
        
        try:
            tickets = db.get_booked_seats_for_showtime(showtime_id)
            return {"status": "success", "data": tickets}
        except Exception as e:
            print(f"[HANDLER] ❌ get_showtime_tickets error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "cancel_cinema_ticket":
        ticket_id = data.get("ticket_id")
        
        if not ticket_id:
            return {"status": "error", "message": "Thiếu ticket_id"}
        
        try:
            result = db.cancel_cinema_ticket(ticket_id)
            
            if result["success"]:
                return {
                    "status": "success",
                    "message": result.get("message", "Đã hủy vé")
                }
            return {
                "status": "error",
                "message": result.get("error", "Không thể hủy vé")
            }
        except Exception as e:
            print(f"[HANDLER] ❌ cancel_cinema_ticket error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "get_available_seats_cinema":
        showtime_id = data.get("showtime_id")
        
        if not showtime_id:
            return {"status": "error", "message": "Thiếu showtime_id"}
        
        try:
            seats = db.get_available_seats_for_showtime(showtime_id)
            return {"status": "success", "data": seats}
        except Exception as e:
            print(f"[HANDLER] ❌ get_available_seats_cinema error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    return {"status": "error", "message": f"Unknown cinema tickets action: {action}"}


def handle_concessions(action: str, data: dict) -> dict:
    """Xử lý các request liên quan đến concessions (bắp nước, đồ ăn)"""
    
    if action == "get_concessions":
        """Lấy danh sách tất cả concessions"""
        try:
            concessions = db.get_all_concessions()
            return {"status": "success", "data": concessions}
        except Exception as e:
            print(f"[HANDLER] ❌ get_concessions error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "get_concession_by_id":
        """Lấy thông tin chi tiết một concession"""
        concession_id = data.get("concession_id")
        
        if not concession_id:
            return {"status": "error", "message": "Thiếu concession_id"}
        
        try:
            concession = db.get_concession_by_id(concession_id)
            
            if concession:
                return {"status": "success", "data": concession}
            return {"status": "error", "message": "Không tìm thấy concession"}
        except Exception as e:
            print(f"[HANDLER] ❌ get_concession_by_id error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "add_concession":
        """Thêm concession mới"""
        name = data.get("name", "").strip()
        description = data.get("description", "").strip()
        price = data.get("price", 0)
        category = data.get("category", "").strip()
        stock_quantity = data.get("stock_quantity", 0)
        
        if not name or not price:
            return {"status": "error", "message": "Thiếu thông tin: name, price"}
        
        try:
            price = float(price)
            stock_quantity = int(stock_quantity)
        except (ValueError, TypeError):
            return {"status": "error", "message": "Giá hoặc số lượng không hợp lệ"}
        
        try:
            result = db.add_concession(
                name=name,
                description=description,
                price=price,
                category=category,
                stock_quantity=stock_quantity
            )
            
            if result.get("success"):
                return {
                    "status": "success",
                    "message": "✅ Thêm concession thành công!",
                    "data": {"concession_id": result.get("concession_id")}
                }
            return {"status": "error", "message": result.get("error", "Không thể thêm")}
        except Exception as e:
            print(f"[HANDLER] ❌ add_concession error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "update_concession":
        """Cập nhật concession"""
        concession_id = data.get("concession_id")
        name = data.get("name", "").strip()
        description = data.get("description", "").strip()
        price = data.get("price")
        category = data.get("category", "").strip()
        stock_quantity = data.get("stock_quantity")
        status = data.get("status")
        
        if not concession_id or not name:
            return {"status": "error", "message": "Thiếu thông tin: concession_id, name"}
        
        try:
            concession_id = int(concession_id)
            if price:
                price = float(price)
            if stock_quantity is not None:
                stock_quantity = int(stock_quantity)
        except (ValueError, TypeError):
            return {"status": "error", "message": "Dữ liệu không hợp lệ"}
        
        try:
            result = db.update_concession(
                concession_id=concession_id,
                name=name,
                description=description,
                price=price,
                category=category,
                stock_quantity=stock_quantity,
                status=status
            )
            
            if result.get("success"):
                return {
                    "status": "success",
                    "message": "✅ Cập nhật concession thành công!"
                }
            return {"status": "error", "message": result.get("error", "Không thể cập nhật")}
        except Exception as e:
            print(f"[HANDLER] ❌ update_concession error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "delete_concession":
        """Xóa concession"""
        concession_id = data.get("concession_id")
        
        if not concession_id:
            return {"status": "error", "message": "Thiếu concession_id"}
        
        try:
            concession_id = int(concession_id)
        except (ValueError, TypeError):
            return {"status": "error", "message": "concession_id không hợp lệ"}
        
        try:
            result = db.delete_concession(concession_id)
            
            if result.get("success"):
                return {
                    "status": "success",
                    "message": "✅ Xóa concession thành công!"
                }
            return {"status": "error", "message": result.get("error", "Không thể xóa")}
        except Exception as e:
            print(f"[HANDLER] ❌ delete_concession error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "order_concessions":
        """Đặt các concessions (bắp nước, đồ ăn)"""
        ticket_id = data.get("ticket_id")
        items = data.get("items", [])  # [{concession_id, quantity}]
        
        if not ticket_id:
            return {"status": "error", "message": "Thiếu ticket_id"}
        
        if not items:
            return {"status": "error", "message": "Chưa chọn đồ ăn"}
        
        try:
            ticket_id = int(ticket_id)
        except (ValueError, TypeError):
            return {"status": "error", "message": "ticket_id không hợp lệ"}
        
        try:
            ordered, failed = [], []
            
            for item in items:
                concession_id = item.get("concession_id")
                quantity = item.get("quantity", 0)
                
                if not concession_id or quantity <= 0:
                    continue
                
                try:
                    concession_id = int(concession_id)
                    quantity = int(quantity)
                    
                    result = db.add_concession_order(
                        ticket_id=ticket_id,
                        concession_id=concession_id,
                        quantity=quantity
                    )
                    
                    if result.get("success"):
                        ordered.append({
                            "concession_id": concession_id,
                            "quantity": quantity,
                            "order_id": result.get("order_id")
                        })
                    else:
                        failed.append(f"Concession {concession_id}: {result.get('error')}")
                except Exception as e:
                    failed.append(f"Concession {concession_id}: {str(e)}")
            
            if ordered and not failed:
                return {
                    "status": "success",
                    "message": f"✅ Đặt {len(ordered)} mặt hàng thành công!",
                    "data": {"orders": ordered}
                }
            elif ordered and failed:
                return {
                    "status": "warning",
                    "message": f"Đặt được {len(ordered)}/{len(items)} mặt hàng",
                    "data": {"orders": ordered, "failed": failed}
                }
            else:
                return {
                    "status": "error",
                    "message": "Không thể đặt đồ ăn",
                    "data": {"failed": failed}
                }
        except Exception as e:
            print(f"[HANDLER] ❌ order_concessions error: {e}")
            import traceback
            traceback.print_exc()
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "get_ticket_orders":
        """Lấy danh sách đồ ăn của một vé"""
        ticket_id = data.get("ticket_id")
        
        if not ticket_id:
            return {"status": "error", "message": "Thiếu ticket_id"}
        
        try:
            ticket_id = int(ticket_id)
        except (ValueError, TypeError):
            return {"status": "error", "message": "ticket_id không hợp lệ"}
        
        try:
            orders = db.get_concession_orders_by_ticket(ticket_id)
            return {"status": "success", "data": orders}
        except Exception as e:
            print(f"[HANDLER] ❌ get_ticket_orders error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    elif action == "update_stock":
        """Cập nhật số lượng stock"""
        concession_id = data.get("concession_id")
        new_quantity = data.get("new_quantity")
        
        if not concession_id or new_quantity is None:
            return {"status": "error", "message": "Thiếu concession_id hoặc new_quantity"}
        
        try:
            concession_id = int(concession_id)
            new_quantity = int(new_quantity)
        except (ValueError, TypeError):
            return {"status": "error", "message": "Dữ liệu không hợp lệ"}
        
        try:
            result = db.update_concession_stock(concession_id, new_quantity)
            
            if result.get("success"):
                return {
                    "status": "success",
                    "message": "✅ Cập nhật stock thành công!"
                }
            return {"status": "error", "message": result.get("error", "Không thể cập nhật")}
        except Exception as e:
            print(f"[HANDLER] ❌ update_stock error: {e}")
            return {"status": "error", "message": f"Lỗi: {str(e)}"}
    
    return {"status": "error", "message": f"Unknown concessions action: {action}"}

def handle_statistics(action: str, data: Dict) -> Dict:
    """Xử lý các request liên quan đến thống kê"""
    try:
        if action == "get_statistics":
            stats = db.get_system_statistics()
            
            if stats:
                return {
                    "status": "success",
                    "data": stats
                }
            else:
                return {
                    "status": "error",
                    "message": "Không thể lấy thống kê"
                }
        
        return {
            "status": "error",
            "message": f"Action không hợp lệ: {action}"
        }
        
    except Exception as e:
        print(f"❌ Lỗi handle_statistics: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": f"Lỗi hệ thống: {str(e)}"
        }