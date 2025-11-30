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
        
        ctk.CTkButton(
            header,
            text="← Quay lại",
            command=self._show_movie_list,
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
        
        # Lấy suất chiếu
        try:
            response = self.send_request({
                "action": "get_showtimes_list"
            })
            
            if response and response.get("status") == "success":
                all_showtimes = response.get("data", [])
                # Lọc suất chiếu của phim này
                movie_showtimes = [
                    s for s in all_showtimes 
                    if s.get("movie_id") == self.selected_movie["id"]
                ]
                
                self._display_showtimes(movie_showtimes)
            else:
                ctk.CTkLabel(
                    self.parent.content,
                    text="❌ Không thể tải suất chiếu",
                    text_color="#d9534f"
                ).pack(pady=20)
                
        except Exception as e:
            print(f"❌ Lỗi: {e}")
            ctk.CTkLabel(
                self.parent.content,
                text=f"❌ Lỗi: {e}",
                text_color="#d9534f"
            ).pack(pady=20)
    
    def _display_showtimes(self, showtimes: List[Dict]):
        """Hiển thị danh sách suất chiếu theo ngày"""
        if not showtimes:
            ctk.CTkLabel(
                self.parent.content,
                text="⚠️ Chưa có suất chiếu nào cho phim này.",
                text_color="#d9534f",
                font=("Segoe UI", 13)
            ).pack(pady=30)
            return
        
        # Nhóm suất chiếu theo ngày
        from datetime import datetime
        showtimes_by_date = {}
        for st in showtimes:
            date = st.get("show_date", "N/A")
            if date not in showtimes_by_date:
                showtimes_by_date[date] = []
            showtimes_by_date[date].append(st)
        
        # Sắp xếp theo ngày
        sorted_dates = sorted(showtimes_by_date.keys())
        
        showtimes_frame = ctk.CTkScrollableFrame(self.parent.content, fg_color="transparent")
        showtimes_frame.pack(fill="both", expand=True, padx=40, pady=10)
        
        for date in sorted_dates:
            # Ngày
            date_label = ctk.CTkLabel(
                showtimes_frame,
                text=f"📅 {date}",
                font=("Segoe UI", 16, "bold"),
                text_color="#2B547E"
            )
            date_label.pack(anchor="w", pady=(15, 10))
            
            # Các suất chiếu trong ngày
            times_frame = ctk.CTkFrame(showtimes_frame, fg_color="transparent")
            times_frame.pack(fill="x", pady=(0, 10))
            
            for idx, showtime in enumerate(showtimes_by_date[date]):
                col = idx % 4  # 4 cột
                row = idx // 4
                
                showtime_btn = ctk.CTkFrame(times_frame, fg_color="white", corner_radius=8)
                showtime_btn.grid(row=row, column=col, padx=10, pady=10, sticky="ew")
                
                info = ctk.CTkFrame(showtime_btn, fg_color="transparent")
                info.pack(padx=15, pady=12)
                
                # Giờ chiếu
                ctk.CTkLabel(
                    info,
                    text=showtime.get("show_time", "N/A"),
                    font=("Segoe UI", 16, "bold"),
                    text_color="#2B547E"
                ).pack()
                
                # Phòng chiếu
                ctk.CTkLabel(
                    info,
                    text=f"🎭 {showtime.get('screen_name', 'N/A')}",
                    font=("Segoe UI", 10),
                    text_color="#666"
                ).pack()
                
                # Ghế trống
                available = showtime.get("available_seats", 0)
                total = showtime.get("total_seats", 0)
                
                seat_color = "#28a745" if available > total * 0.5 else "#ffc107" if available > 0 else "#dc3545"
                
                ctk.CTkLabel(
                    info,
                    text=f"💺 {available}/{total}",
                    font=("Segoe UI", 10),
                    text_color=seat_color
                ).pack()
                
                # Giá
                ctk.CTkLabel(
                    info,
                    text=f"{int(showtime.get('price', 0)):,}₫",
                    font=("Segoe UI", 11, "bold"),
                    text_color="#FF6B35"
                ).pack(pady=(5, 0))
                
                # Nút chọn
                ctk.CTkButton(
                    showtime_btn,
                    text="Chọn",
                    command=lambda s=showtime: self._select_showtime(s),
                    fg_color="#28a745" if available > 0 else "#6c757d",
                    hover_color="#218838" if available > 0 else "#5a6268",
                    width=120,
                    height=32,
                    state="normal" if available > 0 else "disabled"
                ).pack(pady=(0, 10))
            
            # Configure grid
            for i in range(4):
                times_frame.grid_columnconfigure(i, weight=1)
    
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