import customtkinter as ctk
from tkinter import messagebox
from typing import Callable, Dict, Any, List
import threading


class HomeBookingModule:
    
    def __init__(self, parent_frame, send_request_callback: Callable):
        self.parent = parent_frame
        self.send_request = send_request_callback
        
        self.movies: List[Dict] = []
        self.selected_movie = None
        self.selected_showtime = None
        self.selected_seats = []
        self.current_step = "search"
        
        self.back_callback = None  
        
    def show(self):
        """Hiển thị trang chủ"""
        self.parent.clear_content()
        self._load_movies()
        self.parent.after(0, self._show_movie_list)
    
    def _load_movies(self):
        """Lấy danh sách phim đang chiếu"""
        try:
            response = self.send_request({"action": "get_movies_list"})
            if response and response.get("status") == "success":
                self.movies = [m for m in response.get("data", []) if m.get("status") == "showing"]
            else:
                self.movies = []
        except Exception as e:
            print(f"❌ Lỗi khi lấy danh sách phim: {e}")
            self.movies = []
    
    def _show_movie_list(self):
        """Hiển thị danh sách phim"""
        self.current_step = "movie_list"
        self.parent.clear_content()
        
        header = ctk.CTkFrame(self.parent.content, fg_color="transparent")
        header.pack(fill="x", pady=20, padx=40)
        
        ctk.CTkLabel(
            header,
            text="🎬 PHIM ĐANG CHIẾU",
            font=("Segoe UI", 24, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            header,
            text="Chọn phim bạn muốn xem",
            font=("Segoe UI", 12),
            text_color="#666"
        ).pack(anchor="w", pady=(5, 0))
        
        if not self.movies:
            ctk.CTkLabel(
                self.parent.content,
                text="⚠️ Không có phim nào đang chiếu.",
                text_color="#d9534f",
                font=("Segoe UI", 13)
            ).pack(pady=30)
            return
        
        # Grid layout cho danh sách phim
        movies_frame = ctk.CTkScrollableFrame(self.parent.content, fg_color="transparent")
        movies_frame.pack(fill="both", expand=True, padx=40, pady=10)
        
        # Tạo grid 3 cột
        for idx, movie in enumerate(self.movies):
            row = idx // 3
            col = idx % 3
            
            movie_card = ctk.CTkFrame(movies_frame, fg_color="white", corner_radius=10, width=250, height=400)
            movie_card.grid(row=row, column=col, padx=15, pady=15, sticky="nsew")
            
            # Poster (nếu có)
            if movie.get("poster_url"):
                # TODO: Load image từ URL
                pass
            else:
                ctk.CTkLabel(
                    movie_card,
                    text="🎬",
                    font=("Segoe UI", 48)
                ).pack(pady=(20, 10))
            
            # Tên phim
            ctk.CTkLabel(
                movie_card,
                text=movie.get("title", "N/A"),
                font=("Segoe UI", 14, "bold"),
                text_color="#2B547E",
                wraplength=220
            ).pack(pady=(10, 5), padx=10)
            
            # Thông tin phim
            info_frame = ctk.CTkFrame(movie_card, fg_color="transparent")
            info_frame.pack(fill="x", padx=15, pady=5)
            
            ctk.CTkLabel(
                info_frame,
                text=f"⏱️ {movie.get('duration', 'N/A')} phút",
                font=("Segoe UI", 10),
                text_color="#666"
            ).pack(anchor="w")
            
            ctk.CTkLabel(
                info_frame,
                text=f"🎭 {movie.get('rating', 'N/A')}",
                font=("Segoe UI", 10),
                text_color="#666"
            ).pack(anchor="w")
            
            # Nút chọn phim
            ctk.CTkButton(
                movie_card,
                text="🎫 Đặt vé",
                command=lambda m=movie: self._select_movie(m),
                fg_color="#28a745",
                hover_color="#218838",
                width=200,
                height=35,
                corner_radius=8,
                font=("Segoe UI", 12, "bold")
            ).pack(pady=15)
        
        # Configure grid weights
        for i in range(3):
            movies_frame.grid_columnconfigure(i, weight=1)
    
    def _select_movie(self, movie: Dict):
        """Chọn phim và hiển thị suất chiếu"""
        self.selected_movie = movie
        self._show_showtimes()
    
    def _show_showtimes(self):
        """Hiển thị danh sách suất chiếu của phim đã chọn"""
        self.current_step = "showtimes"
        self.parent.clear_content()
        
        # Header
        header = ctk.CTkFrame(self.parent.content, fg_color="transparent")
        header.pack(fill="x", pady=20, padx=40)
        
        # ✅ Nút quay lại THÔNG MINH
        if self.back_callback:
            # User đến từ trang "Phim đang chiếu" → Quay về đó
            ctk.CTkButton(
                header,
                text="← Quay lại Phim đang chiếu",
                command=self.back_callback,  # ← Gọi callback
                width=200,
                height=35,
                fg_color="#6c757d",
                hover_color="#5a6268",
                font=("Segoe UI", 12, "bold")
            ).pack(side="left")
        else:
            # User đến từ Trang chủ → Quay về danh sách phim trong module
            ctk.CTkButton(
                header,
                text="← Quay lại",
                command=self._show_movie_list,  # ← Default behavior
                width=100,
                height=35,
                fg_color="#6c757d",
                hover_color="#5a6268"
            ).pack(side="left")
        
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left", padx=20)
        
        ctk.CTkLabel(
            title_frame,
            text=f"🎬 {self.selected_movie.get('title', 'N/A')}",
            font=("Segoe UI", 20, "bold"),
            text_color="#2B547E"
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            title_frame,
            text="Chọn suất chiếu",
            font=("Segoe UI", 12),
            text_color="#666"
        ).pack(anchor="w")
        
        # Loading indicator
        loading = ctk.CTkLabel(
            self.parent.content,
            text="⏳ Đang tải suất chiếu...",
            font=("Segoe UI", 14),
            text_color="#FF9800"
        )
        loading.pack(pady=50)
        
        # Lấy suất chiếu
        def load_showtimes():
            try:
                response = self.send_request({
                    "action": "get_showtimes_list"
                })
                
                # Destroy loading
                try:
                    if loading.winfo_exists():
                        self.parent.after(0, lambda: loading.destroy())
                except:
                    pass
                
                if response and response.get("status") == "success":
                    all_showtimes = response.get("data", [])
                    
                    # Lọc suất chiếu của phim này
                    movie_showtimes = [
                        s for s in all_showtimes 
                        if s.get("movie_id") == self.selected_movie["id"]
                    ]
                    
                    # Hiển thị
                    self.parent.after(0, lambda: self._display_showtimes(movie_showtimes))
                else:
                    error_msg = response.get("message", "Không thể tải suất chiếu") if response else "Lỗi kết nối"
                    self.parent.after(0, lambda: self._show_error(error_msg))
                    
            except Exception as e:
                print(f"❌ Lỗi: {e}")
                import traceback
                traceback.print_exc()
                self.parent.after(0, lambda: self._show_error(str(e)))
        
        # Load async
        import threading
        threading.Thread(target=load_showtimes, daemon=True).start()

    def _show_error(self, error_msg):
        """Hiển thị lỗi khi không tải được suất chiếu"""
        error_frame = ctk.CTkFrame(self.parent.content, fg_color="transparent")
        error_frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(
            error_frame,
            text="❌",
            font=("Segoe UI", 60)
        ).pack(pady=(50, 20))
        
        ctk.CTkLabel(
            error_frame,
            text="Không thể tải suất chiếu",
            font=("Segoe UI", 16, "bold"),
            text_color="#dc3545"
        ).pack()
        
        ctk.CTkLabel(
            error_frame,
            text=error_msg,
            font=("Segoe UI", 12),
            text_color="#666"
        ).pack(pady=10)
        
        # Nút quay lại
        if self.back_callback:
            ctk.CTkButton(
                error_frame,
                text="← Quay lại Phim đang chiếu",
                command=self.back_callback,
                fg_color="#6c757d",
                hover_color="#5a6268",
                width=200
            ).pack(pady=(10, 5))
        
        ctk.CTkButton(
            error_frame,
            text="🔄 Thử lại",
            command=self._show_showtimes,
            fg_color="#2196F3",
            hover_color="#1976D2"
        ).pack(pady=5)

    def _display_showtimes(self, showtimes: List[Dict]):
        """Hiển thị danh sách suất chiếu theo ngày"""
        if not showtimes:
            empty_frame = ctk.CTkFrame(self.parent.content, fg_color="transparent")
            empty_frame.pack(fill="both", expand=True)
            
            ctk.CTkLabel(
                empty_frame,
                text="📅",
                font=("Segoe UI", 60),
                text_color="#BDBDBD"
            ).pack(pady=(50, 20))
            
            ctk.CTkLabel(
                empty_frame,
                text="⚠️ Chưa có suất chiếu nào cho phim này",
                text_color="#1A1A1A",
                font=("Segoe UI", 16, "bold")
            ).pack()
            
            ctk.CTkLabel(
                empty_frame,
                text="Vui lòng chọn phim khác hoặc quay lại sau",
                text_color="#666666",
                font=("Segoe UI", 12)
            ).pack(pady=10)
            
            return
        
        # Nhóm suất chiếu theo ngày
        showtimes_by_date = {}
        for st in showtimes:
            date = st.get("show_date", "N/A")
            if date not in showtimes_by_date:
                showtimes_by_date[date] = []
            showtimes_by_date[date].append(st)
        
        # Sắp xếp theo ngày
        sorted_dates = sorted(showtimes_by_date.keys())
        
        # Container với scroll
        showtimes_frame = ctk.CTkScrollableFrame(
            self.parent.content, 
            fg_color="transparent",
            scrollbar_button_color="#cbd5e1",
            scrollbar_button_hover_color="#94a3b8"
        )
        showtimes_frame.pack(fill="both", expand=True, padx=40, pady=10)
        
        for date in sorted_dates:
            # Header ngày
            date_header = ctk.CTkFrame(showtimes_frame, fg_color="white", corner_radius=10)
            date_header.pack(fill="x", pady=(15, 10))
            
            ctk.CTkLabel(
                date_header,
                text=f"📅 {date}",
                font=("Segoe UI", 16, "bold"),
                text_color="#2B547E"
            ).pack(pady=12, padx=20, anchor="w")
            
            # Grid các suất chiếu trong ngày
            times_frame = ctk.CTkFrame(showtimes_frame, fg_color="transparent")
            times_frame.pack(fill="x", pady=(0, 10))
            
            for idx, showtime in enumerate(showtimes_by_date[date]):
                col = idx % 4  # 4 cột
                row = idx // 4
                
                # Card suất chiếu
                showtime_card = ctk.CTkFrame(
                    times_frame, 
                    fg_color="white", 
                    corner_radius=12,
                    border_width=2,
                    border_color="#E0E0E0"
                )
                showtime_card.grid(row=row, column=col, padx=10, pady=10, sticky="ew")
                
                info = ctk.CTkFrame(showtime_card, fg_color="transparent")
                info.pack(padx=15, pady=12)
                
                # Giờ chiếu
                ctk.CTkLabel(
                    info,
                    text=showtime.get("show_time", "N/A"),
                    font=("Segoe UI", 18, "bold"),
                    text_color="#2B547E"
                ).pack()
                
                # Phòng chiếu
                ctk.CTkLabel(
                    info,
                    text=f"🎭 {showtime.get('screen_name', 'N/A')}",
                    font=("Segoe UI", 11),
                    text_color="#666"
                ).pack(pady=(5, 0))
                
                # Rạp chiếu (nếu có)
                if showtime.get('cinema_name'):
                    ctk.CTkLabel(
                        info,
                        text=f"🏢 {showtime.get('cinema_name', 'N/A')}",
                        font=("Segoe UI", 10),
                        text_color="#999"
                    ).pack()
                
                # Ghế trống với màu động
                available = showtime.get("available_seats", 0)
                total = showtime.get("total_seats", 0)
                
                if total > 0:
                    percent = (available / total) * 100
                    if percent > 50:
                        seat_color = "#28a745"  # Xanh
                        seat_bg = "#d4edda"
                    elif percent > 0:
                        seat_color = "#ffc107"  # Vàng
                        seat_bg = "#fff3cd"
                    else:
                        seat_color = "#dc3545"  # Đỏ
                        seat_bg = "#f8d7da"
                else:
                    seat_color = "#6c757d"
                    seat_bg = "#e2e3e5"
                
                seat_frame = ctk.CTkFrame(info, fg_color=seat_bg, corner_radius=6)
                seat_frame.pack(pady=(8, 0), fill="x")
                
                ctk.CTkLabel(
                    seat_frame,
                    text=f"💺 {available}/{total} ghế",
                    font=("Segoe UI", 11, "bold"),
                    text_color=seat_color
                ).pack(pady=6)
                
                # Giá vé
                price_frame = ctk.CTkFrame(info, fg_color="#FFF9C4", corner_radius=6)
                price_frame.pack(pady=(5, 0), fill="x")
                
                ctk.CTkLabel(
                    price_frame,
                    text=f"💰 {int(showtime.get('price', 0)):,}₫",
                    font=("Segoe UI", 12, "bold"),
                    text_color="#F57F17"
                ).pack(pady=6)
                
                # Nút chọn
                btn_state = "normal" if available > 0 else "disabled"
                btn_color = "#28a745" if available > 0 else "#6c757d"
                btn_hover = "#218838" if available > 0 else "#5a6268"
                btn_text = "Chọn suất này" if available > 0 else "Hết chỗ"
                
                ctk.CTkButton(
                    showtime_card,
                    text=btn_text,
                    command=lambda s=showtime: self._select_showtime(s),
                    fg_color=btn_color,
                    hover_color=btn_hover,
                    width=140,
                    height=36,
                    corner_radius=8,
                    state=btn_state,
                    font=("Segoe UI", 12, "bold")
                ).pack(pady=(0, 12))
            
            # Configure grid weights
            for i in range(4):
                times_frame.grid_columnconfigure(i, weight=1)

    def _show_error(self, error_msg):
        """Hiển thị lỗi khi không tải được suất chiếu"""
        error_frame = ctk.CTkFrame(self.parent.content, fg_color="transparent")
        error_frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(
            error_frame,
            text="❌",
            font=("Segoe UI", 60)
        ).pack(pady=(50, 20))
        
        ctk.CTkLabel(
            error_frame,
            text="Không thể tải suất chiếu",
            font=("Segoe UI", 16, "bold"),
            text_color="#dc3545"
        ).pack()
        
        ctk.CTkLabel(
            error_frame,
            text=error_msg,
            font=("Segoe UI", 12),
            text_color="#666"
        ).pack(pady=10)
        
        ctk.CTkButton(
            error_frame,
            text="🔄 Thử lại",
            command=self._show_showtimes,
            fg_color="#2196F3",
            hover_color="#1976D2"
        ).pack(pady=20)
    
    def _select_showtime(self, showtime: Dict):
        """Chọn suất chiếu và chuyển sang chọn ghế"""
        self.selected_showtime = showtime
        
        # Gọi UI chọn ghế (cần tạo riêng)
        self.parent.booking_data = {
            "movie": self.selected_movie,
            "showtime": self.selected_showtime
        }
        
        # Import và gọi UI chọn ghế
        from ui_tickets import show_seat_selection
        show_seat_selection(self.parent, showtime)