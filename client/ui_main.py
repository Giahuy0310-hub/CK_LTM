import os
import sys
import time
import datetime
from tkinter import messagebox
import customtkinter as ctk
from utils import normalize_movie_keys  
import threading
from collections import defaultdict
from network import remove_listener, send_request
from customer_management import integrate_customer_module
from employee_management import integrate_employee_module
from statistics import integrate_statistics_sidebar
from home_booking_ui import HomeBookingModule
from manage_showtimes_ui import ManageShowtimesModule
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

class CinemaClientApp(ctk.CTk):
    def __init__(self, user_data=None):
        super().__init__()

        # Khởi tạo biến trạng thái
        self.is_closing = False
        self._after_ids = []
        self._is_destroyed = False
        self.current_user = user_data
        
        # Cache system
        self.cache = {}
        self.cache_ttl = {} 

        # Cấu hình window
        self.title("🎬 Ứng dụng Đặt Vé Xem Phim")
        self.geometry("1100x680")
        self.minsize(950, 600)
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        # Biến trạng thái đặt vé
        self.current_movie = None
        self.selected_movie = None
        self.selected_showtime = None
        self.selected_seats = set()
        self.seat_buttons = []
        self.active_button = None

        # Protocol handlers
        self.protocol("WM_DELETE_WINDOW", self.safe_exit)

        # Xây dựng UI
        self.create_sidebar()
        self.create_content()
        
        # Hiển thị trang mặc định
        self.show_home()

        if self.current_user:
            self.show_welcome_message()

    def get_cached_data(self, cache_key):
        """Lấy dữ liệu từ cache nếu còn hiệu lực"""
        if cache_key in self.cache:
            expiry = self.cache_ttl.get(cache_key, 0)
            if time.time() < expiry:
                print(f"[Cache] ✅ Hit '{cache_key}'")
                return self.cache[cache_key], True
            else:
                self.invalidate_cache(cache_key)
        print(f"[Cache] ❌ Miss '{cache_key}'")
        return None, False

    def set_cached_data(self, cache_key, data, ttl=300):
        """Lưu dữ liệu vào cache"""
        self.cache[cache_key] = data
        self.cache_ttl[cache_key] = time.time() + ttl
        print(f"[Cache] 💾 Saved '{cache_key}' (TTL: {ttl}s)")

    def invalidate_cache(self, cache_key=None):
        """Xóa cache"""
        if cache_key:
            self.cache.pop(cache_key, None)
            self.cache_ttl.pop(cache_key, None)
            print(f"[Cache] 🗑️ Cleared '{cache_key}'")
        else:
            self.cache.clear()
            self.cache_ttl.clear()
            print("[Cache] 🗑️ Cleared all")

    def safe_after(self, ms, func, *args):
        """Wrapper an toàn cho after()"""
        if self._is_destroyed or self.is_closing:
            return None
            
        def wrapped_func():
            if not self._is_destroyed and not self.is_closing:
                try:
                    func(*args)
                except Exception as e:
                    print(f"[After Error] {e}")
        
        try:
            after_id = self.after(ms, wrapped_func)
            self._after_ids.append(after_id)
            return after_id
        except:
            return None

    def destroy(self):
        """Override destroy để cleanup an toàn"""
        self._is_destroyed = True
        
        # Hủy tất cả scheduled callbacks
        for after_id in self._after_ids:
            try:
                self.after_cancel(after_id)
            except:
                pass
        self._after_ids.clear()
        
        try:
            super().destroy()
        except:
            pass

    def show_welcome_message(self):
        """Hiển thị thông báo chào mừng"""
        if self.current_user:
            welcome_text = f"🎉 Chào mừng {self.current_user['name']}!"
            messagebox.showinfo("Đăng nhập thành công", welcome_text)

    def create_sidebar(self):
        """Tạo sidebar menu"""
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color="#f8fafc")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo section
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.pack(pady=20)
        
        ctk.CTkLabel(
            logo_frame, 
            text="🎬",
            font=("Segoe UI", 40)
        ).pack()
        
        ctk.CTkLabel(
            logo_frame,
            text="CinemaEasy",
            font=("Segoe UI", 20, "bold"), 
            text_color="#3b82f6"
        ).pack()

        ctk.CTkLabel(
            logo_frame,
            text="Your Movie, Made Easy",
            font=("Segoe UI", 9), 
            text_color="#64748b"
        ).pack(pady=(2, 0))

        # User card
        if self.current_user:
            user_card = ctk.CTkFrame(self.sidebar, fg_color="white", corner_radius=12, 
                                    border_width=2, border_color="#3b82f6")
            user_card.pack(pady=10, padx=15, fill="x")

            avatar_text = "👤" if self.current_user.get('user_type') == 'customer' else "👔"
            avatar_label = ctk.CTkLabel(
                user_card,
                text=avatar_text,
                font=("Segoe UI", 32)
            )
            avatar_label.pack(pady=(12, 5))

            ctk.CTkLabel(
                user_card,
                text=self.current_user['name'],
                font=("Segoe UI", 13, "bold"),
                text_color="#1e293b",
                wraplength=200
            ).pack(pady=(0, 3))
            
            role_text = "Khách hàng" if self.current_user.get('user_type') == 'customer' else "Nhân viên"
            ctk.CTkLabel(
                user_card,
                text=role_text,
                font=("Segoe UI", 10),
                text_color="#64748b"
            ).pack(pady=(0, 12))

        # Menu items
        menu_frame = ctk.CTkScrollableFrame(
            self.sidebar, 
            fg_color="transparent",
            scrollbar_button_color="#cbd5e1",
            scrollbar_button_hover_color="#94a3b8"
        )
        menu_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.menu_buttons = []
        menu_items = self.get_menu_items()
        
        # ✅ HELPER FUNCTION ĐỂ TẠO BUTTON
        def create_menu_button(text, command):
            btn = ctk.CTkButton(
                menu_frame,
                text=text,
                command=None,
                height=45,
                corner_radius=10,
                fg_color="transparent",
                hover_color="#e0f2fe",
                text_color="#334155",
                font=("Segoe UI", 13),
                anchor="w",
                border_width=0
            )
            btn.pack(pady=3, padx=5, fill="x")
            btn.configure(command=lambda: self.on_menu_click(command, btn))
            return btn
        
        for text, cmd in menu_items:
            btn = create_menu_button(text, cmd)
            self.menu_buttons.append(btn)

        # Bottom buttons
        bottom_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom_frame.pack(side="bottom", fill="x", padx=15, pady=15)

        if self.current_user:
            ctk.CTkButton(
                bottom_frame,
                text="🚪 Đăng xuất",
                command=self.logout,
                height=42,
                corner_radius=10,
                fg_color="#ef4444",
                hover_color="#dc2626",
                font=("Segoe UI", 13, "bold"),
                text_color="white"
            ).pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            bottom_frame,
            text="❌ Thoát",
            command=self.safe_exit,
            height=42,
            corner_radius=10,
            fg_color="#64748b",
            hover_color="#475569",
            font=("Segoe UI", 13, "bold"),
            text_color="white"
        ).pack(fill="x")
    
    def get_menu_items(self):
        """Lấy danh sách menu items dựa trên loại user"""
        if not self.current_user:
            return [
                ("🏠 Trang chủ", self.show_home),
                ("🎬 Phim đang chiếu", self.show_movies),
            ]

        user_type = self.current_user.get("user_type")
        role_name = self.current_user.get("role_name", "").lower()

        if user_type == "customer":
            return [
                ("🏠 Trang chủ", self.show_home),
                ("🎫 Vé của tôi", self.show_my_tickets),
                ("🎬 Phim đang chiếu", self.show_movies),
                ("👤 Hồ sơ", self.show_profile),
            ]

        if user_type == "employee":
            items = [
                ("🏠 Trang chủ", self.show_home),
                ("🎬 Phim đang chiếu", self.show_movies),
            ]
            
            if "quản lý" in role_name or "admin" in role_name:
                items.extend([
                    ("🎞️ Quản lý suất chiếu", self.show_manage_showtimes),
                    ("🎥 Quản lý phim", self.show_manage_movies),
                    ("👥 Khách hàng", self.show_customers),
                    ("👔 Nhân viên", self.show_create_employee_ui),
                    ("📊 Thống kê", self.show_statistics),
                ])
            else:
                items.append(("👥 Khách hàng", self.show_customers))
            
            items.append(("👤 Hồ sơ", self.show_profile))
            
            return items

        return [
            ("🏠 Trang chủ", self.show_home),
            ("🎬 Phim đang chiếu", self.show_movies),
        ]

    def on_menu_click(self, command, button):
        """Xử lý click menu item"""
        try:
            # Reset tất cả buttons
            for btn in self.menu_buttons:
                if isinstance(btn, ctk.CTkButton):
                    try:
                        btn.configure(fg_color="transparent", text_color="#334155")
                    except:
                        pass
            
            # Highlight button được chọn
            if button and isinstance(button, ctk.CTkButton):
                try:
                    button.configure(fg_color="#3b82f6", text_color="white")
                except:
                    pass
            
            # Reset seat selection và clear content
            self.reset_seat_selection()
            self.clear_content()
            
            # Thực thi command
            command()
        except Exception as e:
            print(f"[Menu Error] {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Lỗi", f"Không thể mở chức năng: {e}")

    def create_content(self):
        """Tạo vùng nội dung chính"""
        self.content = ctk.CTkFrame(self, fg_color="#f5f6fa")
        self.content.pack(side="left", fill="both", expand=True, padx=20, pady=20)

    def clear_content(self):
        """Xóa nội dung hiện tại"""
        for widget in self.content.winfo_children():
            widget.destroy()

    def reset_seat_selection(self):
        """Reset lựa chọn ghế"""
        try:
            from ui_tickets import cleanup_seat_selection
            cleanup_seat_selection(self)
        except ImportError:
            pass
        except Exception as e:
            print(f"[ResetSeat] ⚠️ {e}")

        # ✅ KIỂM TRA AN TOÀN
        for btn in list(getattr(self, "seat_buttons", [])):
            if isinstance(btn, ctk.CTkButton):
                try:
                    if btn.winfo_exists():
                        btn.configure(fg_color="#2196F3", state="normal")
                except:
                    pass

        # Reset các biến state
        self.selected_seats.clear()
        self.seat_buttons.clear()
        self.current_movie = None
        self.selected_movie = None
        self.selected_showtime = None


    def show_home(self):
        try:
            module = HomeBookingModule(self, self.send_request)
            self.booking_module = module
            module.show()
        except Exception as e:
            print(f"[Home Error] {e}")
            self._show_fallback_ui("🏠 Trang chủ")

    def show_movies(self):
        self.clear_content()
        
        main_container = ctk.CTkFrame(self.content, fg_color="#F5F7FA", corner_radius=0)
        main_container.pack(fill="both", expand=True)
        
        header_frame = ctk.CTkFrame(main_container, fg_color="white", corner_radius=0, height=100)
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)
        
        header_content = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_content.pack(expand=True, padx=40)
        
        header_top = ctk.CTkFrame(header_content, fg_color="transparent")
        header_top.pack(fill="x", pady=10)
        
        ctk.CTkLabel(
            header_top,
            text="🎬 PHIM ĐANG CHIẾU",
            font=("Segoe UI", 28, "bold"),
            text_color="#1A1A1A"
        ).pack(side="left", fill="x", expand=True)
        
        ctk.CTkButton(
            header_top,
            text="🔄 Làm mới",
            command=self.show_movies,
            width=100,
            height=40,
            fg_color="#17a2b8",
            hover_color="#138496",
            font=("Segoe UI", 12, "bold"),
            text_color="white"
        ).pack(side="right")
        
        loading = ctk.CTkLabel(
            main_container,
            text="⏳ Đang tải danh sách phim...",
            font=("Segoe UI", 16),
            text_color="#FF9800"
        )
        loading.pack(pady=50, expand=True)
        
        def load_and_display():
            try:
                response = self.send_request({"action": "get_movies_list"})
                
                if response and response.get("status") == "success":
                    movies = [m for m in response.get("data", []) if m.get("status") == "showing"]
                    self.after(0, lambda: self._display_movies_grid(main_container, movies, loading))
                else:
                    error_msg = response.get("message", "Không thể tải danh sách phim") if response else "Lỗi kết nối"
                    self.after(0, lambda: self._show_error(loading, error_msg))
            except Exception as e:
                self.after(0, lambda: self._show_error(loading, str(e)))
        
        threading.Thread(target=load_and_display, daemon=True).start()

    def _display_movies_grid(self, parent, movies, loading_label):
        try:
            loading_label.pack_forget()
        except:
            pass
        
        if not movies:
            empty_frame = ctk.CTkFrame(parent, fg_color="transparent")
            empty_frame.pack(fill="both", expand=True)
            
            ctk.CTkLabel(
                empty_frame,
                text="🎬",
                font=("Segoe UI", 80),
                text_color="#BDBDBD"
            ).pack(pady=(50, 20))
            
            ctk.CTkLabel(
                empty_frame,
                text="Chưa có phim nào đang chiếu",
                font=("Segoe UI", 20, "bold"),
                text_color="#1A1A1A"
            ).pack()
            
            ctk.CTkLabel(
                empty_frame,
                text="Vui lòng quay lại sau",
                font=("Segoe UI", 14),
                text_color="#666666"
            ).pack(pady=10)
            
            return
        
        scroll_frame = ctk.CTkScrollableFrame(
            parent,
            fg_color="transparent",
            scrollbar_button_color="#cbd5e1",
            scrollbar_button_hover_color="#94a3b8"
        )
        scroll_frame.pack(fill="both", expand=True, padx=40, pady=20)
        
        stats_frame = ctk.CTkFrame(scroll_frame, fg_color="white", corner_radius=15,
                                border_width=2, border_color="#E0E0E0")
        stats_frame.pack(fill="x", pady=(0, 20))
        
        stats_content = ctk.CTkFrame(stats_frame, fg_color="transparent")
        stats_content.pack(padx=30, pady=20)
        
        stats_row = ctk.CTkFrame(stats_content, fg_color="transparent")
        stats_row.pack()
        
        stat_items = [
            ("🎬 Tổng phim", len(movies), "#2196F3"),
            ("⭐ Được xem", len([m for m in movies if m.get('views', 0) > 100 or m.get('rating_score', 0) >= 7]), "#FF9800"),
            ("🔥 Hot phim", len([m for m in movies if m.get('is_featured') or m.get('is_hot')]), "#F44336")
        ]
        
        for label, count, color in stat_items:
            stat_box = ctk.CTkFrame(stats_row, fg_color=color, corner_radius=10)
            stat_box.pack(side="left", padx=10)
            
            ctk.CTkLabel(
                stat_box,
                text=str(count),
                font=("Segoe UI", 32, "bold"),
                text_color="white"
            ).pack(padx=30, pady=(15, 5))
            
            ctk.CTkLabel(
                stat_box,
                text=label,
                font=("Segoe UI", 13),
                text_color="white"
            ).pack(padx=30, pady=(0, 15))
        
        grid_container = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        grid_container.pack(fill="both", expand=True, pady=20)
        
        movies_per_row = 3
        row_frame = None
        
        for idx, movie in enumerate(movies):
            if idx % movies_per_row == 0:
                row_frame = ctk.CTkFrame(grid_container, fg_color="transparent")
                row_frame.pack(fill="x", pady=10)
            
            self._create_movie_card(row_frame, movie)

    def _create_movie_card(self, parent, movie):
        card = ctk.CTkFrame(parent, fg_color="#FFFFFF", corner_radius=15, 
                        border_width=2, border_color="#E0E0E0")
        card.pack(side="left", fill="both", expand=True, padx=10)
        
        poster_frame = ctk.CTkFrame(card, fg_color="#E0E0E0", corner_radius=12)
        poster_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            poster_frame,
            text="🎥",
            font=("Segoe UI", 60),
            text_color="#BDBDBD"
        ).pack(pady=30)
        
        ctk.CTkLabel(
            card,
            text=movie.get('title', 'N/A'),
            font=("Segoe UI", 16, "bold"),
            text_color="#1A1A1A",
            wraplength=200
        ).pack(padx=10, pady=(0, 5))
        
        genre = movie.get('genre', 'N/A')
        ctk.CTkLabel(
            card,
            text=f"📁 {genre}",
            font=("Segoe UI", 11),
            text_color="#666666"
        ).pack(padx=10, pady=(0, 5))
        
        info_row = ctk.CTkFrame(card, fg_color="transparent")
        info_row.pack(fill="x", padx=10, pady=(0, 10))
        
        ctk.CTkLabel(
            card,
            text=f"📽️ {movie.get('rating', 'N/A')}",
            font=("Segoe UI", 11),
            text_color="#666666"
        ).pack(padx=10, pady=(0, 5))
        
        release_date = movie.get('release_date', 'N/A')
        ctk.CTkLabel(
            info_row,
            text=f"📅 {release_date}",
            font=("Segoe UI", 11),
            text_color="#666666"
        ).pack(side="left")
        
        duration = movie.get('duration', 'N/A')
        ctk.CTkLabel(
            card,
            text=f"⏱️ {duration} phút",
            font=("Segoe UI", 11),
            text_color="#666666"
        ).pack(padx=10, pady=(0, 10))
        
        description = movie.get('description', '')
        if description:
            desc_text = description[:80] + "..." if len(description) > 80 else description
            ctk.CTkLabel(
                card,
                text=desc_text,
                font=("Segoe UI", 10),
                text_color="#999999",
                wraplength=180,
                justify="left"
            ).pack(padx=10, pady=(0, 10))
        
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        ctk.CTkButton(
            btn_frame,
            text="🎫 Đặt vé",
            font=("Segoe UI", 12, "bold"),
            fg_color="#2196F3",
            hover_color="#1976D2",
            text_color="white",
            height=35,
            corner_radius=8,
            command=lambda m=movie: self._book_movie(m)
        ).pack(fill="x")

    def _book_movie(self, movie):
        try:
            self.selected_movie = movie
            
            # ✅ Tạo HomeBookingModule với callback quay lại
            booking_module = HomeBookingModule(self, self.send_request)
            booking_module.selected_movie = movie
            self.booking_module = booking_module
            
            # ✅ Đặt callback để quay về trang "Phim đang chiếu"
            booking_module.back_callback = self.show_movies  # ← Thêm dòng này
            
            self.clear_content()
            
            # Breadcrumb
            breadcrumb = ctk.CTkFrame(self.content, fg_color="transparent")
            breadcrumb.pack(fill="x", pady=(0, 10), padx=40)
            
            ctk.CTkLabel(
                breadcrumb,
                text="🎬 Phim đang chiếu",
                font=("Segoe UI", 11),
                text_color="#666"
            ).pack(side="left")
            
            ctk.CTkLabel(
                breadcrumb,
                text=" → ",
                font=("Segoe UI", 11),
                text_color="#999"
            ).pack(side="left")
            
            ctk.CTkLabel(
                breadcrumb,
                text=f"{movie.get('title', 'N/A')}",
                font=("Segoe UI", 11, "bold"),
                text_color="#2196F3"
            ).pack(side="left")
            
            ctk.CTkLabel(
                breadcrumb,
                text=" → ",
                font=("Segoe UI", 11),
                text_color="#999"
            ).pack(side="left")
            
            ctk.CTkLabel(
                breadcrumb,
                text="Chọn suất chiếu",
                font=("Segoe UI", 11),
                text_color="#666"
            ).pack(side="left")
            
            # Hiển thị suất chiếu
            booking_module._show_showtimes()
            
        except Exception as e:
            print(f"❌ Lỗi: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Lỗi", f"Không thể bắt đầu đặt vé: {e}")


    def show_manage_showtimes(self):
        """Hiển thị quản lý suất chiếu"""
        try:
            self.manage_showtimes_module = ManageShowtimesModule(
                parent_frame=self,
                send_request_callback=self.send_request,
                show_movies_ui_callback=self.show_movies
            )
            self.manage_showtimes_module.show()
        except Exception as e:
            print(f"❌ Lỗi quản lý suất chiếu: {e}")
            self._show_fallback_ui("🎞️ Quản lý suất chiếu")

    def show_manage_movies(self):
        from ui_manage_movies import show_manage_movies_ui
        show_manage_movies_ui(self)

    def show_customers(self):
        """Hiển thị quản lý khách hàng"""
        try:
            cached_customers, is_cached = self.get_cached_data('customers')
            
            if is_cached:
                integrate_customer_module(self.content, self.send_request, 
                                        cached_data=cached_customers)
            else:
                loading = ctk.CTkLabel(
                    self.content,
                    text="⏳ Đang tải danh sách khách hàng...",
                    font=("Segoe UI", 16)
                )
                loading.pack(expand=True)
                
                def load_customers():
                    try:
                        response = self.send_request({"action": "get_customers"})
                        if response and response.get("status") == "success":
                            customers_data = response.get("data", [])
                            self.set_cached_data('customers', customers_data)
                            
                            self.after(0, lambda: loading.destroy())
                            self.after(0, lambda: integrate_customer_module(
                                self.content, self.send_request, cached_data=customers_data
                            ))
                        else:
                            self.after(0, lambda: self._show_error(loading, "Không thể tải khách hàng"))
                    except Exception as e:
                        self.after(0, lambda: self._show_error(loading, str(e)))
                
                threading.Thread(target=load_customers, daemon=True).start()
                
        except Exception as e:
            print(f"[Customers Error] {e}")
            self._show_fallback_ui("👥 Quản lý khách hàng")

    def show_create_employee_ui(self):
        """Hiển thị quản lý nhân viên"""
        try:
            integrate_employee_module(self.content, self.send_request)
        except Exception as e:
            print(f"[Employee Error] {e}")
            self._show_fallback_ui("👔 Quản lý nhân viên")

    def show_statistics(self):
        """Hiển thị thống kê"""
        try:
            integrate_statistics_sidebar(self.content, self.send_request)
        except Exception as e:
            print(f"[Statistics Error] {e}")
            self._show_fallback_ui("📊 Thống kê")

    def show_profile(self):
        """Hiển thị trang hồ sơ user"""
        self.clear_content()
        
        if not self.current_user:
            messagebox.showerror("Lỗi", "❌ Bạn chưa đăng nhập!")
            return
        
        user = self.current_user
        user_type = user.get('user_type', 'unknown')
        
        main_container = ctk.CTkFrame(self.content, fg_color="#F5F7FA", corner_radius=0)
        main_container.pack(fill="both", expand=True)
        
        scroll_frame = ctk.CTkScrollableFrame(main_container, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # --- Header Card ---
        header_card = ctk.CTkFrame(
            scroll_frame,
            fg_color="white",
            corner_radius=20,
            border_width=2,
            border_color="#E0E0E0"
        )
        header_card.pack(fill="x", pady=(0, 25))
        
        header_content = ctk.CTkFrame(header_card, fg_color="transparent")
        header_content.pack(padx=30, pady=25)
        
        # Avatar + Title
        title_frame = ctk.CTkFrame(header_content, fg_color="transparent")
        title_frame.pack(fill="x")
        
        avatar_icon = "👤" if user_type == "customer" else "👔"
        ctk.CTkLabel(
            title_frame,
            text=avatar_icon,
            font=("Segoe UI", 60)
        ).pack(side="left", padx=(0, 20))
        
        title_text = ctk.CTkFrame(title_frame, fg_color="transparent")
        title_text.pack(side="left", fill="x", expand=True)
        
        ctk.CTkLabel(
            title_text,
            text=f"👤 Hồ sơ {user.get('name', 'N/A')}",
            font=("Segoe UI", 28, "bold"),
            text_color="#1A1A1A"
        ).pack(anchor="w")
        
        role_text = "Khách hàng" if user_type == "customer" else "Nhân viên"
        ctk.CTkLabel(
            title_text,
            text=f"Loại tài khoản: {role_text}",
            font=("Segoe UI", 13),
            text_color="#666666"
        ).pack(anchor="w", pady=(5, 0))
        
        # --- Thông tin cá nhân ---
        info_card = ctk.CTkFrame(
            scroll_frame,
            fg_color="white",
            corner_radius=20,
            border_width=2,
            border_color="#E0E0E0"
        )
        info_card.pack(fill="x", pady=(0, 25))
        
        info_header = ctk.CTkFrame(info_card, fg_color="#F8F9FA", corner_radius=18)
        info_header.pack(fill="x", padx=2, pady=2)
        ctk.CTkLabel(
            info_header,
            text="📋 Thông tin cá nhân",
            font=("Segoe UI", 18, "bold"),
            text_color="#1A1A1A"
        ).pack(pady=15)
        
        info_content = ctk.CTkFrame(info_card, fg_color="transparent")
        info_content.pack(padx=30, pady=20, fill="x")
        
        # Tên
        ctk.CTkLabel(
            info_content,
            text="👤 Họ tên:",
            font=("Segoe UI", 13, "bold"),
            text_color="#424242"
        ).pack(anchor="w", pady=(10, 3))
        
        ctk.CTkLabel(
            info_content,
            text=user.get('name', 'N/A'),
            font=("Segoe UI", 13),
            text_color="#666666"
        ).pack(anchor="w", pady=(0, 10), padx=20)
        
        # Email
        if user.get('email'):
            ctk.CTkLabel(
                info_content,
                text="📧 Email:",
                font=("Segoe UI", 13, "bold"),
                text_color="#424242"
            ).pack(anchor="w", pady=(10, 3))
            
            ctk.CTkLabel(
                info_content,
                text=user.get('email', 'N/A'),
                font=("Segoe UI", 13),
                text_color="#666666"
            ).pack(anchor="w", pady=(0, 10), padx=20)
        
        # Phone
        if user.get('phone'):
            ctk.CTkLabel(
                info_content,
                text="📱 Số điện thoại:",
                font=("Segoe UI", 13, "bold"),
                text_color="#424242"
            ).pack(anchor="w", pady=(10, 3))
            
            ctk.CTkLabel(
                info_content,
                text=user.get('phone', 'N/A'),
                font=("Segoe UI", 13),
                text_color="#666666"
            ).pack(anchor="w", pady=(0, 10), padx=20)
        
        # Username (nếu là employee)
        if user_type == "employee" and user.get('username'):
            ctk.CTkLabel(
                info_content,
                text="👤 Username:",
                font=("Segoe UI", 13, "bold"),
                text_color="#424242"
            ).pack(anchor="w", pady=(10, 3))
            
            ctk.CTkLabel(
                info_content,
                text=user.get('username', 'N/A'),
                font=("Segoe UI", 13),
                text_color="#666666"
            ).pack(anchor="w", pady=(0, 10), padx=20)
        
        # --- Thông tin thêm (nếu là customer) ---
        if user_type == "customer":
            extra_card = ctk.CTkFrame(
                scroll_frame,
                fg_color="white",
                corner_radius=20,
                border_width=2,
                border_color="#E0E0E0"
            )
            extra_card.pack(fill="x", pady=(0, 25))
            
            extra_header = ctk.CTkFrame(extra_card, fg_color="#F8F9FA", corner_radius=18)
            extra_header.pack(fill="x", padx=2, pady=2)
            ctk.CTkLabel(
                extra_header,
                text="🎯 Thông tin thành viên",
                font=("Segoe UI", 18, "bold"),
                text_color="#1A1A1A"
            ).pack(pady=15)
            
            extra_content = ctk.CTkFrame(extra_card, fg_color="transparent")
            extra_content.pack(padx=30, pady=20, fill="x")
            extra_content.grid_columnconfigure((0, 1), weight=1)
            
            # Membership level
            membership = user.get('membership_level', 'regular').upper()
            membership_color = {
                'REGULAR': '#2196F3',
                'SILVER': '#9E9E9E',
                'GOLD': '#FF9800',
                'PLATINUM': '#9C27B0',
                'VIP': '#F44336'
            }.get(membership, '#2196F3')
            
            membership_frame = ctk.CTkFrame(extra_content, fg_color=membership_color, corner_radius=12)
            membership_frame.grid(row=0, column=0, padx=5, sticky="nsew")
            
            ctk.CTkLabel(
                membership_frame,
                text="💎 Hạng thành viên",
                font=("Segoe UI", 12, "bold"),
                text_color="white"
            ).pack(pady=(10, 3))
            
            ctk.CTkLabel(
                membership_frame,
                text=membership,
                font=("Segoe UI", 14, "bold"),
                text_color="white"
            ).pack(pady=(3, 10))
            
            # Points
            points = user.get('points', 0)
            points_frame = ctk.CTkFrame(extra_content, fg_color="#4CAF50", corner_radius=12)
            points_frame.grid(row=0, column=1, padx=5, sticky="nsew")
            
            ctk.CTkLabel(
                points_frame,
                text="⭐ Điểm thưởng",
                font=("Segoe UI", 12, "bold"),
                text_color="white"
            ).pack(pady=(10, 3))
            
            ctk.CTkLabel(
                points_frame,
                text=f"{points} pts",
                font=("Segoe UI", 14, "bold"),
                text_color="white"
            ).pack(pady=(3, 10))
        
        # --- Thông tin nhân viên (nếu là employee) ---
        if user_type == "employee":
            emp_card = ctk.CTkFrame(
                scroll_frame,
                fg_color="white",
                corner_radius=20,
                border_width=2,
                border_color="#E0E0E0"
            )
            emp_card.pack(fill="x", pady=(0, 25))
            
            emp_header = ctk.CTkFrame(emp_card, fg_color="#F8F9FA", corner_radius=18)
            emp_header.pack(fill="x", padx=2, pady=2)
            ctk.CTkLabel(
                emp_header,
                text="👔 Thông tin nhân viên",
                font=("Segoe UI", 18, "bold"),
                text_color="#1A1A1A"
            ).pack(pady=15)
            
            emp_content = ctk.CTkFrame(emp_card, fg_color="transparent")
            emp_content.pack(padx=30, pady=20, fill="x")
            
            # Role
            if user.get('role_name'):
                ctk.CTkLabel(
                    emp_content,
                    text="🎭 Chức vụ:",
                    font=("Segoe UI", 13, "bold"),
                    text_color="#424242"
                ).pack(anchor="w", pady=(10, 3))
                
                ctk.CTkLabel(
                    emp_content,
                    text=user.get('role_name', 'N/A'),
                    font=("Segoe UI", 13),
                    text_color="#666666"
                ).pack(anchor="w", pady=(0, 10), padx=20)
            
            # Status
            status = user.get('status', 'active')
            status_color = "#4CAF50" if status == "active" else "#F44336"
            status_text = "✅ Hoạt động" if status == "active" else "❌ Không hoạt động"
            
            ctk.CTkLabel(
                emp_content,
                text="📊 Trạng thái:",
                font=("Segoe UI", 13, "bold"),
                text_color="#424242"
            ).pack(anchor="w", pady=(10, 3))
            
            status_badge = ctk.CTkFrame(emp_content, fg_color=status_color, corner_radius=8)
            status_badge.pack(anchor="w", padx=20, pady=(3, 10))
            
            ctk.CTkLabel(
                status_badge,
                text=status_text,
                font=("Segoe UI", 12, "bold"),
                text_color="white"
            ).pack(padx=12, pady=6)
        
        # --- Nút hành động ---
        button_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        button_frame.pack(fill="x", pady=(10, 0))
        
        edit_btn = ctk.CTkButton(
            button_frame,
            text="✏️ Chỉnh sửa hồ sơ",
            height=45,
            fg_color="#2196F3",
            hover_color="#1976D2",
            font=("Segoe UI", 13, "bold"),
            text_color="white",
            corner_radius=10,
            command=lambda: messagebox.showinfo("Thông báo", "🚧 Chính sửa hồ sơ đang phát triển")
        )
        edit_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        change_pass_btn = ctk.CTkButton(
            button_frame,
            text="🔐 Đổi mật khẩu",
            height=45,
            fg_color="#FF9800",
            hover_color="#F57C00",
            font=("Segoe UI", 13, "bold"),
            text_color="white",
            corner_radius=10,
            command=lambda: messagebox.showinfo("Thông báo", "🚧 Đổi mật khẩu đang phát triển")
        )
        change_pass_btn.pack(side="left", fill="x", expand=True, padx=(10, 0))

    def show_my_tickets(self):
        if not self.current_user:
            messagebox.showerror("Lỗi", "❌ Bạn chưa đăng nhập!")
            return
        
        self.clear_content()
        
        main_container = ctk.CTkFrame(self.content, fg_color="#F5F7FA", corner_radius=0)
        main_container.pack(fill="both", expand=True)
        
        header_frame = ctk.CTkFrame(main_container, fg_color="white", corner_radius=0, height=100)
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)
        
        header_content = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_content.pack(expand=True, padx=40)
        
        header_top = ctk.CTkFrame(header_content, fg_color="transparent")
        header_top.pack(fill="x", pady=10)
        
        ctk.CTkLabel(
            header_top,
            text="🎫 VÉ CỦA TÔI",
            font=("Segoe UI", 28, "bold"),
            text_color="#1A1A1A"
        ).pack(side="left", fill="x", expand=True)
        
        ctk.CTkButton(
            header_top,
            text="🔄 Làm mới",
            command=self.show_my_tickets,
            width=100,
            height=40,
            fg_color="#17a2b8",
            hover_color="#138496",
            font=("Segoe UI", 12, "bold"),
            text_color="white"
        ).pack(side="right")
        
        ctk.CTkLabel(
            header_content,
            text=f"Khách hàng: {self.current_user.get('name', 'N/A')}",
            font=("Segoe UI", 14),
            text_color="#666666"
        ).pack()
        
        loading_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        loading_frame.pack(fill="both", expand=True)
        
        loading_label = ctk.CTkLabel(
            loading_frame,
            text="⏳ Đang tải dữ liệu...",
            font=("Segoe UI", 16),
            text_color="#FF9800"
        )
        loading_label.pack(expand=True)
        
        def load_tickets():
            try:
                request_data = {
                    "action": "get_customer_tickets",
                    "data": {"customer_id": self.current_user['id']}
                }
                
                response = self.send_request(request_data)
                
                if loading_frame.winfo_exists():  
                    loading_frame.destroy()
                
                if response and response.get('status') == 'success':
                    tickets = response.get('data', [])
                    self.set_cached_data('tickets', tickets, ttl=180)
                    self._display_tickets(main_container, tickets)
                else:
                    error_msg = response.get('message', 'Không thể tải vé') if response else 'Lỗi kết nối'
                    self._display_error(main_container, error_msg)
                                    
            except Exception as e:
                if loading_frame.winfo_exists():
                    loading_frame.destroy()
                self._display_error(main_container, str(e))

        self.after(100, load_tickets)
    # ========== CÁC PHƯƠNG THỨC HỖ TRỢ ==========

    def _show_fallback_ui(self, title):
        """Hiển thị UI fallback khi module lỗi"""
        self.clear_content()
        ctk.CTkLabel(self.content, text=title, font=("Segoe UI", 24)).pack(pady=50)
        ctk.CTkLabel(self.content, text="Chức năng đang được phát triển", 
                    font=("Segoe UI", 14), text_color="#666").pack()

    def _show_error(self, loading_label, error_msg):
        """Hiển thị thông báo lỗi"""
        try:
            if loading_label and loading_label.winfo_exists():
                loading_label.destroy()
        except:
            pass
        
        ctk.CTkLabel(
            self.content,
            text=f"❌ {error_msg}",
            text_color="#dc3545",
            font=("Segoe UI", 13)
        ).pack(pady=30)

    def send_request(self, data):
        """Wrapper cho network.send_request"""
        try:
            from network import send_request as network_send_request
            return network_send_request(data)
        except Exception as e:
            print(f"❌ Lỗi send_request: {e}")
            return {"status": "error", "message": str(e)}

    def cache_movies_data(self, movies_data):
        """Cache dữ liệu phim"""
        self.set_cached_data('movies', movies_data)
        print(f"[Movies] 💾 Đã cache {len(movies_data)} phim")

    def cancel_all_callbacks(self):
        """Hủy tất cả scheduled callbacks"""
        for after_id in self._after_ids:
            try:
                self.after_cancel(after_id)
            except:
                pass
        self._after_ids.clear()
        print("[Cleanup] ✅ Đã hủy tất cả callbacks")

    # ========== QUẢN LÝ ĐĂNG XUẤT & THOÁT ==========

    def logout(self):
        """Xử lý đăng xuất"""
        if not self.current_user or self.is_closing:
            return
        
        user_info = self.current_user.get('email', self.current_user.get('username', 'N/A'))
        
        result = messagebox.askyesno(
            "Xác nhận đăng xuất", 
            f"Bạn có chắc muốn đăng xuất?\n\nTài khoản: {user_info}"
        )
        
        if result:
            print(f"👋 [LOGOUT] User {self.current_user.get('name', 'Unknown')} đã đăng xuất")
            self._perform_logout()

    def _perform_logout(self):
        """Thực hiện đăng xuất"""
        self.is_closing = True
        
        try:
            from network import close_connection
            close_connection()
            print("[LOGOUT] 🔌 Đã ngắt kết nối realtime.")
        except Exception as e:
            print(f"[LOGOUT] Warning: {e}")
        
        self.cancel_all_callbacks()
        self.withdraw()
        
        def cleanup_and_open_auth():
            try:
                self.quit()
                self.destroy()
                print("[LOGOUT] ✅ Đã destroy app cũ")
                
                def on_login_success(user_data):
                    print(f"[LOGOUT] ✅ User đăng nhập lại: {user_data['name']}")
                    
                    try:
                        from network import enable_reconnect
                        enable_reconnect()
                    except Exception as e:
                        print(f"[LOGOUT] ⚠️ Không bật được reconnect: {e}")
                    
                    new_app = CinemaClientApp(user_data=user_data)
                    new_app.mainloop()
                
                from auth_ui import AuthApp
                auth_app = AuthApp(
                    send_request_callback=send_request,
                    on_success_callback=on_login_success
                )
                auth_app.mainloop()
                
                print("[LOGOUT] ❌ User không đăng nhập lại, thoát app.")
                sys.exit(0)
                    
            except Exception as e:
                print(f"[LOGOUT] ❌ Lỗi: {e}")
                import traceback
                traceback.print_exc()
                sys.exit(1)
        
        self.after(200, cleanup_and_open_auth)

    def safe_exit(self):
        """Thoát ứng dụng an toàn"""
        if self.is_closing:
            return
        
        self.is_closing = True
        
        try:
            from network import close_connection
            close_connection()
            print("[Exit] 🔌 Đã ngắt kết nối realtime.")
        except Exception as e:
            print(f"[Exit] Warning: {e}")
        
        self.cancel_all_callbacks()
        
        self.quit()
        self.destroy()
        sys.exit(0)

    
    def _display_movies(self, movies, loading_label):
        """Hiển thị danh sách phim"""
        try:
            loading_label.pack_forget()
        except:
            pass
        
        if not movies:
            ctk.CTkLabel(
                self.content,
                text="⚠️ Chưa có phim nào đang chiếu",
                text_color="#d9534f",
                font=("Segoe UI", 13)
            ).pack(pady=30)
            return
        
        # TODO: Implement movie grid display
        ctk.CTkLabel(
            self.content,
            text=f"📽️ Có {len(movies)} phim đang chiếu",
            font=("Segoe UI", 16)
        ).pack(pady=20)

    def _display_tickets(self, parent, tickets):
        if not tickets:
            empty_frame = ctk.CTkFrame(parent, fg_color="transparent")
            empty_frame.pack(fill="both", expand=True)
            
            ctk.CTkLabel(
                empty_frame,
                text="🎬",
                font=("Segoe UI", 80),
                text_color="#BDBDBD"
            ).pack(pady=(50, 20))
            
            ctk.CTkLabel(
                empty_frame,
                text="Bạn chưa có vé nào",
                font=("Segoe UI", 20, "bold"),
                text_color="#1A1A1A"
            ).pack()
            
            ctk.CTkLabel(
                empty_frame,
                text="Hãy đặt vé để thưởng thức bộ phim yêu thích!",
                font=("Segoe UI", 14),
                text_color="#666666"
            ).pack(pady=10)
            
            ctk.CTkButton(
                empty_frame,
                text="🎬 Xem phim đang chiếu",
                font=("Segoe UI", 16, "bold"),
                fg_color="#2196F3",
                hover_color="#1976D2",
                height=50,
                width=200,
                corner_radius=12,
                command=self.show_movies
            ).pack(pady=20)
            
            return
        
        content_frame = ctk.CTkFrame(parent, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=40, pady=20)
        
        booked_count = len([t for t in tickets if t.get('status') == 'booked'])
        pending_count = len([t for t in tickets if t.get('status') == 'pending'])
        cancelled_count = len([t for t in tickets if t.get('status') == 'cancelled'])
        
        stats_frame = ctk.CTkFrame(content_frame, fg_color="white", corner_radius=15,
                                border_width=2, border_color="#E0E0E0")
        stats_frame.pack(fill="x", pady=(0, 20))
        
        stats_content = ctk.CTkFrame(stats_frame, fg_color="transparent")
        stats_content.pack(padx=30, pady=20)
        
        stats_row = ctk.CTkFrame(stats_content, fg_color="transparent")
        stats_row.pack()
        
        stat_items = [
            ("✅ Đã xác nhận", booked_count, "#4CAF50"),
            ("⏳ Chờ xác nhận", pending_count, "#FF9800"),
            ("❌ Đã hủy", cancelled_count, "#F44336")
        ]
        
        for label, count, color in stat_items:
            stat_box = ctk.CTkFrame(stats_row, fg_color=color, corner_radius=10)
            stat_box.pack(side="left", padx=10)
            
            ctk.CTkLabel(
                stat_box,
                text=str(count),
                font=("Segoe UI", 32, "bold"),
                text_color="white"
            ).pack(padx=30, pady=(15, 5))
            
            ctk.CTkLabel(
                stat_box,
                text=label,
                font=("Segoe UI", 13),
                text_color="white"
            ).pack(padx=30, pady=(0, 15))
        
        grouped = {}
        for ticket in tickets:
            key = (ticket.get('movie_title'), ticket.get('show_date'), ticket.get('show_time'), ticket.get('cinema_name'), ticket.get('screen_name'))
            if key not in grouped:
                grouped[key] = {
                    'ticket': ticket,
                    'seats': []
                }
            grouped[key]['seats'].append(ticket)
        
        scroll = ctk.CTkScrollableFrame(content_frame, fg_color="transparent")
        scroll.pack(fill="both", expand=True)
        
        seen_keys = set()
        for ticket in tickets:
            key = (ticket.get('movie_title'), ticket.get('show_date'), ticket.get('show_time'), ticket.get('cinema_name'), ticket.get('screen_name'))
            if key not in seen_keys:
                group_data = grouped[key]
                self._create_grouped_ticket_card(scroll, group_data['ticket'], group_data['seats'])
                seen_keys.add(key)

    def _create_grouped_ticket_card(self, parent, ticket, seats):
        card = ctk.CTkFrame(parent, fg_color="#FFFFFF", corner_radius=15, 
                        border_width=2, border_color="#E0E0E0")
        card.pack(fill="x", padx=5, pady=10)
        
        header = ctk.CTkFrame(card, fg_color="#F8F9FA", corner_radius=13)
        header.pack(fill="x", padx=2, pady=2)
        
        header_content = ctk.CTkFrame(header, fg_color="transparent")
        header_content.pack(fill="x", padx=20, pady=12)
        
        ctk.CTkLabel(
            header_content,
            text=f"🎬 {ticket.get('movie_title', 'N/A')}",
            font=("Segoe UI", 18, "bold"),
            anchor="w"
        ).pack(side="left", fill="x", expand=True)
        
        status_config = {
            "booked": ("#4CAF50", "✅ Đã xác nhận"),
            "pending": ("#FF9800", "⏳ Chờ xác nhận"),
            "cancelled": ("#F44336", "❌ Đã hủy")
        }
        
        status = ticket.get('status', 'pending')
        color, text = status_config.get(status, ("#9E9E9E", status))
        
        status_badge = ctk.CTkFrame(header_content, fg_color=color, corner_radius=8)
        status_badge.pack(side="right")
        ctk.CTkLabel(
            status_badge,
            text=text,
            font=("Segoe UI", 13, "bold"),
            text_color="white"
        ).pack(padx=15, pady=6)
        
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(fill="both", expand=True, padx=20, pady=15)
        
        cinema_frame = ctk.CTkFrame(info_frame, fg_color="#E3F2FD", corner_radius=10)
        cinema_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(
            cinema_frame,
            text=f"🏢 {ticket.get('cinema_name', 'N/A')} - {ticket.get('screen_name', 'N/A')}",
            font=("Segoe UI", 14, "bold"),
            text_color="#1976D2"
        ).pack(pady=12)
        
        time_row = ctk.CTkFrame(info_frame, fg_color="transparent")
        time_row.pack(fill="x", pady=(0, 10))
        
        date_box = ctk.CTkFrame(time_row, fg_color="#FFF3E0", corner_radius=8)
        date_box.pack(side="left", padx=(0, 10), fill="x", expand=True)
        ctk.CTkLabel(
            date_box,
            text=f"📅 {ticket.get('show_date', 'N/A')}",
            font=("Segoe UI", 13, "bold"),
            text_color="#E65100"
        ).pack(pady=10)
        
        time_box = ctk.CTkFrame(time_row, fg_color="#F3E5F5", corner_radius=8)
        time_box.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            time_box,
            text=f"🕐 {ticket.get('show_time', 'N/A')}",
            font=("Segoe UI", 13, "bold"),
            text_color="#6A1B9A"
        ).pack(pady=10)
        
        seats_frame = ctk.CTkFrame(info_frame, fg_color="transparent")
        seats_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(
            seats_frame,
            text="💺 Ghế đã đặt:",
            font=("Segoe UI", 12, "bold"),
            text_color="#333333"
        ).pack(anchor="w")
        
        seats_container = ctk.CTkFrame(seats_frame, fg_color="transparent")
        seats_container.pack(fill="x", pady=(5, 0))
        
        for seat_ticket in seats:
            seat_num = seat_ticket.get('seat_number', 'N/A')
            seat_badge = ctk.CTkFrame(seats_container, fg_color="#2196F3", corner_radius=8)
            seat_badge.pack(side="left", padx=3, pady=3)
            
            ctk.CTkLabel(
                seat_badge,
                text=f"  {seat_num}  ",
                font=("Segoe UI", 11, "bold"),
                text_color="white"
            ).pack(padx=8, pady=4)
        
        price_frame = ctk.CTkFrame(info_frame, fg_color="#FFF9C4", corner_radius=8)
        price_frame.pack(fill="x")
        
        total_price = sum([float(s.get('price', 0)) if isinstance(s.get('price'), (int, float, str)) else 0 for s in seats])
        price_text = f"{int(total_price):,} VNĐ" if total_price else "0 VNĐ"
        
        ctk.CTkLabel(
            price_frame,
            text=f"💰 Tổng tiền ({len(seats)} vé): {price_text}",
            font=("Segoe UI", 13, "bold"),
            text_color="#F57F17"
        ).pack(pady=12)

    def _display_error(self, parent, message):
        """Hiển thị lỗi"""
        error_frame = ctk.CTkFrame(parent, fg_color="transparent")
        error_frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(
            error_frame,
            text="❌",
            font=("Segoe UI", 80)
        ).pack(pady=(50, 20))
        
        ctk.CTkLabel(
            error_frame,
            text="Có lỗi xảy ra",
            font=("Segoe UI", 20, "bold"),
            text_color="#F44336"
        ).pack()
        
        ctk.CTkLabel(
            error_frame,
            text=message,
            font=("Segoe UI", 14),
            text_color="#666666"
        ).pack(pady=10)
        
        ctk.CTkButton(
            error_frame,
            text="🔄 Thử lại",
            font=("Segoe UI", 16, "bold"),
            fg_color="#2196F3",
            hover_color="#1976D2",
            height=50,
            width=200,
            corner_radius=12,
            command=self.show_my_tickets
        ).pack(pady=20)