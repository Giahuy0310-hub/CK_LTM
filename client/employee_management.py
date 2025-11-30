#employee_management_module.py

import customtkinter as ctk
from tkinter import messagebox
from typing import List, Dict, Any


class EmployeeManagementModule:
    """Module quản lý nhân viên với giao diện hiện đại"""
    
    def __init__(self, parent_frame, send_request_callback):
        self.parent = parent_frame
        self.send_request = send_request_callback
        self.employees_data = []
        
        self.colors = {
            "primary": "#2B547E",
            "primary_hover": "#1E4F91",
            "success": "#28a745",
            "danger": "#d9534f",
            "warning": "#ffc107",
            "info": "#17a2b8",
            "light_bg": "#F1F5FB",
            "card_bg": "#F8FAFF",
            "white": "#FFFFFF",
            "border": "#D0D0D0",
            "text_primary": "#2B547E",
            "text_secondary": "#6c757d",
            "text_dark": "#333333"
        }
        
    def render(self):
        """Render giao diện chính"""
        try:
            if hasattr(self, 'main_frame') and self.main_frame.winfo_exists():
                try:
                    for widget in self.main_frame.winfo_children():
                        widget.destroy()
                    self.main_frame.destroy()
                except:
                    pass
            
            self.main_frame = ctk.CTkScrollableFrame(
                self.parent,
                fg_color=self.colors["light_bg"],
                corner_radius=15
            )
            self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
            
            self._render_header()
            self._render_tabs()
            self.show_employee_list()
        except:
            pass
    
    def _render_header(self):
        """Render header"""
        try:
            header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
            header.pack(fill="x", pady=(0, 20))
            
            ctk.CTkLabel(
                header,
                text="👔 Quản lý Nhân viên",
                font=("Segoe UI", 28, "bold"),
                text_color=self.colors["text_primary"]
            ).pack(side="left")
            
            ctk.CTkButton(
                header,
                text="🔄 Làm mới",
                width=120,
                fg_color=self.colors["primary"],
                hover_color=self.colors["primary_hover"],
                command=self.refresh_employees
            ).pack(side="right", padx=5)
        except:
            pass
    
    def _render_tabs(self):
        """Render tabs điều hướng"""
        try:
            tabs_frame = ctk.CTkFrame(self.main_frame, fg_color=self.colors["white"], corner_radius=12, height=60)
            tabs_frame.pack(fill="x", pady=(0, 20))
            tabs_frame.pack_propagate(False)
            
            self.tab_buttons = {}
            
            tabs = [
                ("list", "📋 Danh sách", self.show_employee_list),
                ("add", "➕ Thêm mới", self.show_add_employee),
                ("stats", "📊 Thống kê", self.show_stats)
            ]
            
            container = ctk.CTkFrame(tabs_frame, fg_color="transparent")
            container.pack(expand=True)
            
            for key, text, cmd in tabs:
                btn = ctk.CTkButton(
                    container,
                    text=text,
                    width=180,
                    height=40,
                    corner_radius=8,
                    font=("Segoe UI", 13, "bold"),
                    fg_color=self.colors["primary"],
                    hover_color=self.colors["primary_hover"],
                    command=lambda k=key, c=cmd: self._switch_tab(k, c)
                )
                btn.pack(side="left", padx=8, pady=10)
                self.tab_buttons[key] = btn
            
            self.current_tab = "list"
            self.tab_buttons["list"].configure(fg_color=self.colors["primary_hover"])
        except:
            pass
    
    def _switch_tab(self, tab_key: str, command):
        """Chuyển tab"""
        try:
            for key, btn in self.tab_buttons.items():
                btn.configure(fg_color=self.colors["primary"])
            
            self.tab_buttons[tab_key].configure(fg_color=self.colors["primary_hover"])
            self.current_tab = tab_key
            
            if hasattr(self, 'content_frame') and self.content_frame.winfo_exists():
                try:
                    for widget in self.content_frame.winfo_children():
                        widget.destroy()
                    self.content_frame.destroy()
                except:
                    pass
            
            try:
                self.main_frame.after(10, command)
            except:
                pass
        except:
            pass
    
    def show_employee_list(self):
        """Hiển thị danh sách nhân viên"""
        try:
            self.content_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
            self.content_frame.pack(fill="both", expand=True)
            
            search_frame = ctk.CTkFrame(self.content_frame, fg_color=self.colors["white"], corner_radius=12)
            search_frame.pack(fill="x", pady=(0, 15))
            
            search_container = ctk.CTkFrame(search_frame, fg_color="transparent")
            search_container.pack(pady=15)
            
            self.search_entry = ctk.CTkEntry(
                search_container,
                placeholder_text="🔍 Tìm theo tên, SĐT hoặc username...",
                width=400,
                height=40
            )
            self.search_entry.pack(side="left", padx=10)
            
            ctk.CTkButton(
                search_container,
                text="Tìm kiếm",
                width=100,
                height=40,
                fg_color=self.colors["primary"],
                hover_color=self.colors["primary_hover"],
                command=self.search_employees
            ).pack(side="left", padx=5)
            
            ctk.CTkButton(
                search_container,
                text="Reset",
                width=80,
                height=40,
                fg_color="gray",
                command=self.reset_search
            ).pack(side="left", padx=5)
            
            list_container = ctk.CTkFrame(self.content_frame, fg_color=self.colors["white"], corner_radius=12)
            list_container.pack(fill="both", expand=True)
            
            self.list_title = ctk.CTkLabel(
                list_container,
                text="👥 Danh sách nhân viên (0)",
                font=("Segoe UI", 18, "bold"),
                text_color=self.colors["text_primary"]
            )
            self.list_title.pack(pady=15)
            
            self.employees_list_frame = ctk.CTkScrollableFrame(
                list_container,
                fg_color="transparent",
                height=500
            )
            self.employees_list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 15))
            
            self.refresh_employees()
        except:
            pass
    
    def render_employee_card(self, employee: Dict[str, Any]):
        """Render card nhân viên"""
        try:
            card = ctk.CTkFrame(
                self.employees_list_frame,
                fg_color=self.colors["card_bg"],
                corner_radius=12,
                border_width=1,
                border_color=self.colors["border"]
            )
            card.pack(fill="x", pady=8, padx=5)
            
            header = ctk.CTkFrame(card, fg_color="transparent")
            header.pack(fill="x", pady=12, padx=15)
            
            role_icons = {"Tài xế": "🚗", "Phụ xe": "👨‍✈️", "Quản lý": "👔"}
            icon = role_icons.get(employee.get("role", ""), "👤")
            
            left = ctk.CTkFrame(header, fg_color="transparent")
            left.pack(side="left", fill="x", expand=True)
            
            name_frame = ctk.CTkFrame(left, fg_color="transparent")
            name_frame.pack(anchor="w")
            
            ctk.CTkLabel(name_frame, text=icon, font=("Segoe UI", 20)).pack(side="left", padx=(0, 10))
            ctk.CTkLabel(
                name_frame,
                text=employee.get("name", "N/A"),
                font=("Segoe UI", 16, "bold"),
                text_color=self.colors["text_primary"]
            ).pack(side="left")
            
            role = employee.get("role", "N/A")
            role_colors = {"Tài xế": self.colors["info"], "Phụ xe": self.colors["warning"], "Quản lý": self.colors["danger"]}
            
            ctk.CTkLabel(
                name_frame,
                text=role,
                font=("Segoe UI", 11, "bold"),
                text_color="white",
                fg_color=role_colors.get(role, "gray"),
                corner_radius=5,
                width=80,
                height=24
            ).pack(side="left", padx=10)
            
            info_text = f"📞 {employee.get('phone', 'N/A')} | 👤 {employee.get('username', 'N/A')}"
            ctk.CTkLabel(
                left,
                text=info_text,
                font=("Segoe UI", 13),
                text_color=self.colors["text_secondary"]
            ).pack(anchor="w", pady=(5, 0))
            
            actions = ctk.CTkFrame(header, fg_color="transparent")
            actions.pack(side="right")
            
            ctk.CTkButton(
                actions,
                text="✏️",
                width=40,
                fg_color=self.colors["info"],
                command=lambda: self.edit_employee(employee)
            ).pack(side="left", padx=3)
            
            ctk.CTkButton(
                actions,
                text="🗑️",
                width=40,
                fg_color=self.colors["danger"],
                command=lambda: self.delete_employee(employee)
            ).pack(side="left", padx=3)
        except:
            pass
    
    def show_add_employee(self):
        """Form thêm nhân viên"""
        try:
            self.content_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
            self.content_frame.pack(fill="both", expand=True)
            
            form_wrapper = ctk.CTkFrame(self.content_frame, fg_color="transparent")
            form_wrapper.pack(expand=True, fill="both", pady=40, padx=40)
            
            form_card = ctk.CTkFrame(
                form_wrapper,
                fg_color=self.colors["white"],
                corner_radius=15,
                width=600,
                height=700
            )
            form_card.pack(expand=True)
            form_card.pack_propagate(False)
            
            ctk.CTkLabel(
                form_card,
                text="➕ Thêm nhân viên mới",
                font=("Segoe UI", 22, "bold"),
                text_color=self.colors["text_primary"]
            ).pack(pady=(30, 20))
            
            form = ctk.CTkFrame(form_card, fg_color="transparent")
            form.pack(pady=20, padx=40, fill="both", expand=True)
            
            ctk.CTkLabel(form, text="👤 Họ và tên:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", pady=(15, 5))
            self.name_entry = ctk.CTkEntry(form, placeholder_text="Nhập họ tên đầy đủ...", width=500, height=40)
            self.name_entry.pack(pady=(0, 10))
            
            ctk.CTkLabel(form, text="📞 Số điện thoại:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", pady=(15, 5))
            self.phone_entry = ctk.CTkEntry(form, placeholder_text="Nhập số điện thoại...", width=500, height=40)
            self.phone_entry.pack(pady=(0, 10))
            
            ctk.CTkLabel(form, text="💼 Chức vụ:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", pady=(15, 5))
            self.role_var = ctk.StringVar(value="Tài xế")
            ctk.CTkOptionMenu(form, variable=self.role_var, values=["Tài xế", "Phụ xe", "Quản lý"], width=500, height=40).pack(pady=(0, 10))
            
            ctk.CTkLabel(form, text="🔐 Tên đăng nhập:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", pady=(15, 5))
            self.username_entry = ctk.CTkEntry(form, placeholder_text="Nhập username...", width=500, height=40)
            self.username_entry.pack(pady=(0, 10))
            
            ctk.CTkLabel(form, text="🔒 Mật khẩu:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", pady=(15, 5))
            self.password_entry = ctk.CTkEntry(form, placeholder_text="Nhập mật khẩu...", show="●", width=500, height=40)
            self.password_entry.pack(pady=(0, 10))
            
            btn_frame = ctk.CTkFrame(form_card, fg_color="transparent")
            btn_frame.pack(pady=(10, 30))
            
            ctk.CTkButton(
                btn_frame,
                text="✅ Tạo nhân viên",
                width=180,
                height=45,
                font=("Segoe UI", 14, "bold"),
                fg_color=self.colors["success"],
                hover_color="#218838",
                command=self.handle_create_employee
            ).pack(side="left", padx=10)
            
            ctk.CTkButton(
                btn_frame,
                text="🔄 Reset form",
                width=140,
                height=45,
                font=("Segoe UI", 14),
                fg_color="gray",
                command=self.reset_form
            ).pack(side="left", padx=10)
        except:
            pass
    
    def show_stats(self):
        """Hiển thị thống kê"""
        try:
            self.content_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
            self.content_frame.pack(fill="both", expand=True)
            
            stats_grid = ctk.CTkFrame(self.content_frame, fg_color="transparent")
            stats_grid.pack(fill="x", pady=(0, 20))
            
            total = len(self.employees_data)
            by_role = {}
            for emp in self.employees_data:
                role = emp.get("role", "Khác")
                by_role[role] = by_role.get(role, 0) + 1
            
            stats = [
                ("👥", "Tổng nhân viên", total, self.colors["primary"]),
                ("🚗", "Tài xế", by_role.get("Tài xế", 0), self.colors["info"]),
                ("👨‍✈️", "Phụ xe", by_role.get("Phụ xe", 0), self.colors["warning"]),
                ("👔", "Quản lý", by_role.get("Quản lý", 0), self.colors["danger"])
            ]
            
            for i, (icon, label, value, color) in enumerate(stats):
                card = ctk.CTkFrame(stats_grid, fg_color=self.colors["white"], corner_radius=12)
                card.grid(row=i//4, column=i%4, padx=10, pady=10, sticky="ew")
                stats_grid.grid_columnconfigure(i%4, weight=1)
                
                ctk.CTkLabel(card, text=icon, font=("Segoe UI", 32)).pack(pady=(20, 5))
                ctk.CTkLabel(card, text=label, font=("Segoe UI", 12), text_color=self.colors["text_secondary"]).pack()
                ctk.CTkLabel(card, text=str(value), font=("Segoe UI", 28, "bold"), text_color=color).pack(pady=(5, 20))
            
            chart_frame = ctk.CTkFrame(self.content_frame, fg_color=self.colors["white"], corner_radius=12)
            chart_frame.pack(fill="both", expand=True, pady=(0, 20))
            
            ctk.CTkLabel(
                chart_frame,
                text="📊 Biểu đồ phân bổ nhân viên",
                font=("Segoe UI", 18, "bold"),
                text_color=self.colors["text_primary"]
            ).pack(pady=20)
            
            for role, count in by_role.items():
                percent = (count / total * 100) if total > 0 else 0
                
                row = ctk.CTkFrame(chart_frame, fg_color="transparent")
                row.pack(fill="x", padx=40, pady=8)
                
                ctk.CTkLabel(row, text=role, font=("Segoe UI", 13, "bold"), width=100, anchor="w").pack(side="left")
                
                progress = ctk.CTkProgressBar(row, width=300, height=20)
                progress.set(percent / 100)
                progress.pack(side="left", padx=20)
                
                ctk.CTkLabel(row, text=f"{count} ({percent:.1f}%)", font=("Segoe UI", 13), text_color=self.colors["text_secondary"]).pack(side="left")
        except:
            pass
    
    def handle_create_employee(self):
        """Xử lý tạo nhân viên"""
        try:
            name = self.name_entry.get().strip()
            phone = self.phone_entry.get().strip()
            role = self.role_var.get()
            username = self.username_entry.get().strip()
            password = self.password_entry.get().strip()
            
            if not all([name, phone, role, username, password]):
                messagebox.showwarning("⚠️ Thiếu thông tin", "Vui lòng nhập đầy đủ thông tin nhân viên.")
                return
            
            res = self.send_request({
                "action": "add_employee",
                "data": {
                    "name": name,
                    "phone": phone,
                    "role": role,
                    "username": username,
                    "password": password
                }
            })
            
            if res and res.get("status") == "success":
                messagebox.showinfo("✅ Thành công", "Đã tạo nhân viên thành công!")
                self.reset_form()
                self.refresh_employees()
            elif res and res.get("status") == "error":
                messagebox.showerror("❌ Lỗi", res.get("message", "Lỗi khi tạo nhân viên."))
            else:
                messagebox.showerror("❌ Lỗi", "Không thể kết nối server.")
        except Exception as e:
            messagebox.showerror("❌ Lỗi", f"Lỗi kết nối: {str(e)}")
    
    def reset_form(self):
        """Reset form"""
        try:
            if hasattr(self, 'name_entry'):
                self.name_entry.delete(0, "end")
                self.phone_entry.delete(0, "end")
                self.username_entry.delete(0, "end")
                self.password_entry.delete(0, "end")
        except:
            pass
    
    def edit_employee(self, employee: Dict[str, Any]):
        """Sửa nhân viên"""
        try:
            popup = ctk.CTkToplevel()
            popup.title(f"✏️ Chỉnh sửa - {employee.get('name')}")
            popup.geometry("500x550")
            popup.grab_set()
            
            def on_close():
                try:
                    popup.grab_release()
                    popup.destroy()
                except:
                    pass
            
            popup.protocol("WM_DELETE_WINDOW", on_close)
            
            ctk.CTkLabel(
                popup,
                text="✏️ Chỉnh sửa nhân viên",
                font=("Segoe UI", 20, "bold"),
                text_color=self.colors["text_primary"]
            ).pack(pady=20)
            
            form = ctk.CTkFrame(popup, fg_color=self.colors["white"], corner_radius=10)
            form.pack(padx=30, pady=(0, 20), fill="both", expand=True)
            
            ctk.CTkLabel(form, text="👤 Họ tên:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", padx=20, pady=(15, 5))
            name_e = ctk.CTkEntry(form, placeholder_text="", width=400, height=40)
            name_e.pack(pady=(0, 10), padx=20)
            name_e.insert(0, employee.get("name", ""))
            
            ctk.CTkLabel(form, text="📞 SĐT:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", padx=20, pady=(15, 5))
            phone_e = ctk.CTkEntry(form, placeholder_text="", width=400, height=40)
            phone_e.pack(pady=(0, 10), padx=20)
            phone_e.insert(0, employee.get("phone", ""))
            
            ctk.CTkLabel(form, text="💼 Chức vụ:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", padx=20, pady=(15, 5))
            role_var = ctk.StringVar(value=employee.get("role", ""))
            ctk.CTkOptionMenu(form, variable=role_var, values=["Tài xế", "Phụ xe", "Quản lý"], width=440).pack(padx=20)
            
            ctk.CTkLabel(form, text="🔐 Username:", font=("Segoe UI", 13, "bold"), text_color=self.colors["text_dark"]).pack(anchor="w", padx=20, pady=(15, 5))
            username_e = ctk.CTkEntry(form, placeholder_text="", width=400, height=40)
            username_e.pack(pady=(0, 10), padx=20)
            username_e.insert(0, employee.get("username", ""))
            
            def save():
                try:
                    data = {
                        "id": employee.get("id"),
                        "name": name_e.get(),
                        "phone": phone_e.get(),
                        "role": role_var.get(),
                        "username": username_e.get()
                    }
                    
                    res = self.send_request({"action": "update_employee", "data": data})
                    if res and res.get("status") == "success":
                        messagebox.showinfo("✅ Thành công", "Đã cập nhật!")
                        on_close()
                        self.refresh_employees()
                    else:
                        messagebox.showerror("❌ Lỗi", res.get("message", "Không thể cập nhật."))
                except:
                    pass
            
            ctk.CTkButton(popup, text="💾 Lưu", width=150, height=40, fg_color=self.colors["success"], command=save).pack(pady=15)
        except:
            pass
    
    def delete_employee(self, employee: Dict[str, Any]):
        """Xóa nhân viên"""
        try:
            confirm = messagebox.askyesno("⚠️ Xác nhận", f"Xóa nhân viên '{employee.get('name')}'?")
            if confirm:
                res = self.send_request({"action": "delete_employee", "data": {"id": employee.get("id")}})
                if res and res.get("status") == "success":
                    messagebox.showinfo("✅ Thành công", "Đã xóa nhân viên.")
                    self.refresh_employees()
                else:
                    messagebox.showerror("❌ Lỗi", "Không thể xóa.")
        except:
            pass
    
    def search_employees(self):
        """Tìm kiếm nhân viên"""
        try:
            keyword = self.search_entry.get().strip().lower()
            if not keyword:
                self.render_employees_list(self.employees_data)
                return
            
            filtered = [
                e for e in self.employees_data
                if keyword in e.get("name", "").lower()
                or keyword in e.get("phone", "").lower()
                or keyword in e.get("username", "").lower()
            ]
            self.render_employees_list(filtered)
        except:
            pass
    
    def reset_search(self):
        """Reset tìm kiếm"""
        try:
            self.search_entry.delete(0, "end")
            self.render_employees_list(self.employees_data)
        except:
            pass
    
    def refresh_employees(self):
        """Làm mới dữ liệu"""
        try:
            res = self.send_request({"action": "get_employees"})
            if res and res.get("status") == "success":
                self.employees_data = res.get("data", [])
            else:
                self.employees_data = []
                messagebox.showwarning("⚠️ Cảnh báo", "Không thể tải danh sách nhân viên từ server.")
        except Exception as e:
            self.employees_data = []
            messagebox.showerror("❌ Lỗi", f"Lỗi kết nối: {str(e)}")
        
        try:
            if hasattr(self, 'employees_list_frame'):
                self.render_employees_list(self.employees_data)
        except:
            pass
    
    def render_employees_list(self, employees: List[Dict]):
        """Render danh sách"""
        try:
            for widget in self.employees_list_frame.winfo_children():
                widget.destroy()
            
            self.list_title.configure(text=f"👥 Danh sách nhân viên ({len(employees)})")
            
            if not employees:
                ctk.CTkLabel(
                    self.employees_list_frame,
                    text="📭 Không có nhân viên nào.",
                    font=("Segoe UI", 14),
                    text_color=self.colors["text_secondary"]
                ).pack(pady=50)
                return
            
            for emp in employees:
                self.render_employee_card(emp)
        except:
            pass


def integrate_employee_module(parent_frame, send_request_func):
    """Tích hợp module vào ứng dụng"""
    module = EmployeeManagementModule(parent_frame, send_request_func)
    module.render()
    return module