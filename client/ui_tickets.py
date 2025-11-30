import customtkinter as ctk
from tkinter import messagebox


def show_seat_selection(app, showtime):
    app.clear_content()
    app.current_showtime = showtime
    app.selected_seats = []
    app.seat_buttons = {}

    showtime_id = showtime.get("id")
    movie_title = showtime.get("movie_title", "N/A")
    screen_name = showtime.get("screen_name", "N/A")
    show_date = showtime.get("show_date", "N/A")
    show_time = showtime.get("show_time", "N/A")
    price = float(showtime.get("price", 0))
    total_seats = int(showtime.get("total_seats", 0))
    available_seats = int(showtime.get("available_seats", 0))

    main_container = ctk.CTkFrame(app.content, fg_color="#F5F7FA", corner_radius=0)
    main_container.pack(fill="both", expand=True)

    scroll_frame = ctk.CTkScrollableFrame(main_container, fg_color="transparent")
    scroll_frame.pack(fill="both", expand=True, padx=20, pady=20)

    header_card = ctk.CTkFrame(
        scroll_frame,
        fg_color="white",
        corner_radius=20,
        border_width=2,
        border_color="#E0E0E0"
    )
    header_card.pack(fill="x", pady=(0, 20))

    header_content = ctk.CTkFrame(header_card, fg_color="transparent")
    header_content.pack(padx=20, pady=15)

    back_btn = ctk.CTkButton(
        header_content,
        text="← Quay lại",
        command=lambda: app.show_movies() if hasattr(app, 'show_movies') else None,
        width=100,
        height=35,
        fg_color="#6c757d",
        hover_color="#5a6268",
        font=("Segoe UI", 11, "bold"),
        text_color="white"
    )
    back_btn.pack(anchor="w", pady=(0, 10))

    title_frame = ctk.CTkFrame(header_content, fg_color="transparent")
    title_frame.pack(fill="x", pady=(0, 15))

    ctk.CTkLabel(
        title_frame,
        text="🎬",
        font=("Segoe UI", 40)
    ).pack(side="left", padx=(0, 15))

    movie_info = ctk.CTkFrame(title_frame, fg_color="transparent")
    movie_info.pack(side="left", fill="x", expand=True)

    ctk.CTkLabel(
        movie_info,
        text=movie_title,
        font=("Segoe UI", 24, "bold"),
        text_color="#1A1A1A"
    ).pack(anchor="w")

    ctk.CTkLabel(
        movie_info,
        text=f"🎭 {screen_name}",
        font=("Segoe UI", 13),
        text_color="#666666"
    ).pack(anchor="w", pady=(3, 0))

    info_row = ctk.CTkFrame(header_content, fg_color="transparent")
    info_row.pack(pady=(10, 0))

    datetime_badge = ctk.CTkFrame(info_row, fg_color="#E3F2FD", corner_radius=10)
    datetime_badge.pack(side="left", padx=(0, 10))
    ctk.CTkLabel(
        datetime_badge,
        text=f"📅 {show_date} • 🕐 {show_time}",
        font=("Segoe UI", 12, "bold"),
        text_color="#1976D2"
    ).pack(padx=12, pady=8)

    price_badge = ctk.CTkFrame(info_row, fg_color="#FFF3E0", corner_radius=10)
    price_badge.pack(side="left", padx=(0, 10))
    ctk.CTkLabel(
        price_badge,
        text=f"💰 {int(price):,}₫/vé",
        font=("Segoe UI", 12, "bold"),
        text_color="#E65100"
    ).pack(padx=12, pady=8)

    seats_badge = ctk.CTkFrame(info_row, fg_color="#E8F5E9", corner_radius=10)
    seats_badge.pack(side="left")
    ctk.CTkLabel(
        seats_badge,
        text=f"💺 {available_seats}/{total_seats} ghế trống",
        font=("Segoe UI", 12, "bold"),
        text_color="#2E7D32"
    ).pack(padx=12, pady=8)

    try:
        from network import send_request
        res = send_request({
            "action": "get_showtime_tickets",
            "data": {"showtime_id": showtime_id}
        })
        
        booked_seats = {ticket.get("seat_number") for ticket in res.get("data", [])} if res and res.get("status") == "success" else set()
    except Exception as e:
        print(f"Lỗi lấy ghế: {e}")
        booked_seats = set()

    seat_card = ctk.CTkFrame(
        scroll_frame,
        fg_color="white",
        corner_radius=20,
        border_width=2,
        border_color="#E0E0E0"
    )
    seat_card.pack(fill="both", expand=True, pady=(0, 20))

    seat_header = ctk.CTkFrame(seat_card, fg_color="#F8F9FA", corner_radius=18)
    seat_header.pack(fill="x", padx=2, pady=2)
    ctk.CTkLabel(
        seat_header,
        text="💺 Chọn ghế ngồi",
        font=("Segoe UI", 18, "bold"),
        text_color="#1A1A1A"
    ).pack(pady=15)

    screen_frame = ctk.CTkFrame(seat_card, fg_color="#2C3E50", corner_radius=12, height=50)
    screen_frame.pack(fill="x", padx=40, pady=(15, 25), side="top")
    screen_frame.pack_propagate(False)
    
    ctk.CTkLabel(
        screen_frame,
        text="🎬 MÀN HÌNH 🎬",
        font=("Segoe UI", 16, "bold"),
        text_color="white"
    ).pack(expand=True)

    seat_container = ctk.CTkFrame(seat_card, fg_color="white")
    seat_container.pack(padx=20, pady=(0, 20), fill="both", expand=True)

    seat_frame = ctk.CTkScrollableFrame(
        seat_container,
        fg_color="white",
        corner_radius=0,
        scrollbar_button_color="#cbd5e1",
        scrollbar_button_hover_color="#94a3b8"
    )
    seat_frame.pack(fill="both", expand=True)

    inner_container = ctk.CTkFrame(seat_frame, fg_color="transparent")
    inner_container.pack(expand=True, pady=20, padx=20)

    seats_per_row = 10
    num_rows = (total_seats + seats_per_row - 1) // seats_per_row
    seat_number = 1
    row_labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    
    for row_idx in range(num_rows):
        if row_idx >= len(row_labels):
            break
            
        row_label = row_labels[row_idx]
        row_container = ctk.CTkFrame(inner_container, fg_color="transparent")
        row_container.pack(pady=5)
        
        ctk.CTkLabel(
            row_container,
            text=row_label,
            font=("Segoe UI", 13, "bold"),
            text_color="#2B547E",
            width=30
        ).pack(side="left", padx=(0, 12))
        
        seats_row = ctk.CTkFrame(row_container, fg_color="transparent")
        seats_row.pack(side="left")
        
        for col in range(seats_per_row):
            if seat_number > total_seats:
                break
            
            seat_label = f"{row_label}{col + 1}"
            
            if seat_label in booked_seats:
                color = "#9E9E9E"
                hover = "#757575"
                state = "disabled"
            else:
                color = "#4CAF50"
                hover = "#45A049"
                state = "normal"
            
            btn = ctk.CTkButton(
                seats_row,
                text=seat_label,
                width=50,
                height=42,
                fg_color=color,
                hover_color=hover,
                state=state,
                font=("Segoe UI", 10, "bold"),
                text_color="white",
                corner_radius=8,
                border_width=2,
                border_color="#E0E0E0",
                command=lambda s=seat_label: toggle_seat(app, s)
            )
            btn.pack(side="left", padx=2)
            app.seat_buttons[seat_label] = btn
            seat_number += 1

    legend_card = ctk.CTkFrame(seat_card, fg_color="#F8F9FA", corner_radius=12)
    legend_card.pack(pady=(0, 15), padx=20, fill="x")

    legend_content = ctk.CTkFrame(legend_card, fg_color="transparent")
    legend_content.pack(padx=15, pady=10)

    legend_items = [
        ("Còn trống", "#4CAF50"),
        ("Đã đặt", "#9E9E9E"),
        ("Bạn đang chọn", "#FF9800")
    ]

    for text, color in legend_items:
        item_frame = ctk.CTkFrame(legend_content, fg_color="transparent")
        item_frame.pack(side="left", padx=15)
        
        color_box = ctk.CTkFrame(
            item_frame,
            fg_color=color,
            width=24,
            height=24,
            corner_radius=6,
            border_width=2,
            border_color="#E0E0E0"
        )
        color_box.pack(side="left", padx=(0, 8))
        color_box.pack_propagate(False)
        
        ctk.CTkLabel(
            item_frame,
            text=text,
            font=("Segoe UI", 11),
            text_color="#2C3E50"
        ).pack(side="left")

    price_bar = ctk.CTkFrame(
        scroll_frame,
        fg_color="white",
        corner_radius=15,
        border_width=2,
        border_color="#4CAF50",
        height=85
    )
    price_bar.pack(fill="x", pady=(0, 15))
    price_bar.pack_propagate(False)

    price_content = ctk.CTkFrame(price_bar, fg_color="transparent")
    price_content.pack(expand=True, padx=20)

    seat_count_label = ctk.CTkLabel(
        price_content,
        text="Ghế: Chưa chọn",
        font=("Segoe UI", 14, "bold"),
        text_color="#2E7D32"
    )
    seat_count_label.pack(side="left", padx=20)

    price_label = ctk.CTkLabel(
        price_content,
        text="Tổng tiền: 0₫",
        font=("Segoe UI", 20, "bold"),
        text_color="#E65100"
    )
    price_label.pack(side="left", expand=True, padx=20)

    app.seat_count_label = seat_count_label
    app.price_label = price_label
    app.ticket_price = price

    confirm_btn = ctk.CTkButton(
        scroll_frame,
        text="✅ Xác nhận đặt vé",
        fg_color="#4CAF50",
        hover_color="#45A049",
        font=("Segoe UI", 16, "bold"),
        corner_radius=12,
        height=55,
        border_width=2,
        border_color="#388E3C",
        text_color="white",
        command=lambda: confirm_seat_selection(app)
    )
    confirm_btn.pack(pady=(0, 10), fill="x")


def toggle_seat(app, seat_label):
    btn = app.seat_buttons.get(seat_label)
    if not btn:
        return
    
    if seat_label in app.selected_seats:
        app.selected_seats.remove(seat_label)
        btn.configure(fg_color="#4CAF50", border_color="#E0E0E0")
    else:
        app.selected_seats.append(seat_label)
        btn.configure(fg_color="#FF9800", border_color="#F57C00")
    
    update_price_display(app)


def update_price_display(app):
    num_seats = len(app.selected_seats)
    total_price = num_seats * app.ticket_price
    
    seat_text = ", ".join(sorted(app.selected_seats)) if num_seats > 0 else "Chưa chọn"
    
    app.seat_count_label.configure(text=f"Ghế: {seat_text}")
    app.price_label.configure(text=f"Tổng tiền: {int(total_price):,}₫")


def confirm_seat_selection(app):
    if not app.selected_seats:
        messagebox.showwarning("Thông báo", "Vui lòng chọn ít nhất một ghế.")
        return
    
    try:
        from ui_customers import show_customer_info_ui
        show_customer_info_ui(app, app.current_showtime, app.selected_seats)
    except Exception as e:
        print(f"Lỗi: {e}")
        messagebox.showerror("Lỗi", f"Không thể chuyển sang bước tiếp theo: {e}")