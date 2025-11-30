import customtkinter as ctk
from tkinter import messagebox
import datetime
from typing import Dict, Any, List


class StatisticsSidebar:
    """Module sidebar thống kê hệ thống"""
    
    def __init__(self, parent_frame, send_request_callback):
        self.parent = parent_frame
        self.send_request = send_request_callback
        self.stats_data = {}
        
        self.colors = {
            "primary": "#1E4F91",
            "success": "#28a745",
            "danger": "#d9534f",
            "warning": "#ffc107",
            "info": "#17a2b8",
            "light_bg": "#F1F5FB",
            "white": "#FFFFFF",
            "text_primary": "#1E4F91",
            "text_secondary": "#6c757d",
            "text_dark": "#333333"
        }
        
    def render(self):
        """Render giao diện sidebar thống kê"""
        self.main_frame = ctk.CTkScrollableFrame(
            self.parent,
            fg_color=self.colors["light_bg"],
            corner_radius=15
        )
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        self._render_header()
        self._render_overview_stats()
        self._render_revenue_stats()
        self._render_vehicle_stats()
        self._render_route_stats()
        self._render_employee_stats()
        
        self.refresh_stats()
    
    def _render_header(self):
        """Header với tiêu đề và nút refresh"""
        header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            header,
            text="📊 Thống kê Hệ thống",
            font=("Segoe UI", 28, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(side="left")
        
        ctk.CTkButton(
            header,
            text="🔄 Làm mới",
            width=120,
            fg_color=self.colors["primary"],
            command=self.refresh_stats
        ).pack(side="right")
    
    def _render_overview_stats(self):
        """Thống kê tổng quan"""
        section = ctk.CTkFrame(self.main_frame, fg_color=self.colors["white"], corner_radius=12)
        section.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            section,
            text="📈 Tổng quan",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(pady=(15, 10))
        
        stats_grid = ctk.CTkFrame(section, fg_color="transparent")
        stats_grid.pack(fill="x", padx=15, pady=(0, 15))
        
        self.overview_cards = {}
        overview_items = [
            ("total_customers", "👥 Tổng khách hàng", "0", self.colors["primary"]),
            ("total_tickets", "🎫 Tổng vé đã bán", "0", self.colors["success"]),
            ("total_routes", "🛣️ Số tuyến đường", "0", self.colors["info"]),
            ("total_vehicles", "🚌 Số xe hoạt động", "0", self.colors["warning"])
        ]
        
        for i, (key, label, value, color) in enumerate(overview_items):
            row = i // 2
            col = i % 2
            
            card = ctk.CTkFrame(stats_grid, fg_color=self.colors["light_bg"], corner_radius=10)
            card.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
            stats_grid.grid_columnconfigure(col, weight=1)
            
            ctk.CTkLabel(
                card,
                text=label,
                font=("Segoe UI", 11),
                text_color=self.colors["text_secondary"]
            ).pack(pady=(10, 2))
            
            self.overview_cards[key] = ctk.CTkLabel(
                card,
                text=value,
                font=("Segoe UI", 20, "bold"),
                text_color=color
            )
            self.overview_cards[key].pack(pady=(0, 10))
    
    def _render_revenue_stats(self):
        """Thống kê doanh thu"""
        section = ctk.CTkFrame(self.main_frame, fg_color=self.colors["white"], corner_radius=12)
        section.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            section,
            text="💰 Doanh thu",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(pady=(15, 10))
        
        revenue_frame = ctk.CTkFrame(section, fg_color="transparent")
        revenue_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        self.revenue_cards = {}
        revenue_items = [
            ("today_revenue", "📅 Hôm nay", "0 VNĐ", self.colors["success"]),
            ("week_revenue", "📊 Tuần này", "0 VNĐ", self.colors["info"]),
            ("month_revenue", "📈 Tháng này", "0 VNĐ", self.colors["primary"])
        ]
        
        for i, (key, label, value, color) in enumerate(revenue_items):
            card = ctk.CTkFrame(revenue_frame, fg_color=self.colors["light_bg"], corner_radius=10)
            card.grid(row=0, column=i, padx=5, pady=5, sticky="ew")
            revenue_frame.grid_columnconfigure(i, weight=1)
            
            ctk.CTkLabel(
                card,
                text=label,
                font=("Segoe UI", 11),
                text_color=self.colors["text_secondary"]
            ).pack(pady=(10, 2))
            
            self.revenue_cards[key] = ctk.CTkLabel(
                card,
                text=value,
                font=("Segoe UI", 16, "bold"),
                text_color=color
            )
            self.revenue_cards[key].pack(pady=(0, 10))
    
    def _render_vehicle_stats(self):
        """Thống kê xe"""
        section = ctk.CTkFrame(self.main_frame, fg_color=self.colors["white"], corner_radius=12)
        section.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            section,
            text="🚌 Tình trạng xe",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(pady=(15, 10))
        
        vehicle_frame = ctk.CTkFrame(section, fg_color="transparent")
        vehicle_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        self.vehicle_cards = {}
        vehicle_items = [
            ("available_vehicles", "✅ Sẵn sàng", "0", self.colors["success"]),
            ("maintenance_vehicles", "🔧 Bảo dưỡng", "0", self.colors["warning"])
        ]
        
        for i, (key, label, value, color) in enumerate(vehicle_items):
            card = ctk.CTkFrame(vehicle_frame, fg_color=self.colors["light_bg"], corner_radius=10)
            card.grid(row=0, column=i, padx=5, pady=5, sticky="ew")
            vehicle_frame.grid_columnconfigure(i, weight=1)
            
            ctk.CTkLabel(
                card,
                text=label,
                font=("Segoe UI", 11),
                text_color=self.colors["text_secondary"]
            ).pack(pady=(10, 2))
            
            self.vehicle_cards[key] = ctk.CTkLabel(
                card,
                text=value,
                font=("Segoe UI", 18, "bold"),
                text_color=color
            )
            self.vehicle_cards[key].pack(pady=(0, 10))
    
    def _render_route_stats(self):
        """Thống kê tuyến đường hot"""
        section = ctk.CTkFrame(self.main_frame, fg_color=self.colors["white"], corner_radius=12)
        section.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            section,
            text="🔥 Top tuyến phổ biến",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(pady=(15, 10))
        
        self.top_routes_frame = ctk.CTkFrame(section, fg_color="transparent")
        self.top_routes_frame.pack(fill="x", padx=15, pady=(0, 15))
    
    def _render_employee_stats(self):
        """Thống kê nhân viên"""
        section = ctk.CTkFrame(self.main_frame, fg_color=self.colors["white"], corner_radius=12)
        section.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            section,
            text="👨‍💼 Nhân viên",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors["text_primary"]
        ).pack(pady=(15, 10))
        
        employee_frame = ctk.CTkFrame(section, fg_color="transparent")
        employee_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        self.employee_cards = {}
        employee_items = [
            ("total_drivers", "🚗 Tài xế", "0", self.colors["primary"]),
            ("total_assistants", "👤 Phụ xe", "0", self.colors["info"]),
            ("total_managers", "📋 Quản lý", "0", self.colors["success"])
        ]
        
        for i, (key, label, value, color) in enumerate(employee_items):
            card = ctk.CTkFrame(employee_frame, fg_color=self.colors["light_bg"], corner_radius=10)
            card.grid(row=0, column=i, padx=5, pady=5, sticky="ew")
            employee_frame.grid_columnconfigure(i, weight=1)
            
            ctk.CTkLabel(
                card,
                text=label,
                font=("Segoe UI", 11),
                text_color=self.colors["text_secondary"]
            ).pack(pady=(10, 2))
            
            self.employee_cards[key] = ctk.CTkLabel(
                card,
                text=value,
                font=("Segoe UI", 16, "bold"),
                text_color=color
            )
            self.employee_cards[key].pack(pady=(0, 10))
    
    def refresh_stats(self):
        """Load và cập nhật tất cả thống kê"""
        res = self.send_request({"action": "get_statistics"})
        
        if res and res.get("status") == "success":
            self.stats_data = res.get("data", {})
            self.update_all_displays()
        else:
            messagebox.showerror("❌ Lỗi", "Không thể tải thống kê.")
    
    def update_all_displays(self):
        """Cập nhật tất cả các hiển thị"""
        self._update_overview()
        self._update_revenue()
        self._update_vehicles()
        self._update_top_routes()
        self._update_employees()
    
    def _update_overview(self):
        """Cập nhật thống kê tổng quan"""
        self.overview_cards["total_customers"].configure(
            text=str(self.stats_data.get("total_customers", 0))
        )
        self.overview_cards["total_tickets"].configure(
            text=str(self.stats_data.get("total_tickets", 0))
        )
        self.overview_cards["total_routes"].configure(
            text=str(self.stats_data.get("total_routes", 0))
        )
        self.overview_cards["total_vehicles"].configure(
            text=str(self.stats_data.get("total_vehicles", 0))
        )
    
    def _update_revenue(self):
        """Cập nhật doanh thu"""
        today = self.stats_data.get("today_revenue", 0)
        week = self.stats_data.get("week_revenue", 0)
        month = self.stats_data.get("month_revenue", 0)
        
        self.revenue_cards["today_revenue"].configure(
            text=self._format_currency(today)
        )
        self.revenue_cards["week_revenue"].configure(
            text=self._format_currency(week)
        )
        self.revenue_cards["month_revenue"].configure(
            text=self._format_currency(month)
        )
    
    def _update_vehicles(self):
        """Cập nhật tình trạng xe"""
        available = self.stats_data.get("available_vehicles", 0)
        maintenance = self.stats_data.get("maintenance_vehicles", 0)
        
        self.vehicle_cards["available_vehicles"].configure(text=str(available))
        self.vehicle_cards["maintenance_vehicles"].configure(text=str(maintenance))
    
    def _update_top_routes(self):
        """Cập nhật top tuyến phổ biến"""
        for widget in self.top_routes_frame.winfo_children():
            widget.destroy()
        
        top_routes = self.stats_data.get("top_routes", [])
        
        if not top_routes:
            ctk.CTkLabel(
                self.top_routes_frame,
                text="Chưa có dữ liệu",
                font=("Segoe UI", 12),
                text_color=self.colors["text_secondary"]
            ).pack(pady=10)
            return
        
        for i, route in enumerate(top_routes[:5], 1):
            route_card = ctk.CTkFrame(
                self.top_routes_frame, 
                fg_color=self.colors["light_bg"], 
                corner_radius=8
            )
            route_card.pack(fill="x", pady=5)
            
            content = ctk.CTkFrame(route_card, fg_color="transparent")
            content.pack(fill="x", padx=10, pady=8)
            
            ctk.CTkLabel(
                content,
                text=f"#{i}",
                font=("Segoe UI", 14, "bold"),
                text_color=self.colors["primary"],
                width=30
            ).pack(side="left")
            
            info_frame = ctk.CTkFrame(content, fg_color="transparent")
            info_frame.pack(side="left", fill="x", expand=True, padx=10)
            
            ctk.CTkLabel(
                info_frame,
                text=f"{route.get('departure', '')} → {route.get('destination', '')}",
                font=("Segoe UI", 12, "bold"),
                text_color=self.colors["text_dark"],
                anchor="w"
            ).pack(anchor="w")
            
            ctk.CTkLabel(
                info_frame,
                text=f"🎫 {route.get('ticket_count', 0)} vé",
                font=("Segoe UI", 10),
                text_color=self.colors["text_secondary"],
                anchor="w"
            ).pack(anchor="w")
            
            ctk.CTkLabel(
                content,
                text=self._format_currency(route.get('revenue', 0)),
                font=("Segoe UI", 12, "bold"),
                text_color=self.colors["success"]
            ).pack(side="right")
    
    def _update_employees(self):
        """Cập nhật thống kê nhân viên"""
        drivers = self.stats_data.get("total_drivers", 0)
        assistants = self.stats_data.get("total_assistants", 0)
        managers = self.stats_data.get("total_managers", 0)
        
        self.employee_cards["total_drivers"].configure(text=str(drivers))
        self.employee_cards["total_assistants"].configure(text=str(assistants))
        self.employee_cards["total_managers"].configure(text=str(managers))
    
    @staticmethod
    def _format_currency(amount: float) -> str:
        """Format số tiền VNĐ"""
        if amount >= 1_000_000_000:
            return f"{amount/1_000_000_000:.1f}B VNĐ"
        elif amount >= 1_000_000:
            return f"{amount/1_000_000:.1f}M VNĐ"
        elif amount >= 1_000:
            return f"{amount/1_000:.0f}K VNĐ"
        else:
            return f"{amount:.0f} VNĐ"


def integrate_statistics_sidebar(parent_frame, send_request_func):
    """Tích hợp module vào ứng dụng chính"""
    module = StatisticsSidebar(parent_frame, send_request_func)
    module.render()
    return module