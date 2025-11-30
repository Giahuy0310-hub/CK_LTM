from ui_main import CinemaClientApp  

if __name__ == "__main__":
    print("🎬 [CLIENT] Khởi động ứng dụng Cinema Client...")

    # Sửa thành tài khoản admin
    admin_user = {
        "id": 1,  # ID của admin (thường là 1)
        "name": "Nguyễn Văn Quản",  # Tên đầy đủ của admin
        "username": "admin",  # Tên đăng nhập
        "role": "Quản lý",  # Vai trò
        "user_type": "employee"  # Loại người dùng
    }

    app = CinemaClientApp(user_data=admin_user)
    app.mainloop()

    print("👋 [CLIENT] Ứng dụng đã đóng.")