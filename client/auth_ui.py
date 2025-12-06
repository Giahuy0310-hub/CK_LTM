import customtkinter as ctk
import hashlib
import re
import random
import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import os
from tkinter import messagebox
import threading
import bcrypt 

load_dotenv()

EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")


class CustomerAuth:
    def __init__(self, send_request_callback):
        self.send_request = send_request_callback
    
    
    def validate_phone(self, phone):
        pattern = r'^(0[3|5|7|8|9])+([0-9]{8})$'
        return re.match(pattern, phone) is not None
    
    def validate_email(self, email):
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def validate_password_strength(self, password):
        """Kiểm tra độ mạnh của mật khẩu."""
        if len(password) < 8:
            return False, "❌ Mật khẩu phải có ít nhất 8 ký tự"
        if not re.search(r"[A-Z]", password):
            return False, "❌ Mật khẩu phải có ít nhất 1 chữ hoa"
        if not re.search(r"[a-z]", password):
            return False, "❌ Mật khẩu phải có ít nhất 1 chữ thường"
        if not re.search(r"[0-9]", password):
            return False, "❌ Mật khẩu phải có ít nhất 1 chữ số"
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            return False, "❌ Mật khẩu phải có ít nhất 1 ký tự đặc biệt"
        return True, "✅ Mật khẩu đủ mạnh"
    
    def check_email_exists(self, email):
        response = self.send_request({
            "action": "check_email", 
            "data": {"email": email}
        })
        return response.get("exists", False)
    
    def check_phone_exists(self, phone):
        response = self.send_request({"action": "check_phone", "data": {"phone": phone}})
        return response.get("exists", False)
    
    def register_customer(self, name: str, phone: str, email: str, password: str):

        response = self.send_request({"action": "register", "data": {
            "name": name.strip(),
            "phone": phone,
            "email": email.lower(),
            "password": password 
        }})
        
        if response.get("status") == "success":
            return True, response.get("message", "Đăng ký thành công!")
        else:
            return False, response.get("message", "Lỗi đăng ký!")
    
    def login_customer(self, email: str, password: str):
        response = self.send_request({"action": "login", "data": {
            "email": email.lower(),
            "password": password  
        }})
        
        if response.get("status") == "success":
            return True, response.get("data"), response.get("message", "Đăng nhập thành công!")
        else:
            return False, None, response.get("message", "Lỗi đăng nhập!")
    
    def reset_password(self, email: str, new_password: str):

        response = self.send_request({"action": "reset_password", "data": {
            "email": email.lower(),
            "new_password": new_password
        }})
        
        if response.get("status") == "success":
            return True, response.get("message", "Đổi mật khẩu thành công!")
        else:
            return False, response.get("message", "Lỗi đổi mật khẩu!")


class OTPService:
    def __init__(self):
        self.otp_attempts = {}
        self.max_attempts_per_hour = 5
    
    def can_send_otp(self, email: str) -> tuple[bool, str]:
        """Kiểm tra rate limit cho việc gửi OTP."""
        current_time = time.time()
        one_hour_ago = current_time - 3600
        
        if email in self.otp_attempts:
            self.otp_attempts[email] = [
                t for t in self.otp_attempts[email] if t > one_hour_ago
            ]
            
            if len(self.otp_attempts[email]) >= self.max_attempts_per_hour:
                return False, f"❌ Bạn đã gửi quá nhiều OTP. Vui lòng thử lại sau 1 giờ."
        
        return True, "OK"
    
    def record_otp_sent(self, email: str):
        """Ghi nhận việc gửi OTP."""
        if email not in self.otp_attempts:
            self.otp_attempts[email] = []
        self.otp_attempts[email].append(time.time())
    
    @staticmethod
    def generate_otp():
        return str(random.randint(100000, 999999))
    
    @staticmethod
    def send_otp_email(recipient_email, otp_code, purpose="register"):
        """Gửi OTP qua email."""
        try:
            msg = MIMEMultipart()
            msg['From'] = EMAIL_SENDER
            msg['To'] = recipient_email
            
            if purpose == "reset":
                msg['Subject'] = "🔐 Mã OTP Khôi Phục Mật Khẩu - Hệ Thống Đặt Vé Xe Khách"
                title_text = "Khôi Phục Mật Khẩu"
                greeting_text = "Bạn đã yêu cầu đặt lại mật khẩu cho tài khoản tại <strong style='color: #667eea;'>Hệ Thống Đặt Vé Xe Khách</strong>."
            else:
                msg['Subject'] = "🚌 Mã OTP Xác Thực - Hệ Thống Đặt Vé Xe Khách"
                title_text = "Xác Thực Tài Khoản"
                greeting_text = "Cảm ơn bạn đã đăng ký tài khoản tại <strong style='color: #667eea;'>Hệ Thống Đặt Vé Xe Khách</strong>."
            
            body = f"""
            <html>
                <body style="font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
                    <div style="max-width: 600px; margin: 0 auto; background-color: white; border-radius: 20px; overflow: hidden; box-shadow: 0 20px 60px rgba(0,0,0,0.3);">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 40px; text-align: center;">
                            <div style="background: white; width: 100px; height: 100px; border-radius: 50%; margin: 0 auto 20px; display: flex; align-items: center; justify-content: center; font-size: 50px; box-shadow: 0 10px 30px rgba(0,0,0,0.2);">
                                {'🔐' if purpose == 'reset' else '🚌'}
                            </div>
                            <h1 style="color: white; margin: 0; font-size: 32px; text-shadow: 0 2px 10px rgba(0,0,0,0.2);">{title_text}</h1>
                        </div>
                        <div style="padding: 40px;">
                            <p style="font-size: 18px; color: #333; line-height: 1.8; margin-bottom: 10px;">Xin chào! 👋</p>
                            <p style="font-size: 16px; color: #666; line-height: 1.8;">{greeting_text}</p>
                            <p style="font-size: 16px; color: #666; line-height: 1.8; margin-bottom: 30px;">Mã OTP xác thực của bạn là:</p>
                            <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding: 30px; text-align: center; border-radius: 15px; margin: 30px 0; box-shadow: 0 10px 30px rgba(245, 87, 108, 0.3);">
                                <h1 style="color: white; margin: 0; font-size: 48px; letter-spacing: 12px; font-weight: bold; text-shadow: 0 2px 10px rgba(0,0,0,0.2);">{otp_code}</h1>
                            </div>
                            <div style="background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%); border-left: 5px solid #ff6b6b; padding: 20px; border-radius: 10px; margin: 30px 0;">
                                <p style="margin: 0; font-size: 15px; color: #d63031;">
                                    <strong>⏰ Lưu ý quan trọng:</strong><br>
                                    Mã OTP có hiệu lực trong <strong>5 phút</strong>.<br>
                                    Không chia sẻ mã này với bất kỳ ai!
                                </p>
                            </div>
                            <p style="font-size: 14px; color: #999; line-height: 1.6; margin-top: 30px;">Nếu bạn không yêu cầu mã này, vui lòng bỏ qua email này.</p>
                        </div>
                        <div style="background: #f8f9fa; padding: 30px; text-align: center; border-top: 1px solid #e9ecef;">
                            <p style="font-size: 13px; color: #6c757d; margin: 5px 0;">© 2024 Hệ Thống Đặt Vé Xe Khách</p>
                        </div>
                    </div>
                </body>
            </html>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            with smtplib.SMTP('smtp.gmail.com', 587) as server:
                server.starttls()
                server.login(EMAIL_SENDER, EMAIL_PASSWORD)
                server.send_message(msg)
            
            return True, "✅ Mã OTP đã được gửi đến email của bạn!"
        except Exception as e:
            return False, f"❌ Lỗi gửi email: {e}"


class LoadingDialog(ctk.CTkToplevel):
    def __init__(self, parent, message="Đang xử lý..."):
        super().__init__(parent)
        self.title("")
        self.geometry("350x180")
        self.resizable(False, False)
        
        self._destroyed = False
        
        x = (self.winfo_screenwidth() // 2) - 175
        y = (self.winfo_screenheight() // 2) - 90
        self.geometry(f"350x180+{x}+{y}")
        self.overrideredirect(True)
        
        main_frame = ctk.CTkFrame(self, fg_color="#ffffff", corner_radius=20, border_width=3, border_color="#667eea")
        main_frame.pack(expand=True, fill="both", padx=3, pady=3)
        
        ctk.CTkLabel(main_frame, text="⏳", font=("Segoe UI", 50)).pack(pady=(30, 15))
        self.message_label = ctk.CTkLabel(main_frame, text=message, font=("Segoe UI", 16), text_color="#4b5563")
        self.message_label.pack(pady=(0, 30))
        
        self.transient(parent)
        self.grab_set()
    
    def update_message(self, message):
        if not self._destroyed:
            try:
                self.message_label.configure(text=message)
                self.update()
            except Exception as e:
                print(f"[LoadingDialog] update_message error: {e}")
    
    def destroy(self):
        if not self._destroyed:
            self._destroyed = True
            try:
                super().destroy()
            except Exception as e:
                print(f"[LoadingDialog] destroy error: {e}")


class AuthApp(ctk.CTk):
    def __init__(self, send_request_callback=None, on_success_callback=None):
        super().__init__()
        
        self.is_closing = False
        self._is_logging_in = False
        self.on_success_callback = on_success_callback
        
        self.title("🚌 Hệ Thống Đặt Vé Xe Khách - Đăng Nhập")
        self.geometry("500x750")
        self.minsize(450, 650)
        
        x = (self.winfo_screenwidth() // 2) - 250
        y = (self.winfo_screenheight() // 2) - 375
        self.geometry(f"500x750+{x}+{y}")
        
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        
        if send_request_callback:
            self.send_request = send_request_callback
        else:
            from network import send_request
            self.send_request = send_request
        
        self.auth = CustomerAuth(self.send_request)
        self.otp_service = OTPService()
        self.current_otp = None
        self.otp_created_at = None
        self.otp_purpose = "register"
        self.current_user = None
        self.temp_register_data = {}
        self.temp_reset_email = None
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.create_login_ui()
    
    def show_loading(self, message="Đang xử lý..."):
        self.hide_loading()
        self.loading_dialog = LoadingDialog(self, message)
        return self.loading_dialog
    
    def hide_loading(self):
        if hasattr(self, 'loading_dialog'):
            try:
                self.loading_dialog.destroy()
                del self.loading_dialog
            except:
                pass
            
    def on_closing(self):
        if self.is_closing:
            return
        
        print("[Auth] ❌ User đóng cửa sổ login")
        self.is_closing = True
        self.hide_loading()
        self.destroy()
    
    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()
            
    def create_login_ui(self):
        self.clear_window()
        self.title("🚌 Đăng Nhập - Hệ Thống Đặt Vé Xe Khách")
        self.geometry("500x800")
        
        main_container = ctk.CTkFrame(self, fg_color="#f8f9fa", corner_radius=0)
        main_container.pack(expand=True, fill="both")
        
        scrollable_frame = ctk.CTkScrollableFrame(main_container, fg_color="transparent")
        scrollable_frame.pack(expand=True, fill="both", padx=40, pady=30)
        
        # Logo
        logo_container = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        logo_container.pack(pady=(10, 20))
        
        logo_frame = ctk.CTkFrame(logo_container, 
                                fg_color=("#667eea", "#5568d3"),
                                corner_radius=35, 
                                width=120, height=120)
        logo_frame.pack()
        logo_frame.pack_propagate(False)
        
        logo_label = ctk.CTkLabel(logo_frame, text="🚌", 
                                font=("Segoe UI Emoji", 60))
        logo_label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Title
        title_label = ctk.CTkLabel(scrollable_frame, text="Đăng Nhập", 
                                font=("Segoe UI", 32, "bold"),
                                text_color="#1e293b")
        title_label.pack(pady=(0, 5))
        
        subtitle_label = ctk.CTkLabel(scrollable_frame, 
                                    text="Chào mừng bạn quay trở lại! 👋", 
                                    font=("Segoe UI", 15),
                                    text_color="#64748b")
        subtitle_label.pack(pady=(0, 25))
        
        # ✅ TOGGLE CUSTOMER/EMPLOYEE
        toggle_frame = ctk.CTkFrame(scrollable_frame, fg_color="#e2e8f0", corner_radius=12, height=55)
        toggle_frame.pack(fill="x", pady=(0, 25))
        toggle_frame.pack_propagate(False)
        
        # Biến lưu mode
        self.login_mode = "customer"  # Mặc định
        
        # Indicator (thanh trượt)
        self.mode_indicator = ctk.CTkFrame(toggle_frame, fg_color="#667eea", corner_radius=10)
        self.mode_indicator.place(x=5, y=5, relwidth=0.48, relheight=0.82)
        
        # Email/Username label (để có thể thay đổi text)
        email_container = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        email_container.pack(fill="x", pady=(0, 20))
        
        email_label = ctk.CTkLabel(email_container, text="📧 Địa chỉ Email", 
                                font=("Segoe UI", 13, "bold"),
                                text_color="#334155",
                                anchor="w")
        email_label.pack(anchor="w", pady=(0, 8))
        
        self.login_email = ctk.CTkEntry(email_container, 
                                    placeholder_text="example@gmail.com",
                                    height=50, 
                                    font=("Segoe UI", 14),
                                    border_width=2,
                                    border_color="#e2e8f0",
                                    fg_color="white",
                                    corner_radius=10)
        self.login_email.pack(fill="x")
        
        password_container = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        password_container.pack(fill="x", pady=(0, 10))
        
        password_label = ctk.CTkLabel(password_container, text="🔒 Mật khẩu", 
                                    font=("Segoe UI", 13, "bold"),
                                    text_color="#334155",
                                    anchor="w")
        password_label.pack(anchor="w", pady=(0, 8))
        
        self.login_password = ctk.CTkEntry(password_container, 
                                        placeholder_text="Nhập mật khẩu của bạn",
                                        show="●", 
                                        height=50, 
                                        font=("Segoe UI", 14),
                                        border_width=2,
                                        border_color="#e2e8f0",
                                        fg_color="white",
                                        corner_radius=10)
        self.login_password.pack(fill="x")
        
        # ✅ Nút "Quên mật khẩu" (chỉ cho customer)
        self.forgot_btn = ctk.CTkButton(scrollable_frame, 
                                text="Quên mật khẩu?",
                                command=self.create_forgot_password_ui,
                                height=30, 
                                font=("Segoe UI", 13),
                                fg_color="transparent",
                                text_color="#667eea",
                                hover_color="#f1f5f9",
                                anchor="e",
                                corner_radius=5)
        self.forgot_btn.pack(anchor="e", pady=(5, 25))
        
        self.login_btn = ctk.CTkButton(scrollable_frame, 
                                text="Đăng Nhập",
                                command=self.handle_login,
                                height=50, 
                                font=("Segoe UI", 16, "bold"),
                                fg_color="#667eea", 
                                hover_color="#5568d3",
                                corner_radius=10,
                                cursor="hand2")
        self.login_btn.pack(fill="x", pady=(0, 20))
        
        # ✅ Phần đăng ký (chỉ cho customer)
        self.register_section = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        self.register_section.pack(fill="x")
        
        register_label = ctk.CTkLabel(self.register_section, 
                                    text="Chưa có tài khoản?",
                                    font=("Segoe UI", 13),
                                    text_color="#64748b")
        register_label.pack(pady=(20, 10))
        
        register_btn = ctk.CTkButton(self.register_section, 
                                    text="Tạo tài khoản mới",
                                    command=self.create_register_ui,
                                    height=50, 
                                    font=("Segoe UI", 15, "bold"),
                                    fg_color="transparent", 
                                    border_width=2,
                                    border_color="#667eea",
                                    text_color="#667eea",
                                    hover_color="#f1f5f9",
                                    corner_radius=10,
                                    cursor="hand2")
        register_btn.pack(fill="x", pady=(0, 20))
        
        # ✅ ĐỊNH NGHĨA HÀM SWITCH SAU KHI TẤT CẢ WIDGETS ĐÃ TẠO
        def switch_to_customer():
            self.login_mode = "customer"
            self.mode_indicator.place(x=5, y=5, relwidth=0.48, relheight=0.82)
            customer_btn.configure(text_color="white", font=("Segoe UI", 14, "bold"))
            employee_btn.configure(text_color="#64748b", font=("Segoe UI", 14))
            self.login_email.configure(placeholder_text="example@gmail.com")
            email_label.configure(text="📧 Địa chỉ Email")
            
            # ✅ Hiển thị "Quên mật khẩu" và "Đăng ký"
            try:
                self.forgot_btn.pack(anchor="e", pady=(5, 25))
                self.register_section.pack(fill="x")
            except:
                pass
        
        def switch_to_employee():
            self.login_mode = "employee"
            self.mode_indicator.place(relx=0.52, y=5, relwidth=0.48, relheight=0.82)
            employee_btn.configure(text_color="white", font=("Segoe UI", 14, "bold"))
            customer_btn.configure(text_color="#64748b", font=("Segoe UI", 14))
            self.login_email.configure(placeholder_text="username")
            email_label.configure(text="👤 Tên đăng nhập")
            
            # ✅ Ẩn "Quên mật khẩu" và "Đăng ký"
            try:
                self.forgot_btn.pack_forget()
                self.register_section.pack_forget()
            except:
                pass
        
        # ✅ TẠO CÁC NÚT TOGGLE
        customer_btn = ctk.CTkButton(toggle_frame, text="👥 Khách hàng", 
                                    command=switch_to_customer,
                                    fg_color="transparent", 
                                    hover_color="#5568d3",
                                    text_color="white",
                                    font=("Segoe UI", 14, "bold"))
        customer_btn.place(x=5, y=5, relwidth=0.48, relheight=0.82)
        
        employee_btn = ctk.CTkButton(toggle_frame, text="👔 Nhân viên", 
                                    command=switch_to_employee,
                                    fg_color="transparent", 
                                    hover_color="#5568d3",
                                    text_color="#64748b",
                                    font=("Segoe UI", 14))
        employee_btn.place(relx=0.52, y=5, relwidth=0.48, relheight=0.82)



    def create_register_ui(self):
            self.clear_window()
            self.title("📝 Đăng Ký - Hệ Thống Đặt Vé Xe Khách")
            self.geometry("500x900")
            
            main_container = ctk.CTkFrame(self, fg_color="#f8f9fa", corner_radius=0)
            main_container.pack(expand=True, fill="both")
            
            scrollable_frame = ctk.CTkScrollableFrame(main_container, fg_color="transparent")
            scrollable_frame.pack(expand=True, fill="both", padx=40, pady=30)
            
            logo_container = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
            logo_container.pack(pady=(10, 15))
            
            logo_frame = ctk.CTkFrame(logo_container, 
                                    fg_color=("#10b981", "#059669"),
                                    corner_radius=30,
                                    width=100, height=100)
            logo_frame.pack()
            logo_frame.pack_propagate(False)
            
            logo_label = ctk.CTkLabel(logo_frame, text="🚌", 
                                    font=("Segoe UI Emoji", 50))
            logo_label.place(relx=0.5, rely=0.5, anchor="center")
            
            title_label = ctk.CTkLabel(scrollable_frame, text="Đăng Ký Tài Khoản", 
                                    font=("Segoe UI", 28, "bold"),
                                    text_color="#1e293b")
            title_label.pack(pady=(0, 5))
            
            subtitle_label = ctk.CTkLabel(scrollable_frame, 
                                        text="Tạo tài khoản để bắt đầu đặt vé 🎫", 
                                        font=("Segoe UI", 14),
                                        text_color="#64748b")
            subtitle_label.pack(pady=(0, 25))
            
            fields = [
                ("👤", "Họ và tên", "register_name", "Nguyễn Văn A", False),
                ("📱", "Số điện thoại", "register_phone", "0912345678", False),
                ("📧", "Email", "register_email", "example@gmail.com", False),
                ("🔒", "Mật khẩu", "register_password", "Tối thiểu 8 ký tự", True),
                ("🔒", "Xác nhận mật khẩu", "register_confirm", "Nhập lại mật khẩu", True),
            ]
            
            for icon, label_text, attr_name, placeholder, is_password in fields:
                container = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
                container.pack(fill="x", pady=(0, 15))
                
                label = ctk.CTkLabel(container, 
                                text=f"{icon} {label_text}", 
                                font=("Segoe UI", 12, "bold"),
                                text_color="#334155",
                                anchor="w")
                label.pack(anchor="w", pady=(0, 6))
                
                entry = ctk.CTkEntry(container, 
                                placeholder_text=placeholder,
                                height=48,
                                font=("Segoe UI", 13),
                                border_width=2,
                                border_color="#e2e8f0",
                                fg_color="white",
                                corner_radius=10,
                                show="●" if is_password else None)
                entry.pack(fill="x")
                setattr(self, attr_name, entry)
            
            # Password hint
            hint_label = ctk.CTkLabel(scrollable_frame,
                                    text="💡 Mật khẩu cần có: chữ hoa, chữ thường, số, ký tự đặc biệt",
                                    font=("Segoe UI", 11),
                                    text_color="#64748b")
            hint_label.pack(pady=(0, 20))
            
            # Register button
            send_otp_btn = ctk.CTkButton(scrollable_frame, 
                                        text="Gửi Mã OTP",
                                        command=self.handle_send_otp,
                                        height=50, 
                                        font=("Segoe UI", 16, "bold"),
                                        fg_color="#10b981", 
                                        hover_color="#059669",
                                        corner_radius=10,
                                        cursor="hand2")
            send_otp_btn.pack(fill="x", pady=(0, 20))
            
            # Divider
            divider_container = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
            divider_container.pack(fill="x", pady=15)
            
            divider_line1 = ctk.CTkFrame(divider_container, height=1, fg_color="#e2e8f0")
            divider_line1.pack(side="left", fill="x", expand=True, padx=(0, 10))
            
            divider_text = ctk.CTkLabel(divider_container, text="hoặc", 
                                        font=("Segoe UI", 12),
                                        text_color="#94a3b8")
            divider_text.pack(side="left")
            
            divider_line2 = ctk.CTkFrame(divider_container, height=1, fg_color="#e2e8f0")
            divider_line2.pack(side="left", fill="x", expand=True, padx=(10, 0))
            
            # Back to login
            back_label = ctk.CTkLabel(scrollable_frame, text="Đã có tài khoản?",
                                    font=("Segoe UI", 13),
                                    text_color="#64748b")
            back_label.pack(pady=(15, 10))
            
            back_btn = ctk.CTkButton(scrollable_frame, 
                                    text="Quay lại đăng nhập",
                                    command=self.create_login_ui,
                                    height=48, 
                                    font=("Segoe UI", 14, "bold"),
                                    fg_color="transparent", 
                                    border_width=2,
                                    border_color="#667eea",
                                    text_color="#667eea",
                                    hover_color="#f1f5f9",
                                    corner_radius=10,
                                    cursor="hand2")
            back_btn.pack(fill="x", pady=(0, 20))
            
    def create_forgot_password_ui(self):
            """UI cho tính năng quên mật khẩu."""
            self.clear_window()
            self.title("🔑 Quên Mật Khẩu - Hệ Thống Đặt Vé Xe Khách")
            
            main_frame = ctk.CTkFrame(self, fg_color="transparent")
            main_frame.pack(expand=True, fill="both", padx=50, pady=50)
            
            icon_container = ctk.CTkFrame(main_frame, fg_color="transparent")
            icon_container.pack(pady=(0, 30))
            
            icon_frame = ctk.CTkFrame(icon_container, fg_color="#f59e0b", corner_radius=30,
                                    border_width=4, border_color="#d97706",
                                    width=140, height=140)
            icon_frame.pack()
            icon_frame.pack_propagate(False)
            
            icon_label = ctk.CTkLabel(icon_frame, text="🔐", font=("Segoe UI Emoji", 70))
            icon_label.place(relx=0.5, rely=0.5, anchor="center")
            
            title_label = ctk.CTkLabel(main_frame, text="Quên Mật Khẩu", 
                                    font=("Segoe UI", 38, "bold"),
                                    text_color="#1f2937")
            title_label.pack(pady=(0, 12))
            
            subtitle_label = ctk.CTkLabel(main_frame, 
                                        text="Nhập email để nhận mã OTP khôi phục mật khẩu", 
                                        font=("Segoe UI", 16),
                                        text_color="#6b7280")
            subtitle_label.pack(pady=(0, 40))
            
            email_label = ctk.CTkLabel(main_frame, text="📧 Địa chỉ Email", 
                                    font=("Segoe UI", 14, "bold"), text_color="#374151")
            email_label.pack(anchor="w", pady=(0, 10))
            
            self.forgot_email = ctk.CTkEntry(main_frame, placeholder_text="example@gmail.com",
                                            height=55, font=("Segoe UI", 15),
                                            border_width=2, corner_radius=12)
            self.forgot_email.pack(fill="x", pady=(0, 35))
            
            send_btn = ctk.CTkButton(main_frame, text="📧 Gửi Mã OTP",
                                    command=self.handle_forgot_password,
                                    height=58, font=("Segoe UI", 18, "bold"),
                                    fg_color="#f59e0b", hover_color="#d97706",
                                    corner_radius=15)
            send_btn.pack(fill="x", pady=(0, 20))
            
            back_btn = ctk.CTkButton(main_frame, text="◀ Quay Lại",
                                    command=self.create_login_ui,
                                    height=50, font=("Segoe UI", 16),
                                    fg_color="transparent",
                                    text_color="#667eea",
                                    hover_color="#f3f4f6",
                                    corner_radius=12)
            back_btn.pack()
            
            
    def create_otp_ui(self):
            self.clear_window()
            
            if self.otp_purpose == "reset":
                self.title("🔐 Xác Thực OTP - Khôi Phục Mật Khẩu")
                icon_emoji = "🔐"
                icon_bg = "#f59e0b"
                icon_border = "#d97706"
                title_text = "Xác Thực OTP"
                subtitle_text = f"Mã OTP khôi phục đã được gửi đến\n{self.temp_reset_email}"
            else:
                self.title("🔐 Xác Thực OTP - Hệ Thống Đặt Vé Xe Khách")
                icon_emoji = "✉️"
                icon_bg = "#10b981"
                icon_border = "#059669"
                title_text = "Xác Thực OTP"
                email_display = self.temp_register_data.get('email', '')
                subtitle_text = f"Mã OTP đã được gửi đến\n{email_display}"
            
            main_frame = ctk.CTkFrame(self, fg_color="transparent")
            main_frame.pack(expand=True, fill="both", padx=50, pady=50)
            
            icon_container = ctk.CTkFrame(main_frame, fg_color="transparent")
            icon_container.pack(pady=(0, 30))
            
            icon_frame = ctk.CTkFrame(icon_container, fg_color=icon_bg, corner_radius=30,
                                    border_width=4, border_color=icon_border,
                                    width=140, height=140)
            icon_frame.pack()
            icon_frame.pack_propagate(False)
            
            icon_label = ctk.CTkLabel(icon_frame, text=icon_emoji, font=("Segoe UI Emoji", 70))
            icon_label.place(relx=0.5, rely=0.5, anchor="center")
            
            title_label = ctk.CTkLabel(main_frame, text=title_text, 
                                    font=("Segoe UI", 38, "bold"),
                                    text_color="#1f2937")
            title_label.pack(pady=(0, 12))
            
            subtitle_label = ctk.CTkLabel(main_frame, 
                                        text=subtitle_text, 
                                        font=("Segoe UI", 16),
                                        text_color="#6b7280")
            subtitle_label.pack(pady=(0, 40))
            
            otp_label = ctk.CTkLabel(main_frame, text="Nhập mã OTP 6 chữ số", 
                                    font=("Segoe UI", 14, "bold"), text_color="#374151")
            otp_label.pack(anchor="w", pady=(0, 10))
            
            self.otp_entry = ctk.CTkEntry(main_frame, placeholder_text="000000",
                                        height=70, font=("Segoe UI", 32, "bold"),
                                        justify="center",
                                        border_width=3, corner_radius=15)
            self.otp_entry.pack(fill="x", pady=(0, 35))
            
            verify_btn = ctk.CTkButton(main_frame, text="✅ Xác Nhận",
                                    command=self.handle_verify_otp,
                                    height=58, font=("Segoe UI", 18, "bold"),
                                    fg_color="#667eea", hover_color="#5568d3",
                                    corner_radius=15)
            verify_btn.pack(fill="x", pady=(0, 18))
            
            resend_btn = ctk.CTkButton(main_frame, text="🔄 Gửi Lại Mã OTP",
                                    command=self.handle_resend_otp,
                                    height=50, font=("Segoe UI", 16),
                                    fg_color="transparent",
                                    text_color="#667eea",
                                    hover_color="#f3f4f6",
                                    corner_radius=12)
            resend_btn.pack(pady=(0, 12))
            
            cancel_btn = ctk.CTkButton(main_frame, text="❌ Hủy",
                                    command=self.handle_cancel_otp,
                                    height=50, font=("Segoe UI", 16),
                                    fg_color="transparent",
                                    text_color="#ef4444",
                                    hover_color="#fef2f2",
                                    corner_radius=12)
            cancel_btn.pack()


    def handle_forgot_password(self):
        """Xử lý yêu cầu quên mật khẩu."""
        email = self.forgot_email.get().strip()
        
        if not email:
            messagebox.showerror("Lỗi", "❌ Vui lòng nhập email!")
            return
        
        if not self.auth.validate_email(email):
            messagebox.showerror("Lỗi", "❌ Email không hợp lệ!")
            return
        
        # Kiểm tra rate limit
        can_send, rate_message = self.otp_service.can_send_otp(email)
        if not can_send:
            messagebox.showerror("Giới Hạn OTP", rate_message)
            return
        
        loading = self.show_loading("Đang kiểm tra email...")
        
        def check_and_send():
            try:
                # Kiểm tra email có tồn tại không
                if not self.auth.check_email_exists(email):
                    self.after(0, lambda: self.hide_loading())
                    self.after(0, lambda: messagebox.showerror("Lỗi", 
                        "❌ Email không tồn tại trong hệ thống!\n\n💡 Vui lòng kiểm tra lại hoặc đăng ký tài khoản mới."))
                    return
                
                # Lưu email tạm
                self.temp_reset_email = email
                
                # Tạo và gửi OTP
                self.after(0, lambda: loading.update_message("Đang gửi mã OTP..."))
                self.current_otp = self.otp_service.generate_otp()
                self.otp_created_at = time.time()
                self.otp_purpose = "reset"
                
                success, message = self.otp_service.send_otp_email(email, self.current_otp, "reset")
                
                self.after(0, lambda: self.hide_loading())
                
                if success:
                    self.otp_service.record_otp_sent(email)
                    self.after(0, lambda: messagebox.showinfo("Thành công", f"✅ {message}"))
                    self.after(0, lambda: self.create_otp_ui())
                else:
                    self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ {message}"))
            except Exception as e:
                self.after(0, lambda: self.hide_loading())
                self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ Có lỗi xảy ra: {e}"))
        
        thread = threading.Thread(target=check_and_send, daemon=True)
        thread.start()

    def create_reset_password_ui(self):
            """UI để nhập mật khẩu mới sau khi xác thực OTP."""
            self.clear_window()
            self.title("🔐 Đặt Lại Mật Khẩu")
            
            main_frame = ctk.CTkFrame(self, fg_color="transparent")
            main_frame.pack(expand=True, fill="both", padx=50, pady=50)
            
            icon_container = ctk.CTkFrame(main_frame, fg_color="transparent")
            icon_container.pack(pady=(0, 30))
            
            icon_frame = ctk.CTkFrame(icon_container, fg_color="#10b981", corner_radius=30,
                                    border_width=4, border_color="#059669",
                                    width=140, height=140)
            icon_frame.pack()
            icon_frame.pack_propagate(False)
            
            icon_label = ctk.CTkLabel(icon_frame, text="🔒", font=("Segoe UI Emoji", 70))
            icon_label.place(relx=0.5, rely=0.5, anchor="center")
            
            title_label = ctk.CTkLabel(main_frame, text="Đặt Lại Mật Khẩu", 
                                    font=("Segoe UI", 38, "bold"),
                                    text_color="#1f2937")
            title_label.pack(pady=(0, 12))
            
            subtitle_label = ctk.CTkLabel(main_frame, 
                                        text="Nhập mật khẩu mới cho tài khoản của bạn", 
                                        font=("Segoe UI", 16),
                                        text_color="#6b7280")
            subtitle_label.pack(pady=(0, 40))
            
            new_pw_label = ctk.CTkLabel(main_frame, text="🔒 Mật khẩu mới *", 
                                        font=("Segoe UI", 14, "bold"), text_color="#374151")
            new_pw_label.pack(anchor="w", pady=(0, 10))
            
            self.new_password = ctk.CTkEntry(main_frame, 
                                            placeholder_text="Ít nhất 8 ký tự, có chữ hoa, số, ký tự đặc biệt",
                                            show="●", height=55, font=("Segoe UI", 14),
                                            border_width=2, corner_radius=12)
            self.new_password.pack(fill="x", pady=(0, 25))
            
            confirm_pw_label = ctk.CTkLabel(main_frame, text="🔒 Xác nhận mật khẩu mới *", 
                                            font=("Segoe UI", 14, "bold"), text_color="#374151")
            confirm_pw_label.pack(anchor="w", pady=(0, 10))
            
            self.confirm_new_password = ctk.CTkEntry(main_frame, 
                                                    placeholder_text="Nhập lại mật khẩu mới",
                                                    show="●", height=55, font=("Segoe UI", 15),
                                                    border_width=2, corner_radius=12)
            self.confirm_new_password.pack(fill="x", pady=(0, 35))
            
            reset_btn = ctk.CTkButton(main_frame, text="✅ Đặt Lại Mật Khẩu",
                                    command=self.handle_reset_password,
                                    height=58, font=("Segoe UI", 18, "bold"),
                                    fg_color="#10b981", hover_color="#059669",
                                    corner_radius=15)
            reset_btn.pack(fill="x")
        
    def handle_cancel_otp(self):
            """Hủy xác thực OTP."""
            if self.otp_purpose == "reset":
                self.create_forgot_password_ui()
            else:
                self.create_register_ui()
            
    def open_main_app(self):
        if self.is_closing:
            return
        
        print("[Auth] 🚀 Mở CinemaClientApp...")
        
        # ✅ THÊM: Ẩn window trước
        self.withdraw()
        
        # ✅ THÊM: Delay nhỏ để cleanup tasks
        import time
        time.sleep(0.1)
        
        self.is_closing = True
        self.destroy()
        
        try:
            # ✅ Hiển thị thông tin phù hợp với user_type
            print(f"✅ Đăng nhập thành công!")
            
            if self.current_user.get('user_type') == 'employee':
                print(f"Thông tin nhân viên:")
                print(f"  - ID: {self.current_user['id']}")
                print(f"  - Tên: {self.current_user['name']}")
                print(f"  - Username: {self.current_user.get('username', 'N/A')}")
                print(f"  - SĐT: {self.current_user.get('phone', 'N/A')}")
                print(f"  - Chức vụ: {self.current_user.get('role_name', 'N/A')}")
            else:  # customer
                print(f"Thông tin khách hàng:")
                print(f"  - ID: {self.current_user['id']}")
                print(f"  - Tên: {self.current_user['name']}")
                print(f"  - Email: {self.current_user.get('email', 'N/A')}")
                print(f"  - SĐT: {self.current_user.get('phone', 'N/A')}")
            
            print(f"\n👉 Đang mở giao diện chính...")
            
            from ui_main import CinemaClientApp
            app = CinemaClientApp(user_data=self.current_user)
            app.mainloop()
        except Exception as e:
            print(f"[Auth] ❌ Lỗi mở app: {e}")
            import traceback
            traceback.print_exc()
            import sys
            sys.exit(1)
            
    def handle_send_otp(self):
            name = self.register_name.get().strip()
            phone = self.register_phone.get().strip()
            email = self.register_email.get().strip()
            password = self.register_password.get()
            confirm = self.register_confirm.get()
            
            # Validation
            if len(name) < 2:
                messagebox.showerror("Lỗi Xác Thực", "❌ Tên phải có ít nhất 2 ký tự!")
                return
            
            if not self.auth.validate_phone(phone):
                messagebox.showerror("Lỗi Xác Thực", "❌ Số điện thoại không hợp lệ!\n\n✅ Định dạng đúng: 0912345678")
                return
            
            if not self.auth.validate_email(email):
                messagebox.showerror("Lỗi Xác Thực", "❌ Email không hợp lệ!\n\n✅ Định dạng đúng: example@gmail.com")
                return
            
            # Kiểm tra độ mạnh mật khẩu
            is_strong, message = self.auth.validate_password_strength(password)
            if not is_strong:
                messagebox.showerror("Lỗi Xác Thực", message)
                return
            
            if password != confirm:
                messagebox.showerror("Lỗi Xác Thực", "❌ Mật khẩu xác nhận không khớp!")
                return
            
            # Kiểm tra rate limit
            can_send, rate_message = self.otp_service.can_send_otp(email)
            if not can_send:
                messagebox.showerror("Giới Hạn OTP", rate_message)
                return
            
            # Show loading
            loading = self.show_loading("Đang kiểm tra thông tin...")
            
            def check_and_send():
                try:
                    # Kiểm tra email và phone đã tồn tại
                    if self.auth.check_email_exists(email):
                        self.after(0, lambda: self.hide_loading())
                        self.after(0, lambda: messagebox.showerror("Lỗi", "❌ Email đã được đăng ký!"))
                        return
                    
                    if self.auth.check_phone_exists(phone):
                        self.after(0, lambda: self.hide_loading())
                        self.after(0, lambda: messagebox.showerror("Lỗi", "❌ Số điện thoại đã được đăng ký!"))
                        return
                    
                    # Lưu thông tin tạm
                    self.temp_register_data = {
                        'name': name,
                        'phone': phone,
                        'email': email,
                        'password': password
                    }
                    
                    # Tạo và gửi OTP
                    self.after(0, lambda: loading.update_message("Đang gửi mã OTP..."))
                    self.current_otp = self.otp_service.generate_otp()
                    self.otp_created_at = time.time()
                    self.otp_purpose = "register"
                    
                    success, message = self.otp_service.send_otp_email(email, self.current_otp, "register")
                    
                    self.after(0, lambda: self.hide_loading())
                    
                    if success:
                        self.otp_service.record_otp_sent(email)
                        self.after(0, lambda: messagebox.showinfo("Thành công", f"✅ {message}"))
                        self.after(0, lambda: self.create_otp_ui())
                    else:
                        self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ {message}"))
                except Exception as e:
                    self.after(0, lambda: self.hide_loading())
                    self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ Có lỗi xảy ra: {e}"))
            
            thread = threading.Thread(target=check_and_send, daemon=True)
            thread.start()
            
            
    def handle_resend_otp(self):
            """Gửi lại mã OTP."""
            email = None
            
            if self.otp_purpose == "reset":
                email = self.temp_reset_email
            else:
                email = self.temp_register_data.get('email', '')
            
            if not email:
                messagebox.showerror("Lỗi", "❌ Không tìm thấy email!")
                return
            
            # Kiểm tra rate limit
            can_send, rate_message = self.otp_service.can_send_otp(email)
            if not can_send:
                messagebox.showerror("Giới Hạn OTP", rate_message)
                return
            
            loading = self.show_loading("Đang gửi lại mã OTP...")
            
            def resend():
                try:
                    self.current_otp = self.otp_service.generate_otp()
                    self.otp_created_at = time.time()
                    success, message = self.otp_service.send_otp_email(email, self.current_otp, self.otp_purpose)
                    
                    self.after(0, lambda: self.hide_loading())
                    
                    if success:
                        self.otp_service.record_otp_sent(email)
                        self.after(0, lambda: messagebox.showinfo("Thành công", f"✅ {message}"))
                    else:
                        self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ {message}"))
                except Exception as e:
                    self.after(0, lambda: self.hide_loading())
                    self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ Có lỗi xảy ra: {e}"))
            
            thread = threading.Thread(target=resend, daemon=True)
            thread.start()
        
    def handle_verify_otp(self):
            """Xác nhận mã OTP."""
            entered_otp = self.otp_entry.get().strip()
            
            if not entered_otp:
                messagebox.showerror("Lỗi", "❌ Vui lòng nhập mã OTP!")
                return
            
            if len(entered_otp) != 6 or not entered_otp.isdigit():
                messagebox.showerror("Lỗi", "❌ Mã OTP phải là 6 chữ số!")
                return
            
            # Kiểm tra OTP hết hạn (5 phút)
            if time.time() - self.otp_created_at > 300:
                messagebox.showerror("Lỗi", 
                    "❌ Mã OTP đã hết hạn!\n\n⏰ Mã OTP chỉ có hiệu lực trong 5 phút.\nVui lòng gửi lại mã mới.")
                return
            
            if entered_otp != self.current_otp:
                messagebox.showerror("Lỗi", "❌ Mã OTP không đúng!\n\nVui lòng kiểm tra lại email hoặc gửi lại mã OTP.")
                return
            
            # OTP đúng
            if self.otp_purpose == "reset":
                # Chuyển đến màn hình đặt lại mật khẩu
                self.create_reset_password_ui()
            else:
                # Tiến hành đăng ký
                self.proceed_registration()
                
    def proceed_registration(self):
            """Đăng ký tài khoản sau khi xác thực OTP."""
            loading = self.show_loading("Đang tạo tài khoản...")
            
            def register():
                try:
                    name = self.temp_register_data.get('name', '')
                    phone = self.temp_register_data.get('phone', '')
                    email = self.temp_register_data.get('email', '')
                    password = self.temp_register_data.get('password', '')
                    
                    success, message = self.auth.register_customer(name, phone, email, password)
                    
                    self.after(0, lambda: self.hide_loading())
                    
                    if success:
                        self.temp_register_data = {}
                        self.after(0, lambda: messagebox.showinfo("Thành công", 
                            "✅ Đăng ký thành công!\n\n🎉 Bạn có thể đăng nhập ngay bây giờ."))
                        self.after(0, lambda: self.create_login_ui())
                    else:
                        self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ {message}"))
                except Exception as e:
                    self.after(0, lambda: self.hide_loading())
                    self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ Có lỗi xảy ra: {e}"))
            
            thread = threading.Thread(target=register, daemon=True)
            thread.start()
        
    def handle_reset_password(self):
            """Xử lý đặt lại mật khẩu."""
            new_password = self.new_password.get()
            confirm_password = self.confirm_new_password.get()
            
            if not new_password:
                messagebox.showerror("Lỗi", "❌ Vui lòng nhập mật khẩu mới!")
                return
            
            # Kiểm tra độ mạnh mật khẩu
            is_strong, message = self.auth.validate_password_strength(new_password)
            if not is_strong:
                messagebox.showerror("Lỗi Xác Thực", message)
                return
            
            if new_password != confirm_password:
                messagebox.showerror("Lỗi", "❌ Mật khẩu xác nhận không khớp!")
                return
            
            loading = self.show_loading("Đang cập nhật mật khẩu...")
            
            def reset():
                try:
                    success, message = self.auth.reset_password(self.temp_reset_email, new_password)
                    
                    self.after(0, lambda: self.hide_loading())
                    
                    if success:
                        self.temp_reset_email = None
                        self.after(0, lambda: messagebox.showinfo("Thành công", 
                            "✅ Đổi mật khẩu thành công!\n\n🎉 Bạn có thể đăng nhập với mật khẩu mới."))
                        self.after(0, lambda: self.create_login_ui())
                    else:
                        self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ {message}"))
                except Exception as e:
                    self.after(0, lambda: self.hide_loading())
                    self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ Có lỗi xảy ra: {e}"))
            
            thread = threading.Thread(target=reset, daemon=True)
            thread.start()
            
            
    def handle_login(self):
        """Xử lý đăng nhập cho cả Customer và Employee"""
        if self.is_closing:
            return
        
        if hasattr(self, '_is_logging_in') and self._is_logging_in:
            print("[LOGIN] ⚠️ Đang xử lý login, bỏ qua request mới")
            return
        
        email_or_username = self.login_email.get().strip()
        password = self.login_password.get()
        
        if not email_or_username:
            field_name = "email" if self.login_mode == "customer" else "tên đăng nhập"
            messagebox.showerror("Lỗi", f"❌ Vui lòng nhập {field_name}!")
            return
        
        if not password:
            messagebox.showerror("Lỗi", "❌ Vui lòng nhập mật khẩu!")
            return
        
        # ✅ Validate email chỉ cho customer
        if self.login_mode == "customer" and not self.auth.validate_email(email_or_username):
            messagebox.showerror("Lỗi", "❌ Email không hợp lệ!")
            return
        
        # Đánh dấu đang login
        self._is_logging_in = True
        
        if hasattr(self, 'login_btn'):
            self.login_btn.configure(state="disabled", text="Đang đăng nhập...")
        
        loading = self.show_loading("Đang đăng nhập...")
        
        def login():
            try:
                # ✅ Gọi hàm login tương ứng
                if self.login_mode == "customer":
                    success, user_data, message = self.auth.login_customer(email_or_username, password)
                else:  # employee
                    success, user_data, message = self.login_employee(email_or_username, password)
                
                self.after(0, lambda: self.hide_loading())
                
                if success:
                    self.current_user = user_data
                    
                    # Thông báo khác nhau cho customer/employee
                    user_type_text = "Khách hàng" if user_data.get('user_type') == 'customer' else f"Nhân viên ({user_data.get('role_name', 'N/A')})"
                    
                    self.after(0, lambda: messagebox.showinfo("Thành công", 
                        f"✅ {message}\n\n🎉 Chào mừng {user_data['name']}!\n👤 Loại: {user_type_text}"))
                    
                    self.after(0, lambda: self.handle_login_success(user_data))
                else:
                    self._is_logging_in = False
                    if hasattr(self, 'login_btn'):
                        self.after(0, lambda: self.login_btn.configure(state="normal", text="Đăng Nhập"))
                    
                    self.after(0, lambda: messagebox.showerror("Lỗi", 
                        f"❌ {message}\n\n💡 Kiểm tra lại thông tin đăng nhập."))
            except Exception as e:
                self._is_logging_in = False
                if hasattr(self, 'login_btn'):
                    self.after(0, lambda: self.login_btn.configure(state="normal", text="Đăng Nhập"))
                
                self.after(0, lambda: self.hide_loading())
                self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ Có lỗi xảy ra: {e}"))
        
        thread = threading.Thread(target=login, daemon=True)
        thread.start()

    def login_employee(self, username, password):
        """Login employee từ bảng employees"""
        # ✅ Hash password trước khi gửi
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        # ✅ SỬA: Thêm wrapper "data" và đổi key thành "password"
        response = self.send_request({
            "action": "login_employee",
            "data": {  # ✅ THÊM wrapper này
                "username": username,
                "password": password_hash  # ✅ Key là "password", không phải "password_hash"
            }
        })
        
        if response.get('status') == 'success':
            data = response.get('data', {})
            employee_data = {
                "id": data.get('id'),
                "name": data.get('name'),
                "username": data.get('username'),
                "phone": data.get('phone'),
                "role_id": data.get('role_id'),
                "role_name": data.get('role_name'),  # ✅ Quan trọng!
                "user_type": "employee"  # ✅ Quan trọng!
            }
            return True, employee_data, "Đăng nhập thành công!"
        
        return False, None, response.get('message', 'Đăng nhập thất bại')

    def handle_login(self):
        """Xử lý đăng nhập cho cả Customer và Employee - CHỈ ĐỊNH NGHĨA MỘT LẦN"""
        if self.is_closing:
            return
        
        if hasattr(self, '_is_logging_in') and self._is_logging_in:
            print("[LOGIN] ⚠️ Đang xử lý login, bỏ qua request mới")
            return
        
        email_or_username = self.login_email.get().strip()
        password = self.login_password.get()
        
        if not email_or_username:
            field_name = "email" if self.login_mode == "customer" else "tên đăng nhập"
            messagebox.showerror("Lỗi", f"❌ Vui lòng nhập {field_name}!")
            return
        
        if not password:
            messagebox.showerror("Lỗi", "❌ Vui lòng nhập mật khẩu!")
            return
        
        if self.login_mode == "customer" and not self.auth.validate_email(email_or_username):
            messagebox.showerror("Lỗi", "❌ Email không hợp lệ!")
            return
        
        self._is_logging_in = True
        
        if hasattr(self, 'login_btn'):
            self.login_btn.configure(state="disabled", text="Đang đăng nhập...")
        
        loading = self.show_loading("Đang đăng nhập...")
        
        def login():
            try:
                if self.login_mode == "customer":
                    success, user_data, message = self.auth.login_customer(email_or_username, password)
                else:
                    success, user_data, message = self.login_employee(email_or_username, password)
                
                self.after(0, lambda: self.hide_loading())
                
                if success:
                    self.current_user = user_data
                    user_type_text = "Khách hàng" if user_data.get('user_type') == 'customer' else f"Nhân viên ({user_data.get('role_name', 'N/A')})"
                    
                    self.after(0, lambda: messagebox.showinfo("Thành công", 
                        f"✅ {message}\n\n🎉 Chào mừng {user_data['name']}!\n👤 Loại: {user_type_text}"))
                    
                    self.after(0, lambda: self.handle_login_success(user_data))
                else:
                    self._is_logging_in = False
                    if hasattr(self, 'login_btn'):
                        self.after(0, lambda: self.login_btn.configure(state="normal", text="Đăng Nhập"))
                    
                    self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ {message}\n\n💡 Kiểm tra lại thông tin đăng nhập."))
            except Exception as e:
                self._is_logging_in = False
                if hasattr(self, 'login_btn'):
                    self.after(0, lambda: self.login_btn.configure(state="normal", text="Đăng Nhập"))
                
                self.after(0, lambda: self.hide_loading())
                self.after(0, lambda: messagebox.showerror("Lỗi", f"❌ Có lỗi xảy ra: {e}"))
        
        thread = threading.Thread(target=login, daemon=True)
        thread.start()

    def login_employee(self, username, password):
        """Login employee từ bảng employees"""
        # ✅ SỬA: Gửi plain password để server verify bcrypt
        response = self.send_request({
            "action": "login_employee",
            "data": {
                "username": username,
                "password": password  # ✅ GỬI plain password
            }
        })
        
        if response.get('status') == 'success':
            data = response.get('data', {})
            employee_data = {
                "id": data.get('id'),
                "name": data.get('name'),
                "username": data.get('username'),
                "phone": data.get('phone'),
                "role_id": data.get('role_id'),
                "role_name": data.get('role_name'),
                "user_type": "employee"
            }
            return True, employee_data, "Đăng nhập thành công!"
        
        return False, None, response.get('message', 'Đăng nhập thất bại')
    def handle_login_success(self, user_data):
        """Xử lý khi đăng nhập thành công"""
        if self.is_closing:
            return
        
        print(f"[Auth] ✅ Login thành công: {user_data['name']}")
        
        if self.on_success_callback:
            print(f"[Auth] 🔄 Có callback, gọi callback để mở app mới...")
            self.is_closing = True
            self.withdraw()
            
            def call_callback():
                try:
                    self.destroy()
                    print("[Auth] ✅ Đã destroy auth window, gọi callback...")
                    self.on_success_callback(user_data)
                except Exception as e:
                    print(f"[Auth] ❌ Lỗi callback: {e}")
                    import traceback
                    traceback.print_exc()
            
            self.after(100, call_callback)
        else:
            print(f"[Auth] 🚀 Không có callback, mở app bình thường...")
            self.open_main_app()


if __name__ == "__main__":
    app = AuthApp()
    app.mainloop()