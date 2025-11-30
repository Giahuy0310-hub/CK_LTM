import customtkinter as ctk

def build_about(parent):
    """Tạo frame giao diện Giới thiệu."""
    wrap = ctk.CTkFrame(parent, fg_color="#F5F7FA")
    wrap.pack_propagate(False)

    title = ctk.CTkLabel(
        wrap,
        text="🚍 BÁN VÉ XE – GIỚI THIỆU",
        font=("Segoe UI", 22, "bold")
    )
    title.pack(pady=(18, 8))

    desc = ctk.CTkLabel(
        wrap,
        text=(
            "Môn: Lập trình mạng (Socket)\n"
            "Đề tài: Bán vé xe với Socket\n"
        ),
        font=("Segoe UI", 14),
        justify="left"
    )
    desc.pack(pady=(0, 10))

    note = ctk.CTkTextbox(wrap, width=720, height=220)
    note.pack(pady=8)
    note.insert(
        "end",
        "- Kiến trúc: Client (customtkinter) ↔ Socket Server (Python) ↔ SQL Server\n"
        "- Luồng UI: Trang chủ → Tuyến → Chuyến → Chọn ghế → Thanh toán → Tra cứu vé\n"
    )
    note.configure(state="disabled")

    return wrap