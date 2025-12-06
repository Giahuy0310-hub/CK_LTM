from ui_main import CinemaClientApp
from auth_ui import AuthApp

if __name__ == "__main__":
    print("🔐 [CLIENT] Khởi động màn hình đăng nhập...")
    auth_app = AuthApp()
    auth_app.mainloop()
    
    if hasattr(auth_app, 'current_user') and auth_app.current_user:
        print(f"✅ [CLIENT] User đăng nhập thành công: {auth_app.current_user['name']}")
        
        app = CinemaClientApp(user_data=auth_app.current_user)
        app.mainloop()
    else:
        print("❌ [CLIENT] Người dùng đóng cửa sổ đăng nhập.")