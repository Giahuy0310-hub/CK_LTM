import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime, timedelta
from network import send_request
from utils import normalize_showtime_keys


def calculate_end_time(show_time, duration):
    try:
        if not show_time or show_time == 'N/A':
            return 'N/A'
        time_parts = show_time.split(':')
        start = datetime.strptime(f"{time_parts[0]}:{time_parts[1]}", "%H:%M")
        end = start + timedelta(minutes=int(duration or 0))
        return end.strftime("%H:%M")
    except Exception as e:
        print(f"Error calculating end time: {e}")
        return "N/A"


def show_customer_info_ui(app, showtime, seats):
    if isinstance(showtime, str):
        messagebox.showerror("Lỗi", "Không thể tải thông tin suất chiếu")
        return
    
    if not isinstance(showtime, dict):
        messagebox.showerror("Lỗi", f"Dữ liệu suất chiếu không hợp lệ: {type(showtime)}")
        return
    
    showtime = normalize_showtime_keys(showtime)
    app.clear_content()

    ticket_price = float(showtime.get("price", 0) or 0)
    num_seats = len(seats)
    total_ticket_price = ticket_price * num_seats
    
    # ✅ THÊM: Tính tiền bắp nước
    concession_total = 0
    if hasattr(app, 'selected_concessions') and app.selected_concessions:
        concession_total = sum(
            item["price"] * item["qty"] 
            for item in app.selected_concessions.values()
        )
    
    # ✅ TỔNG TIỀN = VÉ + BẮP NƯỚC
    total_price = total_ticket_price + concession_total
    
    start_time = showtime.get('show_time', 'N/A')
    end_time = calculate_end_time(start_time, showtime.get('duration'))

    main_container = ctk.CTkFrame(app.content, fg_color="#F5F7FA", corner_radius=0)
    main_container.pack(fill="both", expand=True)

    scroll_frame = ctk.CTkScrollableFrame(main_container, fg_color="transparent")
    scroll_frame.pack(fill="both", expand=True, padx=20, pady=20)

    header_card = ctk.CTkFrame(scroll_frame, fg_color="white", corner_radius=20,
                               border_width=2, border_color="#E0E0E0")
    header_card.pack(fill="x", pady=(0, 25))

    header_content = ctk.CTkFrame(header_card, fg_color="transparent")
    header_content.pack(padx=30, pady=25)

    title_frame = ctk.CTkFrame(header_content, fg_color="transparent")
    title_frame.pack()

    ctk.CTkLabel(
        title_frame,
        text="🎬",
        font=("Segoe UI", 40)
    ).pack(side="left", padx=(0, 15))

    title_text = ctk.CTkFrame(title_frame, fg_color="transparent")
    title_text.pack(side="left")

    ctk.CTkLabel(
        title_text,
        text="Xác nhận đặt vé xem phim",
        font=("Segoe UI", 26, "bold"),
        text_color="#1A1A1A"
    ).pack(anchor="w")

    ctk.CTkLabel(
        title_text,
        text=f"Khách hàng: {app.current_user.get('name', 'N/A')} • {app.current_user.get('phone', 'N/A')}",
        font=("Segoe UI", 14),
        text_color="#666666"
    ).pack(anchor="w", pady=(5, 0))

    info_row = ctk.CTkFrame(header_content, fg_color="transparent")
    info_row.pack(pady=(20, 0))

    movie_badge = ctk.CTkFrame(info_row, fg_color="#E3F2FD", corner_radius=10)
    movie_badge.pack(side="left", padx=(0, 15))
    ctk.CTkLabel(
        movie_badge,
        text=f"🎥 {showtime.get('movie_title', 'N/A')}",
        font=("Segoe UI", 14, "bold"),
        text_color="#1976D2"
    ).pack(padx=15, pady=8)

    cinema_badge = ctk.CTkFrame(info_row, fg_color="#FFF3E0", corner_radius=10)
    cinema_badge.pack(side="left", padx=(0, 15))
    ctk.CTkLabel(
        cinema_badge,
        text=f"🏢 {showtime.get('cinema_name', 'N/A')} - {showtime.get('screen_name', 'N/A')}",
        font=("Segoe UI", 14, "bold"),
        text_color="#F57C00"
    ).pack(padx=15, pady=8)

    seat_badge = ctk.CTkFrame(info_row, fg_color="#FFF9C4", corner_radius=10)
    seat_badge.pack(side="left", padx=(0, 15))
    ctk.CTkLabel(
        seat_badge,
        text=f"💺 Ghế: {', '.join(map(str, seats))}",
        font=("Segoe UI", 14, "bold"),
        text_color="#E65100"
    ).pack(padx=15, pady=8)

    price_badge = ctk.CTkFrame(info_row, fg_color="#E8F5E9", corner_radius=10)
    price_badge.pack(side="left")
    ctk.CTkLabel(
        price_badge,
        text=f"💰 {total_price:,.0f} VNĐ",
        font=("Segoe UI", 14, "bold"),
        text_color="#2E7D32"
    ).pack(padx=15, pady=8)

    showtime_card = ctk.CTkFrame(scroll_frame, fg_color="white", corner_radius=20,
                                 border_width=2, border_color="#E0E0E0")
    showtime_card.pack(fill="x", pady=(0, 25))

    showtime_header = ctk.CTkFrame(showtime_card, fg_color="#F8F9FA", corner_radius=18)
    showtime_header.pack(fill="x", padx=2, pady=2)
    
    showtime_header_content = ctk.CTkFrame(showtime_header, fg_color="transparent")
    showtime_header_content.pack(pady=15, padx=20)
    
    ctk.CTkLabel(
        showtime_header_content,
        text="📅 Thông tin suất chiếu",
        font=("Segoe UI", 18, "bold"),
        text_color="#1A1A1A"
    ).pack()

    showtime_content = ctk.CTkFrame(showtime_card, fg_color="transparent")
    showtime_content.pack(padx=40, pady=30)
    showtime_content.grid_columnconfigure((0, 1, 2), weight=1)

    date_frame = ctk.CTkFrame(showtime_content, fg_color="#E3F2FD", corner_radius=12)
    date_frame.grid(row=0, column=0, padx=5, sticky="nsew")

    ctk.CTkLabel(
        date_frame,
        text="📆 Ngày chiếu",
        font=("Segoe UI", 14, "bold"),
        text_color="#1976D2"
    ).pack(pady=(15, 5))

    ctk.CTkLabel(
        date_frame,
        text=showtime.get('show_date', 'N/A'),
        font=("Segoe UI", 13),
        text_color="#424242"
    ).pack(pady=(3, 15))

    time_frame = ctk.CTkFrame(showtime_content, fg_color="#FFF3E0", corner_radius=12)
    time_frame.grid(row=0, column=1, padx=5, sticky="nsew")

    ctk.CTkLabel(
        time_frame,
        text="⏰ Giờ chiếu",
        font=("Segoe UI", 14, "bold"),
        text_color="#F57C00"
    ).pack(pady=(15, 5))

    ctk.CTkLabel(
        time_frame,
        text=f"{start_time} - {end_time}",
        font=("Segoe UI", 13),
        text_color="#424242"
    ).pack(pady=(3, 15))

    duration_frame = ctk.CTkFrame(showtime_content, fg_color="#F3E5F5", corner_radius=12)
    duration_frame.grid(row=0, column=2, padx=5, sticky="nsew")

    ctk.CTkLabel(
        duration_frame,
        text="⏱️ Thời lượng",
        font=("Segoe UI", 14, "bold"),
        text_color="#7B1FA2"
    ).pack(pady=(15, 5))

    ctk.CTkLabel(
        duration_frame,
        text=f"{showtime.get('duration', 'N/A')} phút",
        font=("Segoe UI", 13),
        text_color="#424242"
    ).pack(pady=(3, 15))

    # ✅ THÊM: Hiển thị chi tiết tiền
    price_detail_card = ctk.CTkFrame(scroll_frame, fg_color="white", corner_radius=20,
                                     border_width=2, border_color="#E0E0E0")
    price_detail_card.pack(fill="x", pady=(0, 25))

    price_detail_header = ctk.CTkFrame(price_detail_card, fg_color="#F8F9FA", corner_radius=18)
    price_detail_header.pack(fill="x", padx=2, pady=2)
    
    ctk.CTkLabel(
        price_detail_header,
        text="💰 Chi tiết giá tiền",
        font=("Segoe UI", 18, "bold"),
        text_color="#1A1A1A"
    ).pack(pady=15)

    price_detail_content = ctk.CTkFrame(price_detail_card, fg_color="transparent")
    price_detail_content.pack(padx=40, pady=20, fill="x")

    # Tiền vé
    ticket_row = ctk.CTkFrame(price_detail_content, fg_color="transparent")
    ticket_row.pack(fill="x", pady=8)
    
    ctk.CTkLabel(
        ticket_row,
        text=f"🎫 Tiền vé ({num_seats} vé × {int(ticket_price):,}₫)",
        font=("Segoe UI", 13),
        text_color="#424242",
        anchor="w"
    ).pack(side="left", fill="x", expand=True)
    
    ctk.CTkLabel(
        ticket_row,
        text=f"{int(total_ticket_price):,}₫",
        font=("Segoe UI", 13, "bold"),
        text_color="#1976D2"
    ).pack(side="right")

    # Tiền bắp nước (nếu có)
    if concession_total > 0:
        concession_row = ctk.CTkFrame(price_detail_content, fg_color="transparent")
        concession_row.pack(fill="x", pady=8)
        
        num_items = sum(item["qty"] for item in app.selected_concessions.values())
        concession_text = f"🍿 Bắp nước & đồ ăn ({num_items} mặt hàng)"
        
        ctk.CTkLabel(
            concession_row,
            text=concession_text,
            font=("Segoe UI", 13),
            text_color="#424242",
            anchor="w"
        ).pack(side="left", fill="x", expand=True)
        
        ctk.CTkLabel(
            concession_row,
            text=f"{int(concession_total):,}₫",
            font=("Segoe UI", 13, "bold"),
            text_color="#F57C00"
        ).pack(side="right")
    
    # Đường kẻ
    separator = ctk.CTkFrame(price_detail_content, fg_color="#BDBDBD", height=1)
    separator.pack(fill="x", pady=12)
    
    # Tổng cộng
    total_row = ctk.CTkFrame(price_detail_content, fg_color="transparent")
    total_row.pack(fill="x", pady=8)
    
    ctk.CTkLabel(
        total_row,
        text="TỔNG CỘNG",
        font=("Segoe UI", 15, "bold"),
        text_color="#1A1A1A",
        anchor="w"
    ).pack(side="left", fill="x", expand=True)
    
    ctk.CTkLabel(
        total_row,
        text=f"{int(total_price):,}₫",
        font=("Segoe UI", 15, "bold"),
        text_color="#28A745"
    ).pack(side="right")

    if showtime.get('director') or showtime.get('cast') or showtime.get('description'):
        movie_detail_card = ctk.CTkFrame(scroll_frame, fg_color="white", corner_radius=20,
                                         border_width=2, border_color="#E0E0E0")
        movie_detail_card.pack(fill="x", pady=(0, 25))

        movie_detail_header = ctk.CTkFrame(movie_detail_card, fg_color="#F8F9FA", corner_radius=18)
        movie_detail_header.pack(fill="x", padx=2, pady=2)
        
        ctk.CTkLabel(
            movie_detail_header,
            text="🎭 Thông tin phim",
            font=("Segoe UI", 18, "bold"),
            text_color="#1A1A1A"
        ).pack(pady=15)

        movie_detail_content = ctk.CTkFrame(movie_detail_card, fg_color="transparent")
        movie_detail_content.pack(padx=40, pady=20, fill="x")

        if showtime.get('director'):
            ctk.CTkLabel(
                movie_detail_content,
                text=f"🎬 Đạo diễn: {showtime.get('director')}",
                font=("Segoe UI", 13),
                text_color="#424242",
                anchor="w"
            ).pack(fill="x", pady=5)

        if showtime.get('cast'):
            ctk.CTkLabel(
                movie_detail_content,
                text=f"🎭 Diễn viên: {showtime.get('cast')}",
                font=("Segoe UI", 13),
                text_color="#424242",
                anchor="w"
            ).pack(fill="x", pady=5)

        if showtime.get('description'):
            ctk.CTkLabel(
                movie_detail_content,
                text=f"📝 {showtime.get('description')}",
                font=("Segoe UI", 12),
                text_color="#666666",
                anchor="w",
                wraplength=800,
                justify="left"
            ).pack(fill="x", pady=(10, 0))

    def confirm_booking():
        customer_id = app.current_user.get('id')
        customer_name = app.current_user.get('name')
        customer_phone = app.current_user.get('phone')
        
        # ✅ SỬA: Hiển thị tổng tiền đúng trong xác nhận
        confirm_msg = (f"Xác nhận đặt vé:\n\n"
            f"👤 Tên: {customer_name}\n"
            f"📱 SĐT: {customer_phone}\n"
            f"🎬 Phim: {showtime.get('movie_title')}\n"
            f"🏢 Rạp: {showtime.get('cinema_name')} - {showtime.get('screen_name')}\n"
            f"📅 Ngày: {showtime.get('show_date')}\n"
            f"⏰ Giờ: {start_time} - {end_time}\n"
            f"💺 Ghế: {', '.join(map(str, seats))}\n"
            f"\n💰 TỔNG TIỀN: {int(total_price):,}₫\n"
            f"  - Tiền vé: {int(total_ticket_price):,}₫\n")
        
        if concession_total > 0:
            confirm_msg += f"  - Bắp nước & đồ ăn: {int(concession_total):,}₫\n"
        
        confirm_msg += f"\nXác nhận đặt vé?"
        
        confirm = messagebox.askyesno("Xác nhận đặt vé", confirm_msg)
        
        if not confirm:
            return

        all_ticket_ids = []
        failed_seats = []
        
        for seat in seats:
            showtime_id = showtime.get("showtime_id") or showtime.get("id")
            
            data = {
                "showtime_id": showtime_id,
                "customer_id": customer_id,
                "seat_number": seat,
                "payment_method": "cash"
            }
            
            res = send_request({"action": "book_cinema_ticket", "data": data})
            
            if res.get("status") == "success":
                ticket_ids = res.get("data", {}).get("ticket_ids", [])
                if ticket_ids:
                    ticket_id = ticket_ids[0]
                    all_ticket_ids.append(ticket_id)
                    
                    send_request({
                        "action": "confirm_ticket_payment", 
                        "data": {"ticket_id": ticket_id, "payment_method": "cash"}
                    })
            else:
                error = res.get('message', res.get('error', 'Lỗi không xác định'))
                failed_seats.append(f"{seat}: {error}")
        
        if all_ticket_ids:
            msg = (f"Đã đặt vé thành công!\n\n"
                   f"🎬 Phim: {showtime.get('movie_title')}\n"
                   f"🏢 Rạp: {showtime.get('cinema_name')} - {showtime.get('screen_name')}\n"
                   f"📅 Ngày: {showtime.get('show_date')}\n"
                   f"⏰ Giờ: {start_time} - {end_time}\n"
                   f"💺 Ghế: {', '.join(map(str, seats))}\n"
                   f"💰 TỔNG TIỀN: {int(total_price):,}₫\n"
                   f"🎫 Mã vé: {', '.join(map(str, all_ticket_ids))}\n\n"
                   f"✅ Trạng thái: ĐÃ XÁC NHẬN")
            
            if failed_seats:
                msg += f"\n\n⚠️ Lỗi các ghế:\n" + "\n".join(failed_seats)
                messagebox.showwarning("✅ Đặt vé một phần", msg)
            else:
                messagebox.showinfo("✅ Đặt vé thành công", msg)
            
            app.show_home()
        else:
            messagebox.showerror(
                "❌ Lỗi đặt vé", 
                f"Không thể đặt vé. Chi tiết lỗi:\n" + "\n".join(failed_seats) if failed_seats else "Không xác định"
            )

    confirm_btn = ctk.CTkButton(
        scroll_frame,
        text="✅ Xác nhận đặt vé",
        height=55,
        fg_color="#28A745",
        hover_color="#20C997",
        font=("Segoe UI", 16, "bold"),
        corner_radius=12,
        border_width=2,
        border_color="#20C997",
        text_color="white",
        command=confirm_booking
    )
    confirm_btn.pack(pady=(0, 10), fill="x")