import customtkinter as ctk
from tkinter import messagebox
import threading


def show_manage_movies_ui(app):
    app.clear_content()
    
    main_container = ctk.CTkFrame(app.content, fg_color="#F5F7FA", corner_radius=0)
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
        text="🎥 QUẢN LÝ PHIM",
        font=("Segoe UI", 28, "bold"),
        text_color="#1A1A1A"
    ).pack(side="left", fill="x", expand=True)
    
    ctk.CTkButton(
        header_top,
        text="➕ Thêm phim",
        command=lambda: _show_add_movie_form(app),
        width=120,
        height=40,
        fg_color="#28A745",
        hover_color="#20C997",
        font=("Segoe UI", 12, "bold"),
        text_color="white"
    ).pack(side="right", padx=(10, 0))
    
    ctk.CTkButton(
        header_top,
        text="🔄 Làm mới",
        command=lambda: show_manage_movies_ui(app),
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
    
    def load_movies():
        try:
            response = app.send_request({"action": "get_movies_list"})
            
            if response and response.get("status") == "success":
                movies = response.get("data", [])
                app.after(0, lambda: _display_movies_management(app, main_container, movies, loading))
            else:
                error_msg = response.get("message", "Không thể tải danh sách phim") if response else "Lỗi kết nối"
                app.after(0, lambda: app._show_error(loading, error_msg))
        except Exception as e:
            app.after(0, lambda: app._show_error(loading, str(e)))
    
    threading.Thread(target=load_movies, daemon=True).start()


def _display_movies_management(app, parent, movies, loading_label):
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
            text="Chưa có phim nào",
            font=("Segoe UI", 20, "bold"),
            text_color="#1A1A1A"
        ).pack()
        
        ctk.CTkLabel(
            empty_frame,
            text="Nhấn nút 'Thêm phim' để thêm phim mới",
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
    
    showing = len([m for m in movies if m.get('status') == 'showing'])
    coming = len([m for m in movies if m.get('status') == 'coming_soon'])
    ended = len([m for m in movies if m.get('status') == 'ended'])
    
    stat_items = [
        ("🎬 Đang chiếu", showing, "#2196F3"),
        ("📅 Sắp ra mắt", coming, "#FF9800"),
        ("✅ Đã kết thúc", ended, "#4CAF50")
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
    
    for movie in movies:
        _create_movie_management_card(app, scroll_frame, movie)


def _create_movie_management_card(app, parent, movie):
    card = ctk.CTkFrame(parent, fg_color="#FFFFFF", corner_radius=15,
                       border_width=2, border_color="#E0E0E0")
    card.pack(fill="x", padx=5, pady=10)
    
    header = ctk.CTkFrame(card, fg_color="#F8F9FA", corner_radius=13)
    header.pack(fill="x", padx=2, pady=2)
    
    header_content = ctk.CTkFrame(header, fg_color="transparent")
    header_content.pack(fill="x", padx=20, pady=12)
    
    title_section = ctk.CTkFrame(header_content, fg_color="transparent")
    title_section.pack(side="left", fill="x", expand=True)
    
    ctk.CTkLabel(
        title_section,
        text=f"🎬 {movie.get('title', 'N/A')}",
        font=("Segoe UI", 18, "bold"),
        anchor="w"
    ).pack(side="left", fill="x", expand=True)
    
    status = movie.get('status', 'showing')
    status_config = {
        "showing": ("#4CAF50", "🎬 Đang chiếu"),
        "coming_soon": ("#FF9800", "📅 Sắp ra mắt"),
        "ended": ("#9E9E9E", "✅ Đã kết thúc")
    }
    
    color, text = status_config.get(status, ("#9E9E9E", status))
    
    status_badge = ctk.CTkFrame(header_content, fg_color=color, corner_radius=8)
    status_badge.pack(side="right", padx=(10, 0))
    ctk.CTkLabel(
        status_badge,
        text=text,
        font=("Segoe UI", 12, "bold"),
        text_color="white"
    ).pack(padx=12, pady=6)
    
    info_frame = ctk.CTkFrame(card, fg_color="transparent")
    info_frame.pack(fill="both", expand=True, padx=20, pady=15)
    
    genre = movie.get('genre', 'N/A')
    ctk.CTkLabel(
        info_frame,
        text=f"📁 Thể loại: {genre}",
        font=("Segoe UI", 12),
        text_color="#666666",
        anchor="w"
    ).pack(fill="x", pady=3)
    
    duration = movie.get('duration', 'N/A')
    ctk.CTkLabel(
        info_frame,
        text=f"⏱️ Thời lượng: {duration} phút",
        font=("Segoe UI", 12),
        text_color="#666666",
        anchor="w"
    ).pack(fill="x", pady=3)
    
    director = movie.get('director', 'N/A')
    ctk.CTkLabel(
        info_frame,
        text=f"🎥 Đạo diễn: {director}",
        font=("Segoe UI", 12),
        text_color="#666666",
        anchor="w"
    ).pack(fill="x", pady=3)
    
    release_date = movie.get('release_date', 'N/A')
    ctk.CTkLabel(
        info_frame,
        text=f"📅 Ngày phát hành: {release_date}",
        font=("Segoe UI", 12),
        text_color="#666666",
        anchor="w"
    ).pack(fill="x", pady=3)
    
    description = movie.get('description', '')
    if description:
        desc_text = description[:100] + "..." if len(description) > 100 else description
        ctk.CTkLabel(
            info_frame,
            text=f"📝 {desc_text}",
            font=("Segoe UI", 11),
            text_color="#999999",
            wraplength=700,
            justify="left"
        ).pack(fill="x", pady=(10, 5))
    
    btn_frame = ctk.CTkFrame(card, fg_color="transparent")
    btn_frame.pack(fill="x", padx=20, pady=(0, 15))
    
    ctk.CTkButton(
        btn_frame,
        text="✏️ Sửa",
        font=("Segoe UI", 11, "bold"),
        fg_color="#2196F3",
        hover_color="#1976D2",
        text_color="white",
        height=32,
        corner_radius=8,
        command=lambda m=movie: _show_edit_movie_form(app, m)
    ).pack(side="left", padx=(0, 10), fill="x", expand=True)
    
    ctk.CTkButton(
        btn_frame,
        text="🗑️ Xóa",
        font=("Segoe UI", 11, "bold"),
        fg_color="#F44336",
        hover_color="#D32F2F",
        text_color="white",
        height=32,
        corner_radius=8,
        command=lambda m=movie: _delete_movie(app, m.get('id'))
    ).pack(side="left", fill="x", expand=True)


def _show_add_movie_form(app):
    add_window = ctk.CTkToplevel(app)
    add_window.title("➕ Thêm phim mới")
    add_window.geometry("700x850")
    add_window.resizable(True, True)
    add_window.grab_set()
    add_window.minsize(600, 700)
    
    main_frame = ctk.CTkFrame(add_window, fg_color="#F5F7FA")
    main_frame.pack(fill="both", expand=True)
    
    header = ctk.CTkFrame(main_frame, fg_color="#2196F3", height=80, corner_radius=0)
    header.pack(fill="x")
    header.pack_propagate(False)
    
    header_content = ctk.CTkFrame(header, fg_color="transparent")
    header_content.pack(fill="x", padx=20)
    
    ctk.CTkLabel(
        header_content,
        text="➕ Thêm phim mới",
        font=("Segoe UI", 26, "bold"),
        text_color="white"
    ).pack(side="left", pady=22)
    
    zoom_frame = ctk.CTkFrame(header_content, fg_color="transparent")
    zoom_frame.pack(side="right", pady=22)
    
    current_width = [700]
    current_height = [850]
    
    def zoom_in():
        current_width[0] = min(1200, current_width[0] + 100)
        current_height[0] = min(1000, current_height[0] + 100)
        add_window.geometry(f"{current_width[0]}x{current_height[0]}")
    
    def zoom_out():
        current_width[0] = max(600, current_width[0] - 100)
        current_height[0] = max(700, current_height[0] - 100)
        add_window.geometry(f"{current_width[0]}x{current_height[0]}")
    
    ctk.CTkButton(
        zoom_frame,
        text="🔍+",
        font=("Segoe UI", 14, "bold"),
        width=45,
        height=35,
        fg_color="#1976D2",
        hover_color="#1565C0",
        corner_radius=6,
        command=zoom_in
    ).pack(side="left", padx=3)
    
    ctk.CTkButton(
        zoom_frame,
        text="🔍−",
        font=("Segoe UI", 14, "bold"),
        width=45,
        height=35,
        fg_color="#1976D2",
        hover_color="#1565C0",
        corner_radius=6,
        command=zoom_out
    ).pack(side="left", padx=3)
    
    scroll = ctk.CTkScrollableFrame(
        main_frame,
        fg_color="transparent",
        scrollbar_button_color="#cbd5e1",
        scrollbar_button_hover_color="#94a3b8"
    )
    scroll.pack(fill="both", expand=True, padx=25, pady=20)
    
    fields = {}
    
    section1 = ctk.CTkFrame(scroll, fg_color="white", corner_radius=12, border_width=1, border_color="#E0E0E0")
    section1.pack(fill="x", pady=(0, 15))
    
    ctk.CTkLabel(
        section1,
        text="📋 Thông tin cơ bản",
        font=("Segoe UI", 16, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(padx=20, pady=(15, 10), anchor="w")
    
    content1 = ctk.CTkFrame(section1, fg_color="white")
    content1.pack(fill="x", padx=20, pady=(0, 15))
    
    ctk.CTkLabel(content1, text="Tên phim *", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["title"] = ctk.CTkEntry(content1, placeholder_text="VD: Avengers: Endgame", font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["title"].pack(fill="x", pady=(0, 10))
    
    ctk.CTkLabel(content1, text="Mô tả", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["description"] = ctk.CTkTextbox(content1, height=90, font=("Segoe UI", 11), border_width=2, border_color="#E0E0E0")
    fields["description"].pack(fill="x", pady=(0, 10))
    
    section2 = ctk.CTkFrame(scroll, fg_color="white", corner_radius=12, border_width=1, border_color="#E0E0E0")
    section2.pack(fill="x", pady=(0, 15))
    
    ctk.CTkLabel(
        section2,
        text="📊 Chi tiết phim",
        font=("Segoe UI", 16, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(padx=20, pady=(15, 10), anchor="w")
    
    content2 = ctk.CTkFrame(section2, fg_color="white")
    content2.pack(fill="x", padx=20, pady=(0, 15))
    
    row1 = ctk.CTkFrame(content2, fg_color="transparent")
    row1.pack(fill="x", pady=(0, 10))
    
    left_col = ctk.CTkFrame(row1, fg_color="transparent")
    left_col.pack(side="left", fill="x", expand=True, padx=(0, 10))
    ctk.CTkLabel(left_col, text="Thời lượng (phút) *", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(0, 3))
    fields["duration"] = ctk.CTkEntry(left_col, placeholder_text="120", font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["duration"].pack(fill="x")
    
    right_col = ctk.CTkFrame(row1, fg_color="transparent")
    right_col.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(right_col, text="Xếp hạng *", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(0, 3))
    rating_var = ctk.StringVar(value="PG-13")
    fields["rating"] = ctk.CTkComboBox(
        right_col,
        values=["G", "PG", "PG-13", "R", "NC-17", "NR"],
        variable=rating_var,
        font=("Segoe UI", 11),
        height=40,
        border_width=2,
        border_color="#E0E0E0",
        button_color="#2196F3",
        button_hover_color="#1976D2",
        dropdown_fg_color="white",
        state="readonly"
    )
    fields["rating"].pack(fill="x")
    
    ctk.CTkLabel(content2, text="Ngày phát hành * (YYYY-MM-DD)", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["release_date"] = ctk.CTkEntry(content2, placeholder_text="2024-12-25", font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["release_date"].pack(fill="x", pady=(0, 10))
    
    section3 = ctk.CTkFrame(scroll, fg_color="white", corner_radius=12, border_width=1, border_color="#E0E0E0")
    section3.pack(fill="x", pady=(0, 15))
    
    ctk.CTkLabel(
        section3,
        text="🎬 Đoàn làm phim",
        font=("Segoe UI", 16, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(padx=20, pady=(15, 10), anchor="w")
    
    content3 = ctk.CTkFrame(section3, fg_color="white")
    content3.pack(fill="x", padx=20, pady=(0, 15))
    
    ctk.CTkLabel(content3, text="Đạo diễn", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["director"] = ctk.CTkEntry(content3, placeholder_text="VD: Russo Brothers", font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["director"].pack(fill="x", pady=(0, 10))
    
    ctk.CTkLabel(content3, text="Diễn viên", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["cast"] = ctk.CTkEntry(content3, placeholder_text="VD: Robert Downey Jr., Chris Evans", font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["cast"].pack(fill="x", pady=(0, 10))
    
    section4 = ctk.CTkFrame(scroll, fg_color="white", corner_radius=12, border_width=1, border_color="#E0E0E0")
    section4.pack(fill="x", pady=(0, 15))
    
    ctk.CTkLabel(
        section4,
        text="⚙️ Cài đặt",
        font=("Segoe UI", 16, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(padx=20, pady=(15, 10), anchor="w")
    
    content4 = ctk.CTkFrame(section4, fg_color="white")
    content4.pack(fill="x", padx=20, pady=(0, 15))
    
    ctk.CTkLabel(content4, text="Trạng thái *", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    status_var = ctk.StringVar(value="showing")
    status_combo = ctk.CTkComboBox(
        content4,
        values=["showing", "coming_soon", "ended"],
        variable=status_var,
        font=("Segoe UI", 11),
        height=40,
        border_width=2,
        border_color="#E0E0E0",
        button_color="#2196F3",
        button_hover_color="#1976D2",
        dropdown_fg_color="white",
        state="readonly"
    )
    status_combo.pack(fill="x", pady=(0, 5))
    
    def validate_and_submit():
        data = {}
        
        for key, entry in fields.items():
            if key == "description":
                data[key] = entry.get("1.0", "end").strip()
            elif key == "rating":
                data[key] = entry.get()
            else:
                data[key] = entry.get().strip()
        
        data["status"] = status_var.get()
        
        if not data.get("title"):
            messagebox.showerror("Lỗi xác thực", "❌ Vui lòng nhập tên phim!")
            fields["title"].focus()
            return
        
        if not data.get("duration"):
            messagebox.showerror("Lỗi xác thực", "❌ Vui lòng nhập thời lượng phim!")
            fields["duration"].focus()
            return
        
        try:
            duration = int(data["duration"])
            if duration <= 0 or duration > 500:
                messagebox.showerror("Lỗi xác thực", "❌ Thời lượng phải từ 1-500 phút!")
                fields["duration"].focus()
                return
            data["duration"] = duration
        except ValueError:
            messagebox.showerror("Lỗi xác thực", "❌ Thời lượng phải là số!")
            fields["duration"].focus()
            return
        
        if not data.get("release_date"):
            messagebox.showerror("Lỗi xác thực", "❌ Vui lòng nhập ngày phát hành!")
            fields["release_date"].focus()
            return
        
        import re
        date_pattern = r'^\d{4}-\d{2}-\d{2}$'
        if not re.match(date_pattern, data["release_date"]):
            messagebox.showerror("Lỗi xác thực", "❌ Ngày phát hành phải theo định dạng YYYY-MM-DD!\nVD: 2024-12-25")
            fields["release_date"].focus()
            return
        
        response = app.send_request({
            "action": "add_movie",
            "data": data
        })
        
        if response.get("status") == "success":
            messagebox.showinfo("Thành công", "✅ Đã thêm phim mới!")
            add_window.destroy()
            show_manage_movies_ui(app)
        else:
            messagebox.showerror("Lỗi", f"❌ {response.get('message', 'Không thể thêm phim')}")
    
    btn_frame = ctk.CTkFrame(main_frame, fg_color="#F5F7FA")
    btn_frame.pack(fill="x", padx=25, pady=(0, 20))
    
    ctk.CTkButton(
        btn_frame,
        text="✅ Thêm phim",
        font=("Segoe UI", 13, "bold"),
        fg_color="#28A745",
        hover_color="#20C997",
        height=45,
        corner_radius=8,
        command=validate_and_submit
    ).pack(side="left", fill="x", expand=True, padx=(0, 8))
    
    ctk.CTkButton(
        btn_frame,
        text="❌ Hủy bỏ",
        font=("Segoe UI", 13, "bold"),
        fg_color="#6C757D",
        hover_color="#5A6268",
        height=45,
        corner_radius=8,
        command=add_window.destroy
    ).pack(side="left", fill="x", expand=True)


def _show_edit_movie_form(app, movie):
    edit_window = ctk.CTkToplevel(app)
    edit_window.title(f"✏️ Chỉnh sửa - {movie.get('title')}")
    edit_window.geometry("700x850")
    edit_window.resizable(True, True)
    edit_window.grab_set()
    edit_window.minsize(600, 700)
    
    main_frame = ctk.CTkFrame(edit_window, fg_color="#F5F7FA")
    main_frame.pack(fill="both", expand=True)
    
    header = ctk.CTkFrame(main_frame, fg_color="#FF9800", height=80, corner_radius=0)
    header.pack(fill="x")
    header.pack_propagate(False)
    
    header_content = ctk.CTkFrame(header, fg_color="transparent")
    header_content.pack(fill="x", padx=20)
    
    ctk.CTkLabel(
        header_content,
        text=f"✏️ Chỉnh sửa: {movie.get('title', 'N/A')}",
        font=("Segoe UI", 24, "bold"),
        text_color="white"
    ).pack(side="left", pady=22)
    
    zoom_frame = ctk.CTkFrame(header_content, fg_color="transparent")
    zoom_frame.pack(side="right", pady=22)
    
    current_width = [700]
    current_height = [850]
    
    def zoom_in():
        current_width[0] = min(1200, current_width[0] + 100)
        current_height[0] = min(1000, current_height[0] + 100)
        edit_window.geometry(f"{current_width[0]}x{current_height[0]}")
    
    def zoom_out():
        current_width[0] = max(600, current_width[0] - 100)
        current_height[0] = max(700, current_height[0] - 100)
        edit_window.geometry(f"{current_width[0]}x{current_height[0]}")
    
    ctk.CTkButton(
        zoom_frame,
        text="🔍+",
        font=("Segoe UI", 14, "bold"),
        width=45,
        height=35,
        fg_color="#F57C00",
        hover_color="#E65100",
        corner_radius=6,
        command=zoom_in
    ).pack(side="left", padx=3)
    
    ctk.CTkButton(
        zoom_frame,
        text="🔍−",
        font=("Segoe UI", 14, "bold"),
        width=45,
        height=35,
        fg_color="#F57C00",
        hover_color="#E65100",
        corner_radius=6,
        command=zoom_out
    ).pack(side="left", padx=3)
    
    scroll = ctk.CTkScrollableFrame(
        main_frame,
        fg_color="transparent",
        scrollbar_button_color="#cbd5e1",
        scrollbar_button_hover_color="#94a3b8"
    )
    scroll.pack(fill="both", expand=True, padx=25, pady=20)
    
    fields = {}
    
    section1 = ctk.CTkFrame(scroll, fg_color="white", corner_radius=12, border_width=1, border_color="#E0E0E0")
    section1.pack(fill="x", pady=(0, 15))
    
    ctk.CTkLabel(
        section1,
        text="📋 Thông tin cơ bản",
        font=("Segoe UI", 16, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(padx=20, pady=(15, 10), anchor="w")
    
    content1 = ctk.CTkFrame(section1, fg_color="white")
    content1.pack(fill="x", padx=20, pady=(0, 15))
    
    ctk.CTkLabel(content1, text="Tên phim *", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["title"] = ctk.CTkEntry(content1, font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["title"].insert(0, movie.get("title", ""))
    fields["title"].pack(fill="x", pady=(0, 10))
    
    ctk.CTkLabel(content1, text="Mô tả", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["description"] = ctk.CTkTextbox(content1, height=90, font=("Segoe UI", 11), border_width=2, border_color="#E0E0E0")
    fields["description"].insert("1.0", movie.get("description", ""))
    fields["description"].pack(fill="x", pady=(0, 10))
    
    section2 = ctk.CTkFrame(scroll, fg_color="white", corner_radius=12, border_width=1, border_color="#E0E0E0")
    section2.pack(fill="x", pady=(0, 15))
    
    ctk.CTkLabel(
        section2,
        text="📊 Chi tiết phim",
        font=("Segoe UI", 16, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(padx=20, pady=(15, 10), anchor="w")
    
    content2 = ctk.CTkFrame(section2, fg_color="white")
    content2.pack(fill="x", padx=20, pady=(0, 15))
    
    row1 = ctk.CTkFrame(content2, fg_color="transparent")
    row1.pack(fill="x", pady=(0, 10))
    
    left_col = ctk.CTkFrame(row1, fg_color="transparent")
    left_col.pack(side="left", fill="x", expand=True, padx=(0, 10))
    ctk.CTkLabel(left_col, text="Thời lượng (phút) *", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(0, 3))
    fields["duration"] = ctk.CTkEntry(left_col, font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["duration"].insert(0, str(movie.get("duration", "")))
    fields["duration"].pack(fill="x")
    
    right_col = ctk.CTkFrame(row1, fg_color="transparent")
    right_col.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(right_col, text="Xếp hạng *", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(0, 3))
    rating_var = ctk.StringVar(value=movie.get("rating", "PG-13"))
    fields["rating"] = ctk.CTkComboBox(
        right_col,
        values=["G", "PG", "PG-13", "R", "NC-17", "NR"],
        variable=rating_var,
        font=("Segoe UI", 11),
        height=40,
        border_width=2,
        border_color="#E0E0E0",
        button_color="#FF9800",
        button_hover_color="#F57C00",
        dropdown_fg_color="white",
        state="readonly"
    )
    fields["rating"].pack(fill="x")
    
    ctk.CTkLabel(content2, text="Ngày phát hành * (YYYY-MM-DD)", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["release_date"] = ctk.CTkEntry(content2, font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    release_date_value = movie.get("release_date", "")
    if release_date_value and hasattr(release_date_value, 'strftime'):
        release_date_value = release_date_value.strftime('%Y-%m-%d')
    fields["release_date"].insert(0, str(release_date_value))
    fields["release_date"].pack(fill="x", pady=(0, 10))
    
    section3 = ctk.CTkFrame(scroll, fg_color="white", corner_radius=12, border_width=1, border_color="#E0E0E0")
    section3.pack(fill="x", pady=(0, 15))
    
    ctk.CTkLabel(
        section3,
        text="🎬 Đoàn làm phim",
        font=("Segoe UI", 16, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(padx=20, pady=(15, 10), anchor="w")
    
    content3 = ctk.CTkFrame(section3, fg_color="white")
    content3.pack(fill="x", padx=20, pady=(0, 15))
    
    ctk.CTkLabel(content3, text="Đạo diễn", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["director"] = ctk.CTkEntry(content3, font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["director"].insert(0, movie.get("director", ""))
    fields["director"].pack(fill="x", pady=(0, 10))
    
    ctk.CTkLabel(content3, text="Diễn viên", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    fields["cast"] = ctk.CTkEntry(content3, font=("Segoe UI", 11), height=40, border_width=2, border_color="#E0E0E0")
    fields["cast"].insert(0, movie.get("cast", ""))
    fields["cast"].pack(fill="x", pady=(0, 10))
    
    section4 = ctk.CTkFrame(scroll, fg_color="white", corner_radius=12, border_width=1, border_color="#E0E0E0")
    section4.pack(fill="x", pady=(0, 15))
    
    ctk.CTkLabel(
        section4,
        text="⚙️ Cài đặt",
        font=("Segoe UI", 16, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(padx=20, pady=(15, 10), anchor="w")
    
    content4 = ctk.CTkFrame(section4, fg_color="white")
    content4.pack(fill="x", padx=20, pady=(0, 15))
    
    ctk.CTkLabel(content4, text="Trạng thái *", font=("Segoe UI", 12, "bold"), text_color="#333", anchor="w").pack(anchor="w", pady=(8, 3))
    status_var = ctk.StringVar(value=movie.get("status", "showing"))
    status_combo = ctk.CTkComboBox(
        content4,
        values=["showing", "coming_soon", "ended"],
        variable=status_var,
        font=("Segoe UI", 11),
        height=40,
        border_width=2,
        border_color="#E0E0E0",
        button_color="#FF9800",
        button_hover_color="#F57C00",
        dropdown_fg_color="white",
        state="readonly"
    )
    status_combo.pack(fill="x", pady=(0, 5))
    
    def validate_and_submit():
        data = {"movie_id": movie.get("id")}
        
        for key, entry in fields.items():
            if key == "description":
                data[key] = entry.get("1.0", "end").strip()
            elif key == "rating":
                data[key] = entry.get()
            else:
                data[key] = entry.get().strip()
        
        data["status"] = status_var.get()
        
        if not data.get("title"):
            messagebox.showerror("Lỗi xác thực", "❌ Vui lòng nhập tên phim!")
            fields["title"].focus()
            return
        
        if not data.get("duration"):
            messagebox.showerror("Lỗi xác thực", "❌ Vui lòng nhập thời lượng phim!")
            fields["duration"].focus()
            return
        
        try:
            duration = int(data["duration"])
            if duration <= 0 or duration > 500:
                messagebox.showerror("Lỗi xác thực", "❌ Thời lượng phải từ 1-500 phút!")
                fields["duration"].focus()
                return
            data["duration"] = duration
        except ValueError:
            messagebox.showerror("Lỗi xác thực", "❌ Thời lượng phải là số!")
            fields["duration"].focus()
            return
        
        if not data.get("release_date"):
            messagebox.showerror("Lỗi xác thực", "❌ Vui lòng nhập ngày phát hành!")
            fields["release_date"].focus()
            return
        
        import re
        date_pattern = r'^\d{4}-\d{2}-\d{2}$'
        if not re.match(date_pattern, data["release_date"]):
            messagebox.showerror("Lỗi xác thực", "❌ Ngày phát hành phải theo định dạng YYYY-MM-DD!\nVD: 2024-12-25")
            fields["release_date"].focus()
            return
        
        response = app.send_request({
            "action": "update_movie",
            "data": data
        })
        
        if response.get("status") == "success":
            messagebox.showinfo("Thành công", "✅ Đã cập nhật phim!")
            edit_window.destroy()
            show_manage_movies_ui(app)
        else:
            messagebox.showerror("Lỗi", f"❌ {response.get('message', 'Không thể cập nhật phim')}")
    
    btn_frame = ctk.CTkFrame(main_frame, fg_color="#F5F7FA")
    btn_frame.pack(fill="x", padx=25, pady=(0, 20))
    
    ctk.CTkButton(
        btn_frame,
        text="✅ Cập nhật",
        font=("Segoe UI", 13, "bold"),
        fg_color="#FF9800",
        hover_color="#F57C00",
        height=45,
        corner_radius=8,
        command=validate_and_submit
    ).pack(side="left", fill="x", expand=True, padx=(0, 8))
    
    ctk.CTkButton(
        btn_frame,
        text="❌ Hủy bỏ",
        font=("Segoe UI", 13, "bold"),
        fg_color="#6C757D",
        hover_color="#5A6268",
        height=45,
        corner_radius=8,
        command=edit_window.destroy
    ).pack(side="left", fill="x", expand=True)


def _delete_movie(app, movie_id):
    confirm = messagebox.askyesno("Xác nhận", "Bạn chắc chắn muốn xóa phim này?")
    if confirm:
        response = app.send_request({
            "action": "delete_movie",
            "data": {"movie_id": movie_id}
        })
        
        if response.get("status") == "success":
            messagebox.showinfo("Thành công", "Đã xóa phim")
            show_manage_movies_ui(app)
        else:
            messagebox.showerror("Lỗi", response.get("message", "Không thể xóa phim"))