import pyodbc
from datetime import datetime, timedelta
import os
import hashlib
from dotenv import load_dotenv
import bcrypt

load_dotenv()

DB_DRIVER = os.getenv("DB_DRIVER")
DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")

CONN_STR = (
    f"DRIVER={{{DB_DRIVER}}};"
    f"SERVER={DB_SERVER};"
    f"DATABASE={DB_NAME};"
    "Trusted_Connection=yes;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

def create_and_seed():
    master_conn = pyodbc.connect(
        f"DRIVER={{{DB_DRIVER}}};SERVER={DB_SERVER};DATABASE=master;Trusted_Connection=yes;Encrypt=no",
        autocommit=True
    )
    master_cursor = master_conn.cursor()
    master_cursor.execute(
        f"IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = '{DB_NAME}') "
        f"CREATE DATABASE {DB_NAME};"
    )
    master_conn.close()

    conn = pyodbc.connect(CONN_STR, autocommit=True)
    cursor = conn.cursor()

    # Bảng thể loại phim
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='genres' AND xtype='U')
    CREATE TABLE genres (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(100) NOT NULL UNIQUE,
        description NVARCHAR(255)
    );
    """)

    # Bảng phim
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='movies' AND xtype='U')
    CREATE TABLE movies (
        id INT IDENTITY(1,1) PRIMARY KEY,
        title NVARCHAR(255) NOT NULL,
        description NVARCHAR(MAX),
        duration INT NOT NULL,
        release_date DATE,
        director NVARCHAR(100),
        cast NVARCHAR(500),
        rating NVARCHAR(10),
        poster_url NVARCHAR(500),
        trailer_url NVARCHAR(500),
        status NVARCHAR(20) DEFAULT 'showing'
    );
    """)

    # Bảng trung gian phim-thể loại
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='movie_genres' AND xtype='U')
    CREATE TABLE movie_genres (
        movie_id INT NOT NULL,
        genre_id INT NOT NULL,
        PRIMARY KEY (movie_id, genre_id),
        FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
        FOREIGN KEY (genre_id) REFERENCES genres(id) ON DELETE CASCADE
    );
    """)

    # Bảng rạp chiếu
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='cinemas' AND xtype='U')
    CREATE TABLE cinemas (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(255) NOT NULL,
        address NVARCHAR(500) NOT NULL,
        city NVARCHAR(100) NOT NULL,
        phone NVARCHAR(20),
        facilities NVARCHAR(500)
    );
    """)

    # Bảng phòng chiếu
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='screens' AND xtype='U')
    CREATE TABLE screens (
        id INT IDENTITY(1,1) PRIMARY KEY,
        cinema_id INT NOT NULL,
        screen_name NVARCHAR(50) NOT NULL,
        seat_capacity INT NOT NULL,
        screen_type NVARCHAR(50),
        status NVARCHAR(20) DEFAULT 'active',
        FOREIGN KEY (cinema_id) REFERENCES cinemas(id) ON DELETE CASCADE
    );
    """)

    # Bảng vai trò
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='roles' AND xtype='U')
    CREATE TABLE roles (
        id INT IDENTITY(1,1) PRIMARY KEY,
        role_name NVARCHAR(50) NOT NULL UNIQUE,
        description NVARCHAR(255)
    );
    """)

    # Bảng nhân viên
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='employees' AND xtype='U')
    CREATE TABLE employees (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(100) NOT NULL,
        username NVARCHAR(50) NOT NULL UNIQUE,
        password_hash NVARCHAR(255) NOT NULL,
        role_id INT NULL,
        phone NVARCHAR(20),
        cinema_id INT NULL,
        created_at DATETIME DEFAULT GETDATE(),
        user_type NVARCHAR(20) DEFAULT 'employee',
        FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE SET NULL,
        FOREIGN KEY (cinema_id) REFERENCES cinemas(id) ON DELETE SET NULL
    );
    """)

    # Seed dữ liệu vai trò
    cursor.execute("SELECT COUNT(*) FROM roles;")
    if cursor.fetchone()[0] == 0:
        roles = [
            ("Quản lý", "Người quản lý rạp chiếu phim"),
            ("Nhân viên bán vé", "Nhân viên bán vé tại quầy"),
            ("Kỹ thuật viên", "Nhân viên vận hành kỹ thuật")
        ]
        cursor.executemany("INSERT INTO roles (role_name, description) VALUES (?, ?);", roles)

    # Bảng suất chiếu
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='showtimes' AND xtype='U')
    CREATE TABLE showtimes (
        id INT IDENTITY(1,1) PRIMARY KEY,
        movie_id INT NOT NULL,
        screen_id INT NOT NULL,
        show_date DATE NOT NULL,
        show_time TIME NOT NULL,
        price FLOAT NOT NULL,
        available_seats INT NOT NULL,
        created_by INT NULL,
        FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
        FOREIGN KEY (screen_id) REFERENCES screens(id) ON DELETE CASCADE,
        FOREIGN KEY (created_by) REFERENCES employees(id) ON DELETE SET NULL
    );
    """)

    # Bảng khách hàng
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='customers' AND xtype='U')
    CREATE TABLE customers (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(100) NOT NULL,
        phone NVARCHAR(20) NOT NULL UNIQUE,
        email NVARCHAR(255),
        password_hash NVARCHAR(255),
        date_of_birth DATE,
        membership_level NVARCHAR(20) DEFAULT 'regular',
        created_at DATETIME DEFAULT GETDATE(),
        user_type NVARCHAR(20) DEFAULT 'customer'
    );
    """)

    # Bảng vé
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='tickets' AND xtype='U')
    CREATE TABLE tickets (
        id INT IDENTITY(1,1) PRIMARY KEY,
        showtime_id INT NOT NULL,
        customer_id INT NOT NULL,
        seat_number NVARCHAR(10) NOT NULL,
        price FLOAT NOT NULL,
        status NVARCHAR(20) NOT NULL DEFAULT 'pending',
        booking_time DATETIME DEFAULT GETDATE(),
        payment_method NVARCHAR(50),
        CONSTRAINT UQ_Ticket UNIQUE (showtime_id, seat_number),
        FOREIGN KEY (showtime_id) REFERENCES showtimes(id) ON DELETE CASCADE,
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    );
    """)

    # Bảng đồ ăn/nước
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='concessions' AND xtype='U')
    CREATE TABLE concessions (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(100) NOT NULL,
        description NVARCHAR(255),
        price FLOAT NOT NULL,
        category NVARCHAR(50),
        image_url NVARCHAR(500),
        status NVARCHAR(20) DEFAULT 'available'
    );
    """)

    # Bảng đơn hàng đồ ăn
    cursor.execute("""
    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='concession_orders' AND xtype='U')
    CREATE TABLE concession_orders (
        id INT IDENTITY(1,1) PRIMARY KEY,
        ticket_id INT NOT NULL,
        concession_id INT NOT NULL,
        quantity INT NOT NULL,
        unit_price FLOAT NOT NULL,
        FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
        FOREIGN KEY (concession_id) REFERENCES concessions(id)
    );
    """)


    # THÊM VÀO SAU PHẦN SEED EMPLOYEES
    cursor.execute("SELECT COUNT(*) FROM customers;")
    if cursor.fetchone()[0] == 0:
        # Tạo password hash cho khách hàng
        customer_password = bcrypt.hashpw("123456".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        customers_sample = [
            ("Nguyễn Văn A", "0901111111", "nguyenvana@email.com", customer_password, "1990-01-15", "regular"),
            ("Trần Thị B", "0902222222", "tranthib@email.com", customer_password, "1992-05-20", "vip"),
            ("Lê Văn C", "0903333333", "levanc@email.com", customer_password, "1988-11-30", "regular"),
            ("Phạm Thị D", "0904444444", "phamthid@email.com", customer_password, "1995-03-10", "regular"),
            ("Hoàng Văn E", "0905555555", "hoangvane@email.com", customer_password, "1993-07-25", "vip")
        ]
        
        cursor.executemany("""
            INSERT INTO customers (name, phone, email, password_hash, date_of_birth, membership_level)
            VALUES (?, ?, ?, ?, ?, ?)
        """, customers_sample)
        print("✅ Đã thêm dữ liệu khách hàng mẫu")

    # Seed dữ liệu mẫu
    cursor.execute("SELECT COUNT(*) FROM employees;")
    if cursor.fetchone()[0] == 0:
        sample_password = bcrypt.hashpw("123456".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        cursor.execute("SELECT id FROM roles WHERE role_name = N'Quản lý';")
        manager_role = cursor.fetchone()
        cursor.execute("SELECT id FROM roles WHERE role_name = N'Nhân viên bán vé';")
        staff_role = cursor.fetchone()
        cursor.execute("SELECT id FROM roles WHERE role_name = N'Kỹ thuật viên';")
        tech_role = cursor.fetchone()

        if manager_role and staff_role and tech_role:
            employees_sample = [
                ("Nguyễn Văn Quản", "admin", sample_password, manager_role[0], "0901234567", None),
                ("Trần Thị Vé", "staff1", sample_password, staff_role[0], "0912345678", None),
                ("Lê Văn Kỹ", "tech1", sample_password, tech_role[0], "0923456789", None)
            ]
            cursor.executemany("""
                INSERT INTO employees (name, username, password_hash, role_id, phone, cinema_id)
                VALUES (?, ?, ?, ?, ?, ?)
            """, employees_sample)

    cursor.execute("SELECT COUNT(*) FROM genres;")
    if cursor.fetchone()[0] == 0:
        genres_sample = [
            ("Hành động", "Phim hành động, võ thuật"),
            ("Hài", "Phim hài hước"),
            ("Kinh dị", "Phim kinh dị, ma quỷ"),
            ("Tình cảm", "Phim tình cảm, lãng mạn"),
            ("Khoa học viễn tưởng", "Phim khoa học viễn tưởng"),
            ("Hoạt hình", "Phim hoạt hình")
        ]
        cursor.executemany("INSERT INTO genres (name, description) VALUES (?, ?);", genres_sample)

    cursor.execute("SELECT COUNT(*) FROM cinemas;")
    if cursor.fetchone()[0] == 0:
        cinemas_sample = [
            ("CGV Vincom", "191 Bà Triệu, Hai Bà Trưng, Hà Nội", "Hà Nội", "0243.974.3333", "IMAX, 4DX"),
            ("Lotte Cinema Landmark", "720A Điện Biên Phủ, Quận 3, TP.HCM", "TP.HCM", "1900.545.436", "IMAX, ScreenX"),
            ("Galaxy Cinema", "116 Nguyễn Du, Quận 1, TP.HCM", "TP.HCM", "1900.2224", "Dolby Atmos")
        ]
        cursor.executemany("""
            INSERT INTO cinemas (name, address, city, phone, facilities)
            VALUES (?, ?, ?, ?, ?)
        """, cinemas_sample)

    cursor.execute("SELECT COUNT(*) FROM screens;")
    if cursor.fetchone()[0] == 0:
        cursor.execute("SELECT id FROM cinemas ORDER BY id;")
        cinema_rows = cursor.fetchall()
        if cinema_rows:
            screens_sample = []
            for cinema in cinema_rows[:2]:
                screens_sample.extend([
                    (cinema[0], "Phòng 1", 150, "Standard", "active"),
                    (cinema[0], "Phòng 2", 120, "VIP", "active"),
                    (cinema[0], "Phòng 3", 200, "IMAX", "active")
                ])
            cursor.executemany("""
                INSERT INTO screens (cinema_id, screen_name, seat_capacity, screen_type, status)
                VALUES (?, ?, ?, ?, ?)
            """, screens_sample)

    cursor.execute("SELECT COUNT(*) FROM movies;")
    if cursor.fetchone()[0] == 0:
        movies_sample = [
            ("Avengers: Endgame", "Các siêu anh hùng tập hợp để đánh bại Thanos", 181, "2019-04-26", "Russo Brothers", "Robert Downey Jr., Chris Evans", "PG-13", None, None, "showing"),
            ("Parasite", "Câu chuyện về hai gia đình thuộc hai tầng lớp khác nhau", 132, "2019-05-30", "Bong Joon-ho", "Song Kang-ho, Lee Sun-kyun", "R", None, None, "showing"),
            ("Toy Story 4", "Woody và những người bạn trong cuộc phiêu lưu mới", 100, "2019-06-21", "Josh Cooley", "Tom Hanks, Tim Allen", "G", None, None, "showing")
        ]
        cursor.executemany("""
            INSERT INTO movies (title, description, duration, release_date, director, cast, rating, poster_url, trailer_url, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, movies_sample)

    cursor.execute("SELECT COUNT(*) FROM concessions;")
    if cursor.fetchone()[0] == 0:
        concessions_sample = [
            ("Bỏng ngô lớn", "Bỏng ngô size L", 60000, "Đồ ăn", None, "available"),
            ("Coca Cola", "Nước ngọt 500ml", 30000, "Nước uống", None, "available"),
            ("Combo 1", "1 bỏng + 2 nước", 120000, "Combo", None, "available"),
            ("Nachos", "Nachos với phô mai", 50000, "Đồ ăn", None, "available")
        ]
        cursor.executemany("""
            INSERT INTO concessions (name, description, price, category, image_url, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, concessions_sample)

    cursor.execute("SELECT COUNT(*) FROM showtimes;")
    if cursor.fetchone()[0] == 0:
        cursor.execute("SELECT id FROM movies ORDER BY id;")
        movie_rows = cursor.fetchall()
        cursor.execute("SELECT id, seat_capacity FROM screens WHERE status='active' ORDER BY id;")
        screen_rows = cursor.fetchall()
        cursor.execute("""
            SELECT TOP 1 id FROM employees 
            WHERE role_id = (SELECT id FROM roles WHERE role_name=N'Quản lý')
        """)
        manager_row = cursor.fetchone()

        if movie_rows and screen_rows and manager_row:
            showtimes_to_insert = []
            manager_id = manager_row[0]
            count = 0
            day_offset = 0
            time_slots = ["09:00", "12:00", "15:00", "18:00", "21:00"]

            while count < 30:
                for movie in movie_rows:
                    for screen in screen_rows:
                        if count >= 30:
                            break
                        time_slot = time_slots[count % len(time_slots)]
                        show_date = (datetime.now() + timedelta(days=day_offset)).date()
                        price = 80000 if "VIP" in str(screen) else 60000
                        showtimes_to_insert.append((
                            movie[0], screen[0], show_date, time_slot, 
                            price, screen[1], manager_id
                        ))
                        count += 1
                day_offset += 1

            cursor.executemany("""
                INSERT INTO showtimes (movie_id, screen_id, show_date, show_time, price, available_seats, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, showtimes_to_insert)

    # Tạo các index
    cursor.execute("""
    IF NOT EXISTS (
        SELECT * FROM sys.indexes 
        WHERE name='idx_movies_status'
        AND object_id = OBJECT_ID('movies')
    )
    CREATE INDEX idx_movies_status ON movies(status);
    """)

    cursor.execute("""
    IF NOT EXISTS (
        SELECT * FROM sys.indexes 
        WHERE name='idx_showtimes_date_time'
        AND object_id = OBJECT_ID('showtimes')
    )
    CREATE INDEX idx_showtimes_date_time ON showtimes(show_date, show_time);
    """)

    cursor.execute("""
    IF NOT EXISTS (
        SELECT * FROM sys.indexes 
        WHERE name='idx_tickets_showtime_status'
        AND object_id = OBJECT_ID('tickets')
    )
    CREATE INDEX idx_tickets_showtime_status 
    ON tickets(showtime_id, status) INCLUDE(customer_id, booking_time);
    """)

    cursor.execute("""
    IF NOT EXISTS (
        SELECT * FROM sys.indexes 
        WHERE name='idx_tickets_customer'
        AND object_id = OBJECT_ID('tickets')
    )
    CREATE INDEX idx_tickets_customer 
    ON tickets(customer_id) INCLUDE(status, booking_time, showtime_id);
    """)

    cursor.execute("""
    IF NOT EXISTS (
        SELECT * FROM sys.indexes 
        WHERE name='idx_screens_cinema'
        AND object_id = OBJECT_ID('screens')
    )
    CREATE INDEX idx_screens_cinema ON screens(cinema_id);
    """)

    cursor.execute("""
    IF NOT EXISTS (
        SELECT * FROM sys.indexes 
        WHERE name='idx_employees_cinema'
        AND object_id = OBJECT_ID('employees')
    )
    CREATE INDEX idx_employees_cinema ON employees(cinema_id);
    """)

    conn.close()
    print("Database initialized successfully for Cinema Management System!")

if __name__ == "__main__":
    create_and_seed()