# ui_movies.py
import customtkinter as ctk
from tkinter import messagebox

def show_movies_ui(app):
    """Hiển thị danh sách phim"""
    app.clear_content()
    
    # Container chính
    main_frame = ctk.CTkFrame(app.content, fg_color="transparent")
    main_frame.pack(fill="both", expand=True, padx=20, pady=20)
    
    # Header
    header = ctk.CTkFrame(main_frame, fg_color="white", corner_radius=15)
    header.pack(fill="x", pady=(0, 20))
    
    ctk.CTkLabel(
        header,
        text="🎬 Danh sách phim",
        font=("Segoe UI", 24, "bold"),
        text_color="#1A1A1A"
    ).pack(pady=20)
    
    # Content
    content_frame = ctk.CTkFrame(main_frame, fg_color="white", corner_radius=15)
    content_frame.pack(fill="both", expand=True, pady=(0, 20))
    
    ctk.CTkLabel(
        content_frame,
        text="Đang phát triển...",
        font=("Segoe UI", 16),
        text_color="#666666"
    ).pack(expand=True, pady=50)
    
    # ✅ NÚT QUAY VỀ - GỌI TRỰC TIẾP METHOD show_home()
    nav_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
    nav_frame.pack(fill="x")
    
    ctk.CTkButton(
        nav_frame,
        text="⬅  Quay về trang chủ",
        width=200,
        height=45,
        font=("Segoe UI", 14, "bold"),
        fg_color="#6C757D",
        hover_color="#5A6268",
        corner_radius=10,
        command=lambda: app.show_home()  # ✅ GỌI TRỰC TIẾP
    ).pack()