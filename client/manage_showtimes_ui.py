import datetime
import customtkinter as ctk
from tkinter import messagebox
from typing import Callable, Dict, Any, List
import threading


class ManageShowtimesModule:
    
    def __init__(self, parent_frame, send_request_callback: Callable, show_movies_ui_callback: Callable):
        self.parent = parent_frame
        self.screens_cache = {}
        self.send_request = send_request_callback
        self.show_movies_ui = show_movies_ui_callback
        self.available_screens: List[Dict[str, Any]] = []
        self.movies: List[Dict[str, Any]] = []
        self.showtimes: List[Dict[str, Any]] = []
        self.loading_label = None
        self.container = None
        self.current_page = 1
        self.items_per_page = 10  # Hiển thị 10 suất chiếu mỗi trang
        
    def show(self):
        self.parent.clear_content()
        
        frame = ctk.CTkFrame(self.parent.content, fg_color="transparent")
        frame.pack(expand=True, fill="both", pady=30, padx=30)
        
        header_frame = ctk.CTkFrame(frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            header_frame, 
            text="🎬 QUẢN LÝ SUẤT CHIẾU", 
            font=("Segoe UI", 24, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            header_frame,
            text="Tạo suất chiếu mới & Quản lý lịch chiếu phim",
            font=("Segoe UI", 12),
            text_color="#666"
        ).pack(anchor="w", pady=(5, 0))
        
        self.loading_label = ctk.CTkLabel(
            frame,
            text="⏳ Đang tải dữ liệu...",
            font=("Segoe UI", 13),
            text_color="#FF9800"
        )
        self.loading_label.pack(pady=20)
        
        threading.Thread(target=self._load_and_display, args=(frame,), daemon=True).start()
    
    def _load_and_display(self, frame):
        try:
            self._load_movies()
            self._load_showtimes()
            self.parent.after(0, self._create_ui, frame)
        except Exception as e:
            print(f"❌ Lỗi khi tải dữ liệu: {e}")
            self.parent.after(0, lambda: self._show_error_ui(frame, str(e)))
    
    def _show_error_ui(self, frame, error_msg):
        """Hiển thị giao diện lỗi khi không tải được dữ liệu"""
        if self.loading_label:
            self.loading_label.pack_forget()
        
        ctk.CTkLabel(
            frame,
            text="❌ Lỗi tải dữ liệu",
            font=("Segoe UI", 16, "bold"),
            text_color="#dc3545"
        ).pack(pady=10)
        
        ctk.CTkLabel(
            frame,
            text=f"Không thể tải dữ liệu: {error_msg}",
            font=("Segoe UI", 12),
            text_color="#666",
            wraplength=400
        ).pack(pady=5)
        
        ctk.CTkButton(
            frame,
            text="🔄 Thử lại",
            command=self.show,
            width=120,
            height=35,
            fg_color="#17a2b8",
            hover_color="#138496"
        ).pack(pady=10)
    
    def _load_movies(self):
        try:
            # Thêm timeout để tránh wait quá lâu
            resp = self.send_request({"action": "get_movies_list", "timeout": 5})  
            if resp and resp.get("status") == "success":
                self.movies = resp.get("data", [])
            else:
                self.movies = []
        except Exception as e:
            print(f"❌ Lỗi khi lấy danh sách phim: {e}")
            self.movies = []

    def _load_showtimes(self):
        try:
            resp = self.send_request({"action": "get_showtimes_list", "timeout": 5})
            if resp and resp.get("status") == "success":
                # Sắp xếp theo ngày mới nhất trước
                self.showtimes = sorted(
                    resp.get("data", []), 
                    key=lambda x: (x.get('show_date', ''), x.get('show_time', '')),
                    reverse=True
                )
            else:
                self.showtimes = []
        except Exception as e:
            print(f"❌ Lỗi khi lấy danh sách suất chiếu: {e}")
            self.showtimes = []
    
    def _create_ui(self, frame):
        if self.loading_label:
            self.loading_label.pack_forget()
        
        if not self.movies:
            ctk.CTkLabel(
                frame,
                text="⚠️ Không có phim trong CSDL. Vui lòng thêm phim trước khi tạo suất chiếu.",
                text_color="#d9534f",
                font=("Segoe UI", 13),
                wraplength=400
            ).pack(pady=20)
            
            ctk.CTkButton(
                frame,
                text="➕ Thêm phim mới",
                command=lambda: self._add_new_movie(),
                width=150,
                height=35,
                fg_color="#28a745",
                hover_color="#218838"
            ).pack(pady=10)
            return
        
        button_frame = ctk.CTkFrame(frame, fg_color="transparent")
        button_frame.pack(fill="x", pady=(10, 20), padx=10)
        
        self.container = ctk.CTkScrollableFrame(frame, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        ctk.CTkButton(
            button_frame,
            text="➕ Tạo suất chiếu mới",
            command=lambda: self._show_create_showtime_tab(self.container),
            width=180,
            height=35,
            font=("Segoe UI", 12, "bold"),
            fg_color="#2B547E",
            hover_color="#1a3a52"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            button_frame,
            text="📋 Danh sách suất chiếu",
            command=lambda: self._show_showtime_list_tab(self.container),
            width=180,
            height=35,
            font=("Segoe UI", 12, "bold"),
            fg_color="#17a2b8",
            hover_color="#138496"
        ).pack(side="left", padx=5)
        
        # Thêm nút thống kê
        ctk.CTkButton(
            button_frame,
            text="📊 Thống kê",
            command=self._show_statistics,
            width=100,
            height=35,
            font=("Segoe UI", 12, "bold"),
            fg_color="#6f42c1",
            hover_color="#5a2d91"
        ).pack(side="left", padx=5)
        
        self._show_create_showtime_tab(self.container)
    
    def _add_new_movie(self):
        """Chuyển hướng đến màn hình thêm phim mới"""
        messagebox.showinfo("Thông báo", "Vui lòng sử dụng tính năng quản lý phim để thêm phim mới.")
        # Có thể thêm callback để chuyển đến module quản lý phim nếu có
    
    def _show_statistics(self):
        """Hiển thị thống kê suất chiếu"""
        try:
            total_showtimes = len(self.showtimes)
            today = datetime.date.today()
            today_showtimes = len([s for s in self.showtimes if s.get('show_date') == str(today)])
            upcoming_showtimes = len([s for s in self.showtimes if s.get('show_date') >= str(today)])
            
            total_seats = sum(s.get('total_seats', 0) for s in self.showtimes)
            available_seats = sum(s.get('available_seats', 0) for s in self.showtimes)
            booked_seats = total_seats - available_seats
            
            stats_text = f"""
    📊 Thống kê suất chiếu:
    
    • Tổng suất chiếu: {total_showtimes}
    • Suất chiếu hôm nay: {today_showtimes}
    • Suất chiếu sắp tới: {upcoming_showtimes}
    • Tổng số ghế: {total_seats:,}
    • Ghế đã đặt: {booked_seats:,}
    • Ghế còn trống: {available_seats:,}
    • Tỷ lệ đặt: {(booked_seats/total_seats*100) if total_seats > 0 else 0:.1f}%
            """
            
            messagebox.showinfo("📊 Thống kê", stats_text)
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể hiển thị thống kê: {e}")
    
    def _show_create_showtime_tab(self, parent):
        for widget in parent.winfo_children():
            widget.destroy()
        
        content = ctk.CTkFrame(parent, fg_color="white", corner_radius=10)
        content.pack(fill="both", expand=True, pady=10)
        
        inner_frame = ctk.CTkFrame(content, fg_color="transparent")
        inner_frame.pack(fill="both", expand=True, padx=25, pady=25)
        
        ctk.CTkLabel(
            inner_frame,
            text="➕ Tạo suất chiếu mới",
            font=("Segoe UI", 16, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(0, 25))
        
        self._create_movie_section(inner_frame)
        self._create_screen_section(inner_frame)
        self._create_datetime_section(inner_frame)
        self._create_price_section(inner_frame)
        self._create_button_section(inner_frame)
    
    def _show_showtime_list_tab(self, parent):
        for widget in parent.winfo_children():
            widget.destroy()
        
        content = ctk.CTkFrame(parent, fg_color="white", corner_radius=10)
        content.pack(fill="both", expand=True, pady=10)
        
        inner = ctk.CTkFrame(content, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=35, pady=35)
        
        ctk.CTkLabel(
            inner,
            text="📋 Danh sách suất chiếu",
            font=("Segoe UI", 16, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(0, 20))
        
        # Thêm bộ lọc
        self._create_filter_section(inner)
        self._render_showtime_list(inner)
    
    def _create_filter_section(self, parent):
        """Tạo bộ lọc cho danh sách suất chiếu"""
        filter_frame = ctk.CTkFrame(parent, fg_color="#f8f9fa", corner_radius=8)
        filter_frame.pack(fill="x", pady=(0, 15))
        
        inner_filter = ctk.CTkFrame(filter_frame, fg_color="transparent")
        inner_filter.pack(fill="x", padx=15, pady=10)
        
        ctk.CTkLabel(
            inner_filter,
            text="🔍 Lọc theo:",
            font=("Segoe UI", 11, "bold"),
            text_color="#2B547E"
        ).pack(side="left", padx=(0, 10))
        
        # Lọc theo phim
        movie_values = ["Tất cả phim"] + [f"{m['id']} - {m['title']}" for m in self.movies]
        self.movie_filter = ctk.CTkComboBox(
            inner_filter,
            values=movie_values,
            width=200,
            height=32,
            font=("Segoe UI", 11),
            dropdown_font=("Segoe UI", 10)
        )
        self.movie_filter.set("Tất cả phim")
        self.movie_filter.pack(side="left", padx=5)
        
        # Lọc theo ngày
        date_values = ["Tất cả ngày", "Hôm nay", "Ngày mai", "Tuần này"]
        self.date_filter = ctk.CTkComboBox(
            inner_filter,
            values=date_values,
            width=120,
            height=32,
            font=("Segoe UI", 11)
        )
        self.date_filter.set("Tất cả ngày")
        self.date_filter.pack(side="left", padx=5)
        
        ctk.CTkButton(
            inner_filter,
            text="Áp dụng",
            command=self._apply_filters,
            width=80,
            height=32,
            font=("Segoe UI", 11),
            fg_color="#17a2b8",
            hover_color="#138496"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            inner_filter,
            text="Xóa lọc",
            command=self._clear_filters,
            width=80,
            height=32,
            font=("Segoe UI", 11),
            fg_color="#6c757d",
            hover_color="#5a6268"
        ).pack(side="left", padx=5)
    
    def _apply_filters(self):
        """Áp dụng bộ lọc cho danh sách suất chiếu"""
        # Triển khai logic lọc ở đây
        self._show_showtime_list_tab(self.container)
    
    def _clear_filters(self):
        """Xóa tất cả bộ lọc"""
        self.movie_filter.set("Tất cả phim")
        self.date_filter.set("Tất cả ngày")
        self._show_showtime_list_tab(self.container)
    
    def _create_movie_section(self, parent_frame):
        section = ctk.CTkFrame(parent_frame, fg_color="transparent")
        section.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            section,
            text="🎬 Chọn phim",
            font=("Segoe UI", 13, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(0, 8))
        
        movie_values = [f"{m['id']} - {m['title']} ({m.get('duration', 'N/A')} phút)" for m in self.movies]
        
        self.movie_cb = ctk.CTkComboBox(
            section,
            values=movie_values,
            width=400,
            height=40,
            font=("Segoe UI", 12),
            dropdown_font=("Segoe UI", 11),
            border_color="#2B547E",
            border_width=1
        )
        self.movie_cb.pack(pady=5, fill="x")
        self.movie_cb.configure(command=lambda _: self._on_movie_selected())
    
    def _create_screen_section(self, parent_frame):
        section = ctk.CTkFrame(parent_frame, fg_color="transparent")
        section.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            section,
            text="🎭 Chọn phòng chiếu",
            font=("Segoe UI", 13, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(0, 8))
        
        self.screen_cb = ctk.CTkComboBox(
            section,
            values=["Chọn phim trước"],
            width=400,
            height=40,
            font=("Segoe UI", 12),
            dropdown_font=("Segoe UI", 11),
            border_color="#2B547E",
            border_width=1
        )
        self.screen_cb.set("Chọn phim trước")
        self.screen_cb.pack(pady=5, fill="x")
    
    def _create_datetime_section(self, parent_frame):
        section = ctk.CTkFrame(parent_frame, fg_color="transparent")
        section.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            section,
            text="📅 Ngày chiếu",
            font=("Segoe UI", 13, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(0, 8))
        
        dates = [(datetime.date.today() + datetime.timedelta(days=i)).strftime("%Y-%m-%d") for i in range(14)]
        
        self.date_box = ctk.CTkComboBox(
            section,
            values=dates,
            width=180,
            height=40,
            font=("Segoe UI", 12),
            dropdown_font=("Segoe UI", 11),
            border_color="#2B547E",
            border_width=1
        )
        self.date_box.set(dates[0])
        self.date_box.pack(pady=5, fill="x")
        
        ctk.CTkLabel(
            section,
            text="⏰ Giờ chiếu",
            font=("Segoe UI", 13, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(15, 8))
        
        time_values = [f"{h:02d}:{m:02d}" for h in range(8, 24) for m in [0, 30]]
        
        self.time_box = ctk.CTkComboBox(
            section,
            values=time_values,
            width=140,
            height=40,
            font=("Segoe UI", 12),
            dropdown_font=("Segoe UI", 11),
            border_color="#2B547E",
            border_width=1
        )
        self.time_box.set("10:00")
        self.time_box.pack(pady=5, fill="x")
    
    def _create_price_section(self, parent_frame):
        section = ctk.CTkFrame(parent_frame, fg_color="transparent")
        section.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            section,
            text="💰 Giá vé",
            font=("Segoe UI", 13, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(0, 8))
        
        price_frame = ctk.CTkFrame(section, fg_color="transparent")
        price_frame.pack(fill="x")
        
        self.price_entry = ctk.CTkEntry(
            price_frame,
            placeholder_text="Nhập giá vé...",
            width=200,
            height=40,
            font=("Segoe UI", 12)
        )
        self.price_entry.pack(side="left", pady=5)
        self.price_entry.insert(0, "60000")
        
        ctk.CTkLabel(
            price_frame,
            text="VND",
            font=("Segoe UI", 12),
            text_color="#666"
        ).pack(side="left", padx=10, pady=5)
        
        # Thêm validation cho giá vé
        self.price_entry.bind('<KeyRelease>', self._validate_price)
    
    def _validate_price(self, event=None):
        """Validate giá vé khi người dùng nhập"""
        try:
            price_text = self.price_entry.get().strip()
            if price_text:
                price = float(price_text)
                if price <= 0:
                    self.price_entry.configure(border_color="red")
                elif price > 1000000:
                    self.price_entry.configure(border_color="orange")
                else:
                    self.price_entry.configure(border_color="#2B547E")
        except ValueError:
            self.price_entry.configure(border_color="red")
    
    def _create_button_section(self, parent_frame):
        section = ctk.CTkFrame(parent_frame, fg_color="transparent")
        section.pack(fill="x", pady=(20, 0))
        
        ctk.CTkButton(
            section,
            text="✅ Tạo suất chiếu",
            command=self._handle_create_showtime,
            width=200,
            height=45,
            font=("Segoe UI", 13, "bold"),
            corner_radius=8,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            section,
            text="❌ Hủy",
            command=lambda: self.show_movies_ui(self.parent),
            width=150,
            height=45,
            font=("Segoe UI", 13, "bold"),
            corner_radius=8,
            fg_color="#999",
            hover_color="#777"
        ).pack(side="left", padx=5)
    
    def _on_movie_selected(self, event=None):
        try:
            movie_text = self.movie_cb.get().strip()
            if not movie_text:
                return
            
            movie_id = int(movie_text.split(" - ")[0])
            
            # Kiểm tra cache trước
            if movie_id in self.screens_cache:
                screens = self.screens_cache[movie_id]
                screen_values = [f"{s['id']} - {s['screen_name']} ({s['seat_capacity']} ghế)" for s in screens]
                self.screen_cb.configure(values=screen_values)
                if screen_values:
                    self.screen_cb.set(screen_values[0])
                return
            
            # Nếu chưa có cache thì mới load
            self.screen_cb.configure(values=["Đang tải..."])
            self.screen_cb.set("Đang tải...")
            
            sres = self.send_request({"action": "get_screens", "data": {"movie_id": movie_id}})
            
            if sres and sres.get("status") == "success":
                screens = sres["data"]
                self.screens_cache[movie_id] = screens  # Lưu vào cache
            else:
                screens = []
                error_msg = sres.get("message", "Lỗi không xác định") if sres else "Không thể kết nối"
                print(f"❌ Lỗi khi lấy phòng chiếu: {error_msg}")
            
            self.available_screens = screens
            
            screen_values = [f"{s['id']} - {s['screen_name']} ({s['seat_capacity']} ghế)" for s in screens]
            
            if screen_values:
                self.screen_cb.configure(values=screen_values)
                self.screen_cb.set(screen_values[0])
            else:
                self.screen_cb.configure(values=["Không có phòng chiếu khả dụng"])
                self.screen_cb.set("Không có phòng chiếu khả dụng")
                messagebox.showinfo("Thông báo", f"Không có phòng chiếu khả dụng cho phim {movie_text.split(' - ')[0]}")
        
        except Exception as e:
            print(f"❌ Lỗi khi cập nhật danh sách phòng chiếu: {e}")
            self.screen_cb.configure(values=["Lỗi tải phòng chiếu"])
            self.screen_cb.set("Lỗi tải phòng chiếu")
            messagebox.showerror("Lỗi", f"Không thể tải danh sách phòng chiếu: {e}")
    
    def _handle_create_showtime(self):
        screen_text = self.screen_cb.get().strip()
        
        if not self.movie_cb.get() or not screen_text or screen_text in ["Chọn phim trước", "Không có phòng chiếu khả dụng", "Lỗi tải phòng chiếu", "Đang tải phòng chiếu..."]:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng chọn phim và phòng chiếu hợp lệ.")
            return
        
        # Validate giá vé
        try:
            price_text = self.price_entry.get().strip()
            if not price_text:
                messagebox.showerror("Lỗi", "Vui lòng nhập giá vé.")
                return
                
            price = float(price_text)
            if price <= 0:
                messagebox.showerror("Lỗi", "Giá vé phải lớn hơn 0.")
                return
            if price > 1000000:
                if not messagebox.askyesno("Xác nhận", "Giá vé khá cao. Bạn có chắc muốn tiếp tục?"):
                    return
        except ValueError:
            messagebox.showerror("Lỗi", "Giá vé phải là số hợp lệ.")
            return
        
        try:
            movie_id = int(self.movie_cb.get().split(" - ")[0])
            screen_id = int(screen_text.split(" - ")[0])
        except (ValueError, IndexError) as e:
            messagebox.showerror("Lỗi", "Dữ liệu không hợp lệ. Vui lòng kiểm tra lại.")
            return
        
        show_date, show_time = self.date_box.get(), self.time_box.get()
        
        req_data = {
            "movie_id": movie_id,
            "screen_id": screen_id,
            "show_date": show_date,
            "show_time": show_time,
            "price": price
        }
        
        try:
            # Hiển thị loading
            creating_label = ctk.CTkLabel(
                self.container,
                text="⏳ Đang tạo suất chiếu...",
                font=("Segoe UI", 12),
                text_color="#FF9800"
            )
            creating_label.pack(pady=10)
            self.container.update()
            
            res = self.send_request({"action": "add_showtime", "data": req_data})
            creating_label.pack_forget()
            
            if res and res.get("status") == "success":
                messagebox.showinfo("✅ Thành công", "Tạo suất chiếu thành công.")
                self._load_showtimes()
                self.show()
            else:
                error_msg = res.get("message", "Không thể tạo suất chiếu.") if res else "Lỗi kết nối server"
                messagebox.showerror("Lỗi", error_msg)
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể tạo suất chiếu: {e}")

    def _change_page(self, direction):
        """Thay đổi trang hiển thị"""
        self.current_page += direction
        self._show_showtime_list_tab(self.container)
    
    def _render_showtime_list(self, parent):
        if not self.showtimes:
            ctk.CTkLabel(
                parent,
                text="⚠️ Chưa có suất chiếu nào trong hệ thống",
                text_color="#d9534f",
                font=("Segoe UI", 12)
            ).pack(pady=20)
            return
        
        # Tính toán pagination
        total_items = len(self.showtimes)
        total_pages = (total_items + self.items_per_page - 1) // self.items_per_page
        start_idx = (self.current_page - 1) * self.items_per_page
        end_idx = min(start_idx + self.items_per_page, total_items)
        current_showtimes = self.showtimes[start_idx:end_idx]
        
        # Pagination controls ở trên
        pagination_top = ctk.CTkFrame(parent, fg_color="transparent")
        pagination_top.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(
            pagination_top,
            text=f"Trang {self.current_page}/{total_pages} • Hiển thị {start_idx+1}-{end_idx}/{total_items}",
            font=("Segoe UI", 11),
            text_color="#666"
        ).pack(side="left")
        
        btn_frame_top = ctk.CTkFrame(pagination_top, fg_color="transparent")
        btn_frame_top.pack(side="right")
        
        ctk.CTkButton(
            btn_frame_top,
            text="◀ Trước",
            command=lambda: self._change_page(-1),
            width=80,
            height=30,
            state="normal" if self.current_page > 1 else "disabled"
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            btn_frame_top,
            text="Sau ▶",
            command=lambda: self._change_page(1),
            width=80,
            height=30,
            state="normal" if self.current_page < total_pages else "disabled"
        ).pack(side="left", padx=2)
        
        # List frame - CHỈ RENDER TRANG HIỆN TẠI
        list_frame = ctk.CTkScrollableFrame(parent, fg_color="transparent", height=400)
        list_frame.pack(fill="both", expand=True)
        
        for showtime in current_showtimes:  
            showtime_card = ctk.CTkFrame(list_frame, fg_color="#f8f9fa", corner_radius=8)
            showtime_card.pack(fill="x", pady=8, padx=5)
            
            info_frame = ctk.CTkFrame(showtime_card, fg_color="transparent")
            info_frame.pack(side="left", fill="both", expand=True, padx=15, pady=12)
            
            movie_title = showtime.get('movie_title', 'N/A')
            ctk.CTkLabel(
                info_frame,
                text=f"🎬 {movie_title}",
                font=("Segoe UI", 13, "bold"),
                text_color="#2B547E",
                anchor="w"
            ).pack(anchor="w")
            
            screen_info = showtime.get('screen_name', 'N/A')
            ctk.CTkLabel(
                info_frame,
                text=f"🎭 Phòng: {screen_info}",
                font=("Segoe UI", 11),
                text_color="#666",
                anchor="w"
            ).pack(anchor="w", pady=(3, 0))
            
            show_datetime = f"{showtime.get('show_date', 'N/A')} {showtime.get('show_time', 'N/A')}"
            ctk.CTkLabel(
                info_frame,
                text=f"🕒 Thời gian: {show_datetime}",
                font=("Segoe UI", 11, "bold"),
                text_color="#28a745",
                anchor="w"
            ).pack(anchor="w", pady=(3, 0))
            
            price = showtime.get('price', 0)
            ctk.CTkLabel(
                info_frame,
                text=f"💰 Giá: {price:,.0f} VND",
                font=("Segoe UI", 11),
                text_color="#666",
                anchor="w"
            ).pack(anchor="w", pady=(3, 0))
            
            # Hiển thị trạng thái ghế
            available_seats = showtime.get('available_seats', 0)
            total_seats = showtime.get('total_seats', 0)
            if total_seats > 0:
                seat_ratio = available_seats / total_seats
                if seat_ratio < 0.2:
                    seat_color = "#dc3545"
                    seat_text = "Sắp hết chỗ"
                elif seat_ratio < 0.5:
                    seat_color = "#ffc107"
                    seat_text = "Còn ít chỗ"
                else:
                    seat_color = "#28a745"
                    seat_text = "Còn nhiều chỗ"
                
                ctk.CTkLabel(
                    info_frame,
                    text=f"💺 {available_seats}/{total_seats} ghế • {seat_text}",
                    font=("Segoe UI", 10),
                    text_color=seat_color,
                    anchor="w"
                ).pack(anchor="w", pady=(3, 0))
            
            btn_frame = ctk.CTkFrame(showtime_card, fg_color="transparent")
            btn_frame.pack(side="right", padx=15, pady=12)
            
            ctk.CTkButton(
                btn_frame,
                text="✏️ Sửa",
                command=lambda s=showtime, p=parent: self._edit_showtime(s, p),
                width=70,
                height=32,
                font=("Segoe UI", 10, "bold"),
                fg_color="#17a2b8",
                hover_color="#138496"
            ).pack(side="left", padx=3)
            
            ctk.CTkButton(
                btn_frame,
                text="🗑️ Xóa",
                command=lambda s=showtime: self._delete_showtime(s),
                width=70,
                height=32,
                font=("Segoe UI", 10, "bold"),
                fg_color="#dc3545",
                hover_color="#c82333"
            ).pack(side="left", padx=3)

    
    def _edit_showtime(self, showtime, parent):
        for widget in parent.winfo_children():
            widget.destroy()
        
        ctk.CTkLabel(
            parent,
            text=f"✏️ Chỉnh sửa suất chiếu: {showtime.get('movie_title', 'N/A')}",
            font=("Segoe UI", 14, "bold"),
            text_color="#17a2b8"
        ).pack(anchor="w", pady=(0, 20))
        
        ctk.CTkLabel(
            parent,
            text="🎬 Phim",
            font=("Segoe UI", 12, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(10, 8))
        
        movie_values = [f"{m['id']} - {m['title']}" for m in self.movies]
        movie_cb = ctk.CTkComboBox(
            parent,
            values=movie_values,
            height=40,
            font=("Segoe UI", 12),
            border_color="#2B547E",
            border_width=1
        )
        
        current_movie = next((f"{m['id']} - {m['title']}" for m in self.movies if m['id'] == showtime['movie_id']), "")
        if current_movie:
            movie_cb.set(current_movie)
        
        movie_cb.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            parent,
            text="🎭 Phòng chiếu",
            font=("Segoe UI", 12, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(10, 8))
        
        screen_cb = ctk.CTkComboBox(
            parent,
            values=["Đang tải..."],
            height=40,
            font=("Segoe UI", 12),
            border_color="#2B547E",
            border_width=1
        )
        screen_cb.set("Đang tải...")
        screen_cb.pack(fill="x", pady=(0, 15))
        
        def load_screens_for_movie():
            try:
                movie_id = int(movie_cb.get().split(" - ")[0])
                sres = self.send_request({"action": "get_screens", "data": {"movie_id": movie_id}})
                
                if sres and sres.get("status") == "success":
                    screens = sres["data"]
                    screen_values = [f"{s['id']} - {s['screen_name']} ({s['seat_capacity']} ghế)" for s in screens]
                    screen_cb.configure(values=screen_values if screen_values else ["Không có phòng chiếu"])
                    
                    # Set phòng chiếu hiện tại của suất chiếu
                    current_screen = next((f"{s['id']} - {s['screen_name']} ({s['seat_capacity']} ghế)" for s in screens if s['id'] == showtime.get('screen_id')), "")
                    if current_screen:
                        screen_cb.set(current_screen)
                    elif screen_values:
                        screen_cb.set(screen_values[0])
                    else:
                        screen_cb.set("Không có phòng chiếu")
                else:
                    screen_cb.configure(values=["Không có phòng chiếu"])
                    screen_cb.set("Không có phòng chiếu")
            except Exception as e:
                print(f"❌ Lỗi load phòng chiếu: {e}")
                screen_cb.configure(values=["Lỗi tải phòng chiếu"])
                screen_cb.set("Lỗi tải phòng chiếu")
        
        # Load screens ngay lập tức
        load_screens_for_movie()
        movie_cb.configure(command=lambda _: load_screens_for_movie())
        
        ctk.CTkLabel(
            parent,
            text="📅 Ngày chiếu",
            font=("Segoe UI", 12, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(10, 8))
        
        dates = [(datetime.date.today() + datetime.timedelta(days=i)).strftime("%Y-%m-%d") for i in range(30)]
        date_cb = ctk.CTkComboBox(
            parent,
            values=dates,
            height=40,
            font=("Segoe UI", 12),
            border_color="#2B547E",
            border_width=1
        )
        
        try:
            current_date = showtime['show_date']
            if current_date in dates:
                date_cb.set(current_date)
            else:
                # Nếu ngày không trong list (quá khứ hoặc xa), vẫn set được
                date_cb.set(current_date)
        except:
            date_cb.set(dates[0])
        
        date_cb.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            parent,
            text="⏰ Giờ chiếu",
            font=("Segoe UI", 12, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(10, 8))
        
        time_values = [f"{h:02d}:{m:02d}" for h in range(8, 24) for m in [0, 15, 30, 45]]
        time_cb = ctk.CTkComboBox(
            parent,
            values=time_values,
            height=40,
            font=("Segoe UI", 12),
            border_color="#2B547E",
            border_width=1
        )
        
        try:
            current_time = showtime['show_time']
            if current_time in time_values:
                time_cb.set(current_time)
            else:
                time_cb.set(current_time)  # Set giá trị hiện tại dù không trong list
        except:
            time_cb.set("10:00")
        
        time_cb.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            parent,
            text="💰 Giá vé",
            font=("Segoe UI", 12, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", pady=(10, 8))
        
        price_frame = ctk.CTkFrame(parent, fg_color="transparent")
        price_frame.pack(fill="x", pady=(0, 20))
        
        price_entry = ctk.CTkEntry(
            price_frame,
            placeholder_text="Nhập giá vé...",
            width=200,
            height=40,
            font=("Segoe UI", 12)
        )
        price_entry.pack(side="left", pady=5)
        
        # Set giá hiện tại
        try:
            current_price = showtime.get('price', 60000)
            price_entry.insert(0, str(int(current_price)))
        except:
            price_entry.insert(0, "60000")
        
        ctk.CTkLabel(
            price_frame,
            text="VND",
            font=("Segoe UI", 12),
            text_color="#666"
        ).pack(side="left", padx=10, pady=5)
        
        # Hiển thị thông tin ghế trống
        seats_info_frame = ctk.CTkFrame(parent, fg_color="#e8f4fd", corner_radius=8)
        seats_info_frame.pack(fill="x", pady=(0, 20))
        
        available_seats = showtime.get('available_seats', 0)
        total_seats = showtime.get('total_seats', 0)
        booked_seats = total_seats - available_seats
        
        ctk.CTkLabel(
            seats_info_frame,
            text="💺 Thông tin ghế:",
            font=("Segoe UI", 11, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w", padx=15, pady=(10, 5))
        
        seats_text = f"Tổng: {total_seats} ghế • Đã đặt: {booked_seats} • Còn trống: {available_seats}"
        ctk.CTkLabel(
            seats_info_frame,
            text=seats_text,
            font=("Segoe UI", 10),
            text_color="#666"
        ).pack(anchor="w", padx=15, pady=(0, 10))
        
        btn_frame = ctk.CTkFrame(parent, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        def handle_update():
            screen_text = screen_cb.get().strip()
            
            if screen_text in ["Không có phòng chiếu", "Đang tải...", "Lỗi tải phòng chiếu"]:
                messagebox.showerror("Lỗi", "Vui lòng chọn phòng chiếu hợp lệ!")
                return
            
            try:
                movie_id = int(movie_cb.get().split(" - ")[0])
                screen_id = int(screen_text.split(" - ")[0])
                price = float(price_entry.get().strip())
            except:
                messagebox.showerror("Lỗi", "Dữ liệu không hợp lệ. Vui lòng kiểm tra lại.")
                return
            
            show_date = date_cb.get()
            show_time = time_cb.get()
            
            req_data = {
                "showtime_id": showtime['id'],
                "movie_id": movie_id,
                "screen_id": screen_id,
                "show_date": show_date,
                "show_time": show_time,
                "price": price
            }
            
            try:
                res = self.send_request({"action": "update_showtime", "data": req_data})
                if res and res.get("status") == "success":
                    messagebox.showinfo("✅ Thành công", "Cập nhật suất chiếu thành công.")
                    self._load_showtimes()
                    self._show_showtime_list_tab(self.container)
                else:
                    error_msg = res.get("message", "Không thể cập nhật.") if res else "Lỗi kết nối"
                    messagebox.showerror("Lỗi", error_msg)
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể cập nhật: {e}")
        
        ctk.CTkButton(
            btn_frame,
            text="💾 Lưu thay đổi",
            command=handle_update,
            width=130,
            height=40,
            font=("Segoe UI", 12, "bold"),
            fg_color="#17a2b8",
            hover_color="#138496"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame,
            text="🎫 Xem vé đã đặt",
            command=lambda: self._view_booked_tickets(showtime),
            width=120,
            height=40,
            font=("Segoe UI", 12, "bold"),
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame,
            text="↩️ Quay lại",
            command=lambda: self._show_showtime_list_tab(self.container),
            width=100,
            height=40,
            font=("Segoe UI", 12, "bold"),
            fg_color="#999",
            hover_color="#777"
        ).pack(side="left", padx=5)
    
    def _view_booked_tickets(self, showtime):
        """Hiển thị danh sách vé đã đặt cho suất chiếu"""
        try:
            # Gọi API để lấy danh sách vé đã đặt
            res = self.send_request({"action": "get_showtime_tickets", "data": {"showtime_id": showtime['id']}})
            
            if res and res.get("status") == "success":
                tickets = res.get("data", [])
                self._show_tickets_popup(showtime, tickets)
            else:
                messagebox.showinfo("Thông tin", "Chưa có vé nào được đặt cho suất chiếu này.")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể lấy danh sách vé: {e}")
    
    def _show_tickets_popup(self, showtime, tickets):
        """Hiển thị popup danh sách vé đã đặt"""
        popup = ctk.CTkToplevel()
        popup.title(f"🎫 Vé đã đặt - {showtime.get('movie_title', 'N/A')}")
        popup.geometry("600x500")
        popup.grab_set()
        popup.transient(self.parent)
        
        # Center popup
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (600 // 2)
        y = (popup.winfo_screenheight() // 2) - (500 // 2)
        popup.geometry(f"600x500+{x}+{y}")
        
        header_frame = ctk.CTkFrame(popup, fg_color="#2B547E")
        header_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            header_frame,
            text=f"🎫 Vé đã đặt - {showtime.get('movie_title', 'N/A')}",
            font=("Segoe UI", 16, "bold"),
            text_color="white"
        ).pack(pady=15)
        
        info_frame = ctk.CTkFrame(popup, fg_color="transparent")
        info_frame.pack(fill="x", padx=20, pady=10)
        
        showtime_info = f"🕒 {showtime.get('show_date', 'N/A')} {showtime.get('show_time', 'N/A')} • 🎭 {showtime.get('screen_name', 'N/A')}"
        ctk.CTkLabel(
            info_frame,
            text=showtime_info,
            font=("Segoe UI", 12),
            text_color="#666"
        ).pack(anchor="w")
        
        tickets_count = f"Tổng số vé: {len(tickets)}"
        ctk.CTkLabel(
            info_frame,
            text=tickets_count,
            font=("Segoe UI", 12, "bold"),
            text_color="#28a745"
        ).pack(anchor="w", pady=(5, 0))
        
        # Danh sách vé
        list_frame = ctk.CTkScrollableFrame(popup, fg_color="transparent", height=300)
        list_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        if not tickets:
            ctk.CTkLabel(
                list_frame,
                text="📭 Chưa có vé nào được đặt",
                font=("Segoe UI", 13),
                text_color="#999"
            ).pack(expand=True, pady=50)
        else:
            for ticket in tickets:
                ticket_card = ctk.CTkFrame(list_frame, fg_color="#f8f9fa", corner_radius=8)
                ticket_card.pack(fill="x", pady=5, padx=5)
                
                ticket_frame = ctk.CTkFrame(ticket_card, fg_color="transparent")
                ticket_frame.pack(fill="x", padx=15, pady=10)
                
                # Thông tin vé
                customer_name = ticket.get('customer_name', 'N/A')
                seat_number = ticket.get('seat_number', 'N/A')
                status = ticket.get('status', 'pending')
                
                ctk.CTkLabel(
                    ticket_frame,
                    text=f"👤 {customer_name}",
                    font=("Segoe UI", 12, "bold"),
                    text_color="#2B547E",
                    anchor="w"
                ).pack(anchor="w")
                
                ctk.CTkLabel(
                    ticket_frame,
                    text=f"💺 Ghế {seat_number} • 🏷️ {status}",
                    font=("Segoe UI", 11),
                    text_color="#666",
                    anchor="w"
                ).pack(anchor="w", pady=(3, 0))
                
                booking_time = ticket.get('booking_time', '')
                if booking_time:
                    ctk.CTkLabel(
                        ticket_frame,
                        text=f"⏰ {booking_time}",
                        font=("Segoe UI", 10),
                        text_color="#999",
                        anchor="w"
                    ).pack(anchor="w", pady=(3, 0))
        
        # Nút đóng
        ctk.CTkButton(
            popup,
            text="✖ Đóng",
            command=popup.destroy,
            width=100,
            height=35,
            font=("Segoe UI", 12),
            fg_color="#6c757d",
            hover_color="#5a6268"
        ).pack(pady=15)
    
    def _delete_showtime(self, showtime):
        confirm = messagebox.askyesno(
            "Xác nhận xóa",
            f"Bạn có chắc muốn xóa suất chiếu:\n\n🎬 {showtime.get('movie_title', 'N/A')}\n🕒 {showtime.get('show_date', 'N/A')} {showtime.get('show_time', 'N/A')}\n\n⚠️ Hành động này không thể hoàn tác!"
        )
        
        if not confirm:
            return
        
        try:
            res = self.send_request({"action": "delete_showtime", "data": {"showtime_id": showtime['id']}})
            if res and res.get("status") == "success":
                messagebox.showinfo("✅ Thành công", "Đã xóa suất chiếu.")
                self._load_showtimes()
                self.show()
            else:
                error_msg = res.get("message", "Không thể xóa suất chiếu.") if res else "Lỗi kết nối"
                messagebox.showerror("Lỗi", error_msg)
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể xóa: {e}")