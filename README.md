# Hướng Dẫn Sử Dụng

## Cách cài đặt

**Yêu cầu:** Sử dụng **SQL Server**

1. **Clone project về máy:**
   ```bash
   git clone https://github.com/Giahuy0101/GK_LTM.git
   cd GK_LTM
   ```

2. **Sửa file `.env`**  
   Cập nhật thông tin kết nối database cho phù hợp với máy bạn.

3. **Cài đặt thư viện cần thiết:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Cách chạy chương trình

1. **Khởi tạo cơ sở dữ liệu:**
   ```bash
   python init_db.py
   ```

2. **Chạy server:**
   ```bash
   python -m server.main
   ```

3. **Mở cửa sổ mới và chạy client:**
   ```bash
   cd client
   python client.py
   ```

---

> 💡 **Lưu ý:**
> - Giữ cửa sổ server mở khi chạy client.  
> - Nếu gặp lỗi kết nối database, kiểm tra lại thông tin trong file `.env`.
