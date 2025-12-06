import customtkinter as ctk
from tkinter import messagebox
import threading
from utils import normalize_showtime_keys  


def show_concessions_ui(app, showtime, selected_seats):
    """
    Hiển thị giao diện đặt bắp nước
    
    Args:
        app: Ứng dụng chính
        showtime: Dữ liệu suất chiếu
        selected_seats: Danh sách ghế đã chọn
    """
    app.clear_content()
    app.current_showtime = showtime
    app.selected_seats = selected_seats
    app.concession_items = {}  # {concession_id: quantity}
    app.selected_concessions = {}  # {name: {"price": price, "qty": quantity}}

    movie_title = showtime.get("movie_title", "N/A")
    show_date = showtime.get("show_date", "N/A")
    show_time = showtime.get("show_time", "N/A")
    screen_name = showtime.get("screen_name", "N/A")

    main_container = ctk.CTkFrame(app.content, fg_color="#F5F7FA", corner_radius=0)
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
    header_card.pack(fill="x", pady=(0, 20))

    header_content = ctk.CTkFrame(header_card, fg_color="transparent")
    header_content.pack(padx=20, pady=15)

    back_btn = ctk.CTkButton(
        header_content,
        text="← Quay lại",
        command=lambda: on_back_to_seats(app),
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
        text="🍿",
        font=("Segoe UI", 40)
    ).pack(side="left", padx=(0, 15))

    movie_info = ctk.CTkFrame(title_frame, fg_color="transparent")
    movie_info.pack(side="left", fill="x", expand=True)

    ctk.CTkLabel(
        movie_info,
        text="Đặt bắp nước & đồ ăn",
        font=("Segoe UI", 24, "bold"),
        text_color="#1A1A1A"
    ).pack(anchor="w")

    ctk.CTkLabel(
        movie_info,
        text=f"{movie_title} • {show_date} {show_time} • {screen_name}",
        font=("Segoe UI", 12),
        text_color="#666666"
    ).pack(anchor="w", pady=(3, 0))

    # --- Thông báo (tùy chọn) ---
    info_badge = ctk.CTkFrame(header_content, fg_color="#E3F2FD", corner_radius=10)
    info_badge.pack(pady=(10, 0), fill="x")
    ctk.CTkLabel(
        info_badge,
        text="💡 Chọn bắp nước, nước ngọt hoặc các đồ ăn yêu thích (Tùy chọn)",
        font=("Segoe UI", 11),
        text_color="#1976D2"
    ).pack(padx=12, pady=8)

    # --- Lấy danh sách concessions từ server ---
    loading_label = ctk.CTkLabel(
        scroll_frame,
        text="⏳ Đang tải danh sách đồ ăn...",
        font=("Segoe UI", 14),
        text_color="#FF9800"
    )
    loading_label.pack(pady=50, expand=True)

    def load_concessions():
        try:
            from network import send_request
            res = send_request({"action": "get_concessions", "data": {}})
            
            if res and res.get("status") == "success":
                concessions = res.get("data", [])
                app.after(0, lambda: display_concessions(app, scroll_frame, concessions, loading_label))
            else:
                error_msg = res.get("message", "Không thể tải danh sách") if res else "Lỗi kết nối"
                app.after(0, lambda: loading_label.configure(text=f"❌ {error_msg}"))
        except Exception as e:
            print(f"Lỗi load concessions: {e}")
            app.after(0, lambda: loading_label.configure(text=f"❌ Lỗi: {e}"))

    threading.Thread(target=load_concessions, daemon=True).start()

    # --- Bottom Action Bar ---
    action_bar = ctk.CTkFrame(
        main_container,
        fg_color="white",
        corner_radius=15,
        border_width=2,
        border_color="#E0E0E0",
        height=100
    )
    action_bar.pack(fill="x", padx=20, pady=20)
    action_bar.pack_propagate(False)

    action_content = ctk.CTkFrame(action_bar, fg_color="transparent")
    action_content.pack(expand=True, padx=20)

    # Tổng tiền
    total_concession_label = ctk.CTkLabel(
        action_content,
        text="Tổng tiền đồ ăn: 0₫",
        font=("Segoe UI", 16, "bold"),
        text_color="#E65100"
    )
    total_concession_label.pack(side="left", padx=20)
    app.total_concession_label = total_concession_label

    # Skip & Continue buttons
    button_frame = ctk.CTkFrame(action_content, fg_color="transparent")
    button_frame.pack(side="right", padx=20)

    skip_btn = ctk.CTkButton(
        button_frame,
        text="⏭️ Bỏ qua",
        fg_color="#9E9E9E",
        hover_color="#757575",
        font=("Segoe UI", 13, "bold"),
        corner_radius=10,
        height=45,
        width=150,
        text_color="white",
        command=lambda: skip_concessions(app)
    )
    skip_btn.pack(side="left", padx=(0, 10))

    continue_btn = ctk.CTkButton(
        button_frame,
        text="✅ Tiếp tục thanh toán",
        fg_color="#4CAF50",
        hover_color="#45A049",
        font=("Segoe UI", 13, "bold"),
        corner_radius=10,
        height=45,
        width=180,
        text_color="white",
        command=lambda: proceed_to_payment(app)
    )
    continue_btn.pack(side="left")


def display_concessions(app, scroll_frame, concessions, loading_label):
    """Hiển thị danh sách concessions"""
    try:
        loading_label.pack_forget()
    except:
        pass

    if not concessions:
        empty_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        empty_frame.pack(fill="both", expand=True)

        ctk.CTkLabel(
            empty_frame,
            text="🍿",
            font=("Segoe UI", 80),
            text_color="#BDBDBD"
        ).pack(pady=(50, 20))

        ctk.CTkLabel(
            empty_frame,
            text="Chưa có đồ ăn nào",
            font=("Segoe UI", 20, "bold"),
            text_color="#1A1A1A"
        ).pack()

        return

    # --- Categories Tabs (tùy chọn) ---
    categories = {}
    for item in concessions:
        cat = item.get("category", "Khác")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(item)

    # Grid hiển thị concessions
    grid_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
    grid_frame.pack(fill="both", expand=True)

    # Hiển thị theo category
    for category, items in categories.items():
        if not items:
            continue

        # Category header
        cat_header = ctk.CTkFrame(grid_frame, fg_color="transparent")
        cat_header.pack(fill="x", pady=(20, 10))

        ctk.CTkLabel(
            cat_header,
            text=f"🏷️ {category}",
            font=("Segoe UI", 16, "bold"),
            text_color="#1A1A1A"
        ).pack(anchor="w")

        # Items grid (3 cột)
        items_container = ctk.CTkFrame(grid_frame, fg_color="transparent")
        items_container.pack(fill="x")

        for idx, item in enumerate(items):
            if idx % 3 == 0:
                row_frame = ctk.CTkFrame(items_container, fg_color="transparent")
                row_frame.pack(fill="x", pady=10)

            create_concession_card(app, row_frame, item)


def create_concession_card(app, parent, item):
    """Tạo thẻ concession"""
    concession_id = item.get("id")
    name = item.get("name", "N/A")
    price = float(item.get("price", 0))
    description = item.get("description", "")
    stock = item.get("stock_quantity", 0)

    card = ctk.CTkFrame(
        parent,
        fg_color="white",
        corner_radius=15,
        border_width=2,
        border_color="#E0E0E0"
    )
    card.pack(side="left", fill="both", expand=True, padx=8)

    # Icon/Image placeholder
    icon_frame = ctk.CTkFrame(card, fg_color="#F5F5F5", corner_radius=12)
    icon_frame.pack(fill="x", padx=10, pady=10)

    ctk.CTkLabel(
        icon_frame,
        text="🍿",
        font=("Segoe UI", 50),
        text_color="#BDBDBD"
    ).pack(pady=15)

    # Name
    ctk.CTkLabel(
        card,
        text=name,
        font=("Segoe UI", 14, "bold"),
        text_color="#1A1A1A",
        wraplength=180
    ).pack(padx=10, pady=(0, 5))

    # Description
    if description:
        desc_text = description[:50] + "..." if len(description) > 50 else description
        ctk.CTkLabel(
            card,
            text=desc_text,
            font=("Segoe UI", 10),
            text_color="#999999",
            wraplength=180
        ).pack(padx=10, pady=(0, 5))

    # Price
    ctk.CTkLabel(
        card,
        text=f"💰 {int(price):,}₫",
        font=("Segoe UI", 13, "bold"),
        text_color="#E65100"
    ).pack(padx=10, pady=(0, 10))

    # Stock status
    stock_color = "#4CAF50" if stock > 0 else "#FF5252"
    stock_text = f"Còn {stock}" if stock > 0 else "Hết hàng"
    ctk.CTkLabel(
        card,
        text=stock_text,
        font=("Segoe UI", 10),
        text_color=stock_color
    ).pack(padx=10, pady=(0, 10))

    # Quantity selector
    qty_frame = ctk.CTkFrame(card, fg_color="transparent")
    qty_frame.pack(fill="x", padx=10, pady=(0, 10))

    qty_label = ctk.CTkLabel(
        qty_frame,
        text="Số lượng:",
        font=("Segoe UI", 11),
        text_color="#666"
    )
    qty_label.pack(side="left", padx=(0, 5))

    qty_var = ctk.StringVar(value="0")

    def decrease():
        current = int(qty_var.get())
        if current > 0:
            qty_var.set(str(current - 1))
            update_concession(app, name, price, int(qty_var.get()))

    def increase():
        current = int(qty_var.get())
        if current < stock:
            qty_var.set(str(current + 1))
            update_concession(app, name, price, int(qty_var.get()))

    minus_btn = ctk.CTkButton(
        qty_frame,
        text="-",
        width=30,
        height=30,
        fg_color="#FF5252",
        hover_color="#FF1744",
        font=("Segoe UI", 13, "bold"),
        text_color="white",
        command=decrease
    )
    minus_btn.pack(side="left", padx=2)

    qty_entry = ctk.CTkEntry(
        qty_frame,
        textvariable=qty_var,
        width=50,
        height=30,
        font=("Segoe UI", 12, "bold"),
        justify="center"
    )
    qty_entry.pack(side="left", padx=2)
    qty_entry.configure(state="disabled")  # Read-only

    plus_btn = ctk.CTkButton(
        qty_frame,
        text="+",
        width=30,
        height=30,
        fg_color="#4CAF50",
        hover_color="#45A049",
        font=("Segoe UI", 13, "bold"),
        text_color="white",
        command=increase
    )
    plus_btn.pack(side="left", padx=2)


def update_concession(app, name, price, quantity):
    """Cập nhật số lượng concession đã chọn"""
    if quantity > 0:
        app.selected_concessions[name] = {"price": price, "qty": quantity}
    else:
        app.selected_concessions.pop(name, None)

    # Cập nhật tổng tiền
    total = sum(item["price"] * item["qty"] for item in app.selected_concessions.values())
    app.total_concession_label.configure(text=f"Tổng tiền đồ ăn: {int(total):,}₫")


def skip_concessions(app):
    """Bỏ qua đặt concessions, đi thẳng đến thanh toán"""
    app.selected_concessions = {}
    proceed_to_payment(app)


def proceed_to_payment(app):
    """Chuyển sang trang thanh toán"""
    try:
        from ui_customers import show_customer_info_ui
        show_customer_info_ui(app, app.current_showtime, app.selected_seats)
    except Exception as e:
        print(f"Lỗi: {e}")
        messagebox.showerror("Lỗi", f"Không thể chuyển sang thanh toán: {e}")


def on_back_to_seats(app):
    """Quay lại trang chọn ghế"""
    try:
        from ui_tickets import show_seat_selection
        show_seat_selection(app, app.current_showtime)
    except Exception as e:
        print(f"Lỗi: {e}")
        messagebox.showerror("Lỗi", f"Không thể quay lại: {e}")