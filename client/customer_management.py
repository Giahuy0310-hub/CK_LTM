import customtkinter as ctk
from tkinter import messagebox
import datetime
import time
from typing import Optional, List, Dict, Any


class CustomerManagementModule:
    
    def __init__(self, parent_frame, send_request_callback, cached_data=None):
        self.parent = parent_frame
        self.send_request = send_request_callback
        self.customers_data = []
        self.filtered_customers = []
        
        self.cache = {}
        self.cache_ttl = {}
        self.cached_data = cached_data
        
        self.is_loading = False  # ✅ THÊM
        self.MAX_CACHE_SIZE = 50  # ✅ THÊM
        
        self.colors = {
            "primary": "#1E4F91",
            "primary_hover": "#163E73",
            "success": "#28a745",
            "danger": "#d9534f",
            "danger_hover": "#c9302c",
            "warning": "#ffc107",
            "info": "#17a2b8",
            "light_bg": "#F1F5FB",
            "card_bg": "#F8FAFF",
            "white": "#FFFFFF",
            "border": "#D0D0D0",
            "text_primary": "#1E4F91",
            "text_secondary": "#6c757d",
            "text_dark": "#333333"
        }
    
    # ✅ THÊM CACHE HELPERS
    def get_cached_data(self, cache_key):
        if cache_key in self.cache:
            expiry = self.cache_ttl.get(cache_key, 0)
            if time.time() < expiry:
                print(f"[CustomerCache] ✅ Hit '{cache_key}'")
                return self.cache[cache_key], True
            else:
                self.invalidate_cache(cache_key)
        print(f"[CustomerCache] ❌ Miss '{cache_key}'")
        return None, False
    
    def invalidate_cache(self, cache_key=None):
        if cache_key:
            self.cache.pop(cache_key, None)
            self.cache_ttl.pop(cache_key, None)
            print(f"[CustomerCache] 🗑️ Cleared '{cache_key}'")
        else:
            self.cache.clear()
            self.cache_ttl.clear()
            print("[CustomerCache] 🗑️ Cleared all")
        
    def render(self):
        """Render giao diện chính"""
        self.main_frame = ctk.CTkScrollableFrame(
            self.parent,
            fg_color=self.colors["light_bg"],
            corner_radius=15
        )
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        self._render_header()
        self._render_stats()
        self._render_search()
        self._render_customers_list()
        
        # ✅ KIỂM TRA CACHE TRƯỚC KHI LOAD
        if self.cached_data:
            print("[Customers] ✅ Dùng cache từ app")
            self.customers_data = self.cached_data
            self.update_stats()
            self.render_list()
        else:
            self.refresh_customers(show_loading=True)
    
    def _render_header(self):
        header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            header,
            text="👥 Quản lý Khách hàng",  # ✅ Đã sửa
            font=("Segoe UI", 28, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(side="left")
        
        ctk.CTkButton(
            header,
            text="🔄 Làm mới",
            width=120,
            fg_color=self.colors["primary"],
            hover_color=self.colors["primary_hover"],
            command=lambda: self.refresh_customers(force=True)  # ✅ Force reload
        ).pack(side="right")


    def _validate_customers_data(self, data):
        """Validate dữ liệu khách hàng từ server"""
        if not isinstance(data, list):
            raise ValueError("Dữ liệu phải là danh sách")
        
        for customer in data:
            if not isinstance(customer, dict):
                raise ValueError("Thông tin khách hàng không hợp lệ")
            
            # Kiểm tra các trường bắt buộc
            if 'id' not in customer:
                raise ValueError("Thiếu ID khách hàng")
            
            if 'name' not in customer:
                raise ValueError("Thiếu tên khách hàng")
            
            # Validate tickets nếu có
            tickets = customer.get('tickets', [])
            if not isinstance(tickets, list):
                raise ValueError(f"Dữ liệu vé của KH '{customer.get('name')}' không hợp lệ")
        
        return True

    # ✅ 3. Validate phone
    def _validate_phone(self, phone: str) -> bool:
        import re
        pattern = r'^(0[3|5|7|8|9])+([0-9]{8})$'
        return bool(re.match(pattern, phone))

    # ✅ 4. Cache với size limit
    def set_cached_data(self, cache_key, data, ttl=300):
        if len(self.cache) >= self.MAX_CACHE_SIZE:
            oldest_key = min(self.cache_ttl.keys(), 
                            key=lambda k: self.cache_ttl[k])
            self.invalidate_cache(oldest_key)
        
        self.cache[cache_key] = data
        self.cache_ttl[cache_key] = time.time() + ttl
        print(f"[CustomerCache] 💾 Saved '{cache_key}' (TTL: {ttl}s)")
    def _render_stats(self):
        stats_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        stats_frame.pack(fill="x", pady=(0, 20))
        
        self.stats_labels = {}
        stats = [
            ("total_customers", "👥 Tổng KH", "0", self.colors["primary"]),
            ("total_tickets", "🎫 Tổng vé", "0", self.colors["success"]),
            ("today_tickets", "📅 Vé hôm nay", "0", self.colors["warning"])
        ]
        
        for i, (key, label, value, color) in enumerate(stats):
            card = ctk.CTkFrame(stats_frame, fg_color=self.colors["white"], corner_radius=12)
            card.grid(row=0, column=i, padx=10, sticky="ew")
            stats_frame.grid_columnconfigure(i, weight=1)
            
            ctk.CTkLabel(
                card,
                text=label,
                font=("Segoe UI", 12),
                text_color=self.colors["text_secondary"]
            ).pack(pady=(15, 5))
            
            self.stats_labels[key] = ctk.CTkLabel(
                card,
                text=value,
                font=("Segoe UI", 24, "bold"),
                text_color=color
            )
            self.stats_labels[key].pack(pady=(0, 15))
    
    def _render_search(self):
        search_frame = ctk.CTkFrame(self.main_frame, fg_color=self.colors["white"], corner_radius=12)
        search_frame.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            search_frame,
            text="🔍 Tìm kiếm",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(pady=(15, 10))
        
        entry_frame = ctk.CTkFrame(search_frame, fg_color="transparent")
        entry_frame.pack(pady=(0, 15))
        
        self.phone_entry = ctk.CTkEntry(entry_frame, placeholder_text="Số điện thoại...", width=200)
        self.phone_entry.pack(side="left", padx=5)
        
        self.name_entry = ctk.CTkEntry(entry_frame, placeholder_text="Tên khách hàng...", width=200)
        self.name_entry.pack(side="left", padx=5)
        
        ctk.CTkButton(
            entry_frame,
            text="🔎 Tìm",
            width=100,
            fg_color=self.colors["primary"],
            hover_color=self.colors["primary_hover"],
            command=self.search_customers
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            entry_frame,
            text="↻ Reset",
            width=80,
            fg_color="gray",
            command=self.reset_search
        ).pack(side="left", padx=5)
    
    def _render_customers_list(self):
        list_frame = ctk.CTkFrame(self.main_frame, fg_color=self.colors["white"], corner_radius=12)
        list_frame.pack(fill="both", expand=True)
        
        self.list_title = ctk.CTkLabel(
            list_frame,
            text="📋 Danh sách khách hàng (0)",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors["text_primary"]
        )
        self.list_title.pack(pady=15)
        
        self.customers_frame = ctk.CTkScrollableFrame(
            list_frame,
            fg_color="transparent",
            height=600
        )
        self.customers_frame.pack(fill="both", expand=True, padx=20, pady=(0, 15))
    
    def render_customer_card(self, customer: Dict[str, Any]):
        """Render card thông tin khách hàng"""
        card = ctk.CTkFrame(self.customers_frame, fg_color=self.colors["white"], corner_radius=12)
        card.pack(fill="x", pady=8, padx=5)
        
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=20, pady=15)
        
        left = ctk.CTkFrame(content, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        
        ctk.CTkLabel(
            left,
            text=customer.get("name", "N/A"),
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors["text_primary"],
            anchor="w"
        ).pack(anchor="w")
        
        info_row = ctk.CTkFrame(left, fg_color="transparent")
        info_row.pack(anchor="w", pady=(5, 0))
        
        ctk.CTkLabel(
            info_row,
            text=f"📞 {customer.get('phone', 'N/A')}",
            font=("Segoe UI", 12),
            text_color=self.colors["text_secondary"]
        ).pack(side="left", padx=(0, 15))
        
        ticket_count = len(customer.get("tickets", []))
        ctk.CTkLabel(
            info_row,
            text=f"🎫 {ticket_count} vé",
            font=("Segoe UI", 12),
            text_color=self.colors["text_secondary"]
        ).pack(side="left")
        
        right = ctk.CTkFrame(content, fg_color="transparent")
        right.pack(side="right")
        
        ctk.CTkButton(
            right,
            text="📋",
            width=40,
            height=40,
            fg_color=self.colors["info"],
            command=lambda: self.show_customer_details(customer),
            corner_radius=8
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            right,
            text="🗑",
            width=40,
            height=40,
            fg_color=self.colors["danger"],
            hover_color=self.colors["danger_hover"],
            command=lambda: self.delete_customer(customer),
            corner_radius=8
        ).pack(side="left", padx=2)
    
    def render_ticket_item(self, parent, ticket: Dict[str, Any], detailed=False):
        try:
            bg_color = self.colors["light_bg"] if detailed else self.colors["white"]
            padding_x = 15 if detailed else 10
            padding_y = 12 if detailed else 8
            font_size = 14 if detailed else 13
            
            frame = ctk.CTkFrame(parent, fg_color=bg_color, corner_radius=10 if detailed else 8)
            frame.pack(fill="x", pady=5, padx=0 if detailed else 8)
            
            content = ctk.CTkFrame(frame, fg_color="transparent")
            content.pack(side="left", fill="both", expand=True, padx=padding_x, pady=padding_y)
            
            left = ctk.CTkFrame(content, fg_color="transparent")
            left.pack(side="left", fill="x", expand=True)
            
            movie_title = ticket.get('movie_title', 'N/A')
            route_text = f"🎬 {movie_title}"
            ctk.CTkLabel(
                left,
                text=route_text,
                font=("Segoe UI", font_size, "bold"),
                text_color=self.colors["text_primary"] if detailed else self.colors["text_dark"],
                anchor="w"
            ).pack(anchor="w")
            
            dep_time = self.format_datetime(ticket.get("show_time"))
            ctk.CTkLabel(
                left,
                text=f"⏰ {dep_time}",
                font=("Segoe UI", 12 if detailed else 11),
                text_color=self.colors["text_secondary"],
                anchor="w"
            ).pack(anchor="w", pady=(3, 0))
            
            if detailed:
                cinema_name = ticket.get("cinema_name", "N/A")
                screen_name = ticket.get("screen_name", "N/A")
                ctk.CTkLabel(
                    left,
                    text=f"🎭 {cinema_name} - {screen_name}",
                    font=("Segoe UI", 12),
                    text_color=self.colors["info"],
                    anchor="w"
                ).pack(anchor="w", pady=(3, 0))
            
            seat = ticket.get("seat_number")
            seat_text = f"💺 Ghế {seat}" if seat else "💺 Chưa chọn ghế"
            ctk.CTkLabel(
                left,
                text=seat_text,
                font=("Segoe UI", 12 if detailed else 11),
                text_color=self.colors["text_secondary"],
                anchor="w"
            ).pack(anchor="w", pady=(3, 0))
            
            right = ctk.CTkFrame(content, fg_color="transparent")
            right.pack(side="right")
            
            ctk.CTkButton(
                right,
                text="✏",
                width=35 if detailed else 40,
                height=35 if detailed else 40,
                fg_color=self.colors["primary"],
                hover_color=self.colors["primary_hover"],
                command=lambda: self.edit_ticket(ticket),
                corner_radius=8,
                font=("Segoe UI", 14)
            ).pack()
            
        except Exception as e:
            print(f"[ERROR] render_ticket_item: {e}")
            import traceback
            traceback.print_exc()
            
            error_frame = ctk.CTkFrame(parent, fg_color="#ffebee", corner_radius=8)
            error_frame.pack(fill="x", pady=5, padx=8)
            
            ctk.CTkLabel(
                error_frame,
                text=f"⚠️ Không thể hiển thị vé (ID: {ticket.get('id', 'N/A')})",
                font=("Segoe UI", 12),
                text_color="#c62828"
            ).pack(pady=10)

    def show_customer_details(self, customer: Dict[str, Any]):
        popup = ctk.CTkToplevel()
        popup.title(f"👤 Chi tiết - {customer.get('name')}")
        popup.geometry("700x700")
        popup.grab_set()
        
        header = ctk.CTkFrame(popup, fg_color=self.colors["primary"])
        header.pack(fill="x")
        
        ctk.CTkLabel(
            header,
            text=f"👤 {customer.get('name', 'N/A')}",
            font=("Segoe UI", 24, "bold"),
            text_color="white"
        ).pack(pady=20)
        
        content = ctk.CTkScrollableFrame(popup, fg_color=self.colors["light_bg"])
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        info_card = ctk.CTkFrame(content, fg_color=self.colors["white"], corner_radius=12)
        info_card.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            info_card,
            text="📋 Thông tin cơ bản",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(pady=15)
        
        info_items = [
            ("📞 Số điện thoại", customer.get("phone", "N/A")),
            ("📧 Email", customer.get("email", "N/A")),  # ✅ Thêm email
            ("🆔 ID", f"#{customer.get('id', 'N/A')}"),
            ("🎫 Tổng vé", str(len(customer.get("tickets", []))))
        ]
        
        for label, value in info_items:
            row = ctk.CTkFrame(info_card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=5)
            
            ctk.CTkLabel(
                row, 
                text=label, 
                font=("Segoe UI", 13), 
                text_color=self.colors["text_secondary"]
            ).pack(side="left")
            
            ctk.CTkLabel(
                row, 
                text=value, 
                font=("Segoe UI", 13, "bold"), 
                text_color=self.colors["text_dark"]
            ).pack(side="right")
        
        tickets_card = ctk.CTkFrame(content, fg_color=self.colors["white"], corner_radius=12)
        tickets_card.pack(fill="both", expand=True)
        
        ctk.CTkLabel(
            tickets_card,
            text=f"🎫 Danh sách vé ({len(customer.get('tickets', []))})",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(pady=15)
        
        tickets_list = ctk.CTkScrollableFrame(tickets_card, fg_color="transparent", height=350)
        tickets_list.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        for ticket in customer.get("tickets", []):
            self.render_ticket_item(tickets_list, ticket, detailed=True)
        
        ctk.CTkButton(
            popup,
            text="✖ Đóng",
            width=120,
            height=40,
            command=popup.destroy,
            fg_color="gray"
        ).pack(pady=20)

    def edit_ticket(self, ticket: Dict[str, Any]):
        messagebox.showinfo("🚧 Chức năng", "Chức năng chỉnh sửa vé đang được phát triển")
        # TODO: Implement ticket editing for cinema system

    def delete_customer(self, customer: Dict[str, Any]):
        ticket_count = len(customer.get('tickets', []))
        
        if ticket_count > 0:
            extra_warning = f"\n\n🚨 CẢNH BÁO: Khách hàng này có {ticket_count} vé!\n\nTất cả vé sẽ bị XÓA VĨNH VIỄN và KHÔNG THỂ KHÔI PHỤC."
            title = "🚨 XÁC NHẬN XÓA"
        else:
            extra_warning = ""
            title = "⚠ Xác nhận"
        
        confirm = messagebox.askyesno(
            title,
            f"Xóa khách hàng '{customer.get('name')}'?{extra_warning}"
        )
        
        if confirm:
            res = self.send_request({"action": "delete_customer", "data": {"id": customer.get("id")}})
            
            if res and res.get("status") == "success":
                messagebox.showinfo("✅ Thành công", "Đã xóa khách hàng.")
                self.invalidate_cache('customers')
                self.refresh_customers(force=True)
            else:
                messagebox.showerror("❌ Lỗi", res.get("message", "Không thể xóa."))
    
    def search_customers(self):
        phone = self.phone_entry.get().strip()
        name = self.name_entry.get().strip()
        
        if not (phone or name):
            messagebox.showwarning("⚠ Thiếu thông tin", "Nhập SĐT hoặc tên để tìm.")
            return
        
        if phone:
            # ✅ VALIDATE PHONE FORMAT
            if not self._validate_phone(phone):
                messagebox.showwarning(
                    "⚠️ Số điện thoại không hợp lệ",
                    "Vui lòng nhập số điện thoại 10 số bắt đầu bằng 03, 05, 07, 08, 09"
                )
                return
            
            cache_key = f"search_phone_{phone}"
            cached, is_cached = self.get_cached_data(cache_key)
            
            if is_cached:
                self.filtered_customers = cached
                self.render_list()
                return
            
            res = self.send_request({"action": "search_ticket", "data": {"phone": phone}})
            if res and res.get("status") == "success":
                self.filtered_customers = res.get("data", [])
                self.set_cached_data(cache_key, self.filtered_customers, ttl=120)
                self.render_list()
            else:
                messagebox.showerror("❌ Lỗi", res.get("message", "Không thể tìm."))
            return
        
        self.filtered_customers = [
            c for c in self.customers_data 
            if name.lower() in c.get("name", "").lower()
        ]
        self.render_list()
    
    def reset_search(self):
        self.phone_entry.delete(0, "end")
        self.name_entry.delete(0, "end")
        self.filtered_customers = []
        self.render_list()
    
    def refresh_customers(self, show_loading=False, force=False, retry_count=0):
        MAX_RETRIES = 3
        
        if self.is_loading:
            print("[Customers] ⚠️ Already loading")
            return
        
        if retry_count >= MAX_RETRIES:
            messagebox.showerror(
                "❌ Lỗi", 
                "Đã thử tải lại 3 lần nhưng không thành công.\nVui lòng kiểm tra kết nối mạng."
            )
            return
        
        if not force:
            cached, is_cached = self.get_cached_data('customers')
            if is_cached:
                print("[Customers] ✅ Dùng cache")
                self.customers_data = cached
                self.update_stats()
                self.render_list()
                return
        
        self.is_loading = True
        
        if show_loading:
            for widget in self.customers_frame.winfo_children():
                widget.destroy()
            
            loading_label = ctk.CTkLabel(
                self.customers_frame,
                text="⏳ Đang tải danh sách khách hàng...",
                font=("Segoe UI", 16),
                text_color=self.colors["text_secondary"]
            )
            loading_label.pack(expand=True, pady=50)
            self.parent.update()
        
        def load_data():
            try:
                res = self.send_request({"action": "get_customers"})
                
                if not res:
                    raise Exception("Không nhận được phản hồi từ server")
                
                if not isinstance(res, dict):
                    raise Exception("Dữ liệu không hợp lệ")
                
                if res.get("status") == "success":
                    raw_data = res.get("data", [])
                    
                    # ✅ VALIDATE DATA
                    self._validate_customers_data(raw_data)
                    
                    self.customers_data = raw_data
                    self.filtered_customers = []
                    
                    self.set_cached_data('customers', self.customers_data, ttl=300)
                    
                    self.update_stats()
                    self.render_list()
                else:
                    raise Exception(res.get("message", "Không thể tải danh sách"))
                    
            except Exception as e:
                print(f"[ERROR] refresh_customers: {e}")
                import traceback
                traceback.print_exc()
                
                for widget in self.customers_frame.winfo_children():
                    widget.destroy()
                
                error_frame = ctk.CTkFrame(self.customers_frame, fg_color="transparent")
                error_frame.pack(expand=True, pady=50)
                
                ctk.CTkLabel(
                    error_frame,
                    text="❌",
                    font=("Segoe UI", 60)
                ).pack()
                
                ctk.CTkLabel(
                    error_frame,
                    text="Không thể tải danh sách khách hàng",
                    font=("Segoe UI", 16, "bold"),
                    text_color=self.colors["danger"]
                ).pack(pady=10)
                
                ctk.CTkLabel(
                    error_frame,
                    text=str(e),
                    font=("Segoe UI", 12),
                    text_color=self.colors["text_secondary"]
                ).pack(pady=5)
                
                # ✅ CHỈ CHO RETRY NẾU CHƯA QUÁ MAX
                if retry_count < MAX_RETRIES:
                    ctk.CTkButton(
                        error_frame,
                        text=f"🔄 Thử lại ({retry_count + 1}/{MAX_RETRIES})",
                        command=lambda: self.refresh_customers(
                            show_loading=True, 
                            force=True,
                            retry_count=retry_count + 1
                        ),
                        fg_color=self.colors["primary"],
                        hover_color=self.colors["primary_hover"]
                    ).pack(pady=10)
                else:
                    ctk.CTkLabel(
                        error_frame,
                        text="Đã hết lượt thử lại. Vui lòng kiểm tra kết nối.",
                        font=("Segoe UI", 11),
                        text_color=self.colors["danger"]
                    ).pack(pady=10)
            
            finally:
                self.is_loading = False  # ✅ LUÔN RESET FLAG
        
        if show_loading:
            self.parent.after(100, load_data)
        else:
            load_data()
    
    def render_list(self):
        for widget in self.customers_frame.winfo_children():
            widget.destroy()
        
        display = self.filtered_customers if self.filtered_customers else self.customers_data
        
        self.list_title.configure(text=f"📋 Danh sách khách hàng ({len(display)})")
        
        if not display:
            ctk.CTkLabel(
                self.customers_frame,
                text="Không tìm thấy khách hàng nào.",
                font=("Segoe UI", 14),
                text_color=self.colors["text_secondary"]
            ).pack(pady=50)
            return
        
        for customer in display:
            self.render_customer_card(customer)
    
    def update_stats(self):
        total_customers = len(self.customers_data)
        total_tickets = sum(len(c.get("tickets", [])) for c in self.customers_data)
        
        today = datetime.datetime.now().date()
        today_tickets = 0
        
        for customer in self.customers_data:
            for ticket in customer.get("tickets", []):
                show_time = ticket.get("show_time")
                if show_time:
                    try:
                        dep_dt = self._parse_datetime(show_time)
                        if dep_dt and dep_dt.date() == today:
                            today_tickets += 1
                    except:
                        continue
        
        self.stats_labels["total_customers"].configure(text=str(total_customers))
        self.stats_labels["total_tickets"].configure(text=str(total_tickets))
        self.stats_labels["today_tickets"].configure(text=str(today_tickets))
    
    def _parse_datetime(self, dt_string: str) -> Optional[datetime.datetime]:
        if not dt_string:
            return None
        
        try:
            if "T" in dt_string:
                return datetime.datetime.fromisoformat(dt_string)
            else:
                return datetime.datetime.strptime(dt_string, "%Y-%m-%d %H:%M:%S")
        except:
            return None
    
    def format_datetime(self, dt_string: str) -> str:
        if not dt_string:
            return "N/A"
        
        dt = self._parse_datetime(dt_string)
        return dt.strftime("%H:%M %d/%m/%Y") if dt else dt_string


def integrate_customer_module(parent_frame, send_request_func, cached_data=None):
    """
    ✅ Tích hợp module với cache support
    """
    module = CustomerManagementModule(parent_frame, send_request_func, cached_data)
    module.render()
    return module