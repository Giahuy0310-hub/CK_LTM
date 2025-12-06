import pyodbc
from datetime import datetime, timedelta
import os
import logging
from dotenv import load_dotenv
import bcrypt

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv()

DB_DRIVER = os.getenv("DB_DRIVER", "{ODBC Driver 17 for SQL Server}")
DB_SERVER = os.getenv("DB_SERVER", "localhost")
DB_NAME = os.getenv("DB_NAME", "CinemaManagement")

CONN_STR = (
    f"DRIVER={{{DB_DRIVER}}};"
    f"SERVER={DB_SERVER};"
    f"DATABASE={DB_NAME};"
    "Trusted_Connection=yes;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

def get_connection(database='master'):
    try:
        if database == 'master':
            conn_str = f"DRIVER={{{DB_DRIVER}}};SERVER={DB_SERVER};DATABASE=master;Trusted_Connection=yes;Encrypt=no"
        else:
            conn_str = CONN_STR
        return pyodbc.connect(conn_str, autocommit=True)
    except Exception as e:
        logger.error(f"Connection failed: {e}")
        raise

def create_database():
    try:
        conn = get_connection('master')
        cursor = conn.cursor()
        cursor.execute(
            f"IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = '{DB_NAME}') "
            f"CREATE DATABASE {DB_NAME};"
        )
        conn.close()
        logger.info(f"✅ Database {DB_NAME} ready")
    except Exception as e:
        logger.error(f"Database creation failed: {e}")
        raise

def create_tables(cursor):
    tables = {
        'genres': """
            CREATE TABLE genres (
                id INT IDENTITY(1,1) PRIMARY KEY,
                name NVARCHAR(100) NOT NULL UNIQUE,
                description NVARCHAR(255),
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE()
            );
        """,
        'movies': """
            CREATE TABLE movies (
                id INT IDENTITY(1,1) PRIMARY KEY,
                title NVARCHAR(255) NOT NULL,
                description NVARCHAR(MAX),
                duration INT NOT NULL CHECK (duration > 0),
                release_date DATE,
                director NVARCHAR(100),
                cast NVARCHAR(500),
                rating NVARCHAR(10),
                poster_url NVARCHAR(500),
                trailer_url NVARCHAR(500),
                status NVARCHAR(20) DEFAULT 'showing' CHECK (status IN ('showing', 'coming_soon', 'ended')),
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE()
            );
        """,
        'movie_genres': """
            CREATE TABLE movie_genres (
                movie_id INT NOT NULL,
                genre_id INT NOT NULL,
                PRIMARY KEY (movie_id, genre_id),
                FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
                FOREIGN KEY (genre_id) REFERENCES genres(id) ON DELETE CASCADE
            );
        """,
        'cinemas': """
            CREATE TABLE cinemas (
                id INT IDENTITY(1,1) PRIMARY KEY,
                name NVARCHAR(255) NOT NULL,
                address NVARCHAR(500) NOT NULL,
                city NVARCHAR(100) NOT NULL,
                phone NVARCHAR(20),
                facilities NVARCHAR(500),
                status NVARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'maintenance')),
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE()
            );
        """,
        'screens': """
            CREATE TABLE screens (
                id INT IDENTITY(1,1) PRIMARY KEY,
                cinema_id INT NOT NULL,
                screen_name NVARCHAR(50) NOT NULL,
                seat_capacity INT NOT NULL CHECK (seat_capacity > 0),
                screen_type NVARCHAR(50) DEFAULT 'Standard',
                status NVARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'maintenance')),
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (cinema_id) REFERENCES cinemas(id) ON DELETE CASCADE,
                CONSTRAINT UQ_Cinema_Screen UNIQUE (cinema_id, screen_name)
            );
        """,
        'roles': """
            CREATE TABLE roles (
                id INT IDENTITY(1,1) PRIMARY KEY,
                role_name NVARCHAR(50) NOT NULL UNIQUE,
                description NVARCHAR(255),
                permissions NVARCHAR(MAX),
                created_at DATETIME DEFAULT GETDATE()
            );
        """,
        'employees': """
            CREATE TABLE employees (
                id INT IDENTITY(1,1) PRIMARY KEY,
                name NVARCHAR(100) NOT NULL,
                username NVARCHAR(50) NOT NULL UNIQUE,
                password_hash NVARCHAR(255) NOT NULL,
                role_id INT NULL,
                phone NVARCHAR(20),
                email NVARCHAR(255),
                cinema_id INT NULL,
                status NVARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'suspended')),
                last_login DATETIME NULL,
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE(),
                user_type NVARCHAR(20) DEFAULT 'employee',
                FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE SET NULL,
                FOREIGN KEY (cinema_id) REFERENCES cinemas(id) ON DELETE SET NULL
            );
        """,
        'showtimes': """
            CREATE TABLE showtimes (
                id INT IDENTITY(1,1) PRIMARY KEY,
                movie_id INT NOT NULL,
                screen_id INT NOT NULL,
                show_date DATE NOT NULL,
                show_time TIME NOT NULL,
                end_time TIME NOT NULL,
                price FLOAT NOT NULL CHECK (price >= 0),
                available_seats INT NOT NULL CHECK (available_seats >= 0),
                total_seats INT NOT NULL CHECK (total_seats > 0),
                status NVARCHAR(20) DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'ongoing', 'completed', 'cancelled')),
                created_by INT NULL,
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
                FOREIGN KEY (screen_id) REFERENCES screens(id) ON DELETE CASCADE,
                FOREIGN KEY (created_by) REFERENCES employees(id) ON DELETE SET NULL,
                CONSTRAINT UQ_Screen_DateTime UNIQUE (screen_id, show_date, show_time)
            );
        """,
        'customers': """
            CREATE TABLE customers (
                id INT IDENTITY(1,1) PRIMARY KEY,
                name NVARCHAR(100) NOT NULL,
                phone NVARCHAR(20) NOT NULL UNIQUE,
                email NVARCHAR(255) UNIQUE,
                password_hash NVARCHAR(255),
                date_of_birth DATE,
                membership_level NVARCHAR(20) DEFAULT 'regular' CHECK (membership_level IN ('regular', 'silver', 'gold', 'platinum', 'vip')),
                points INT DEFAULT 0 CHECK (points >= 0),
                status NVARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'blocked')),
                last_login DATETIME NULL,
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE(),
                user_type NVARCHAR(20) DEFAULT 'customer'
            );
        """,
        'tickets': """
            CREATE TABLE tickets (
                id INT IDENTITY(1,1) PRIMARY KEY,
                showtime_id INT NOT NULL,
                customer_id INT NOT NULL,
                seat_number NVARCHAR(10) NOT NULL,
                price FLOAT NOT NULL CHECK (price >= 0),
                discount FLOAT DEFAULT 0 CHECK (discount >= 0 AND discount <= 100),
                final_price FLOAT NOT NULL CHECK (final_price >= 0),
                status NVARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'booked', 'cancelled', 'used')),
                booking_time DATETIME DEFAULT GETDATE(),
                payment_method NVARCHAR(50),
                payment_status NVARCHAR(20) DEFAULT 'pending' CHECK (payment_status IN ('pending', 'paid', 'refunded', 'failed')),
                qr_code NVARCHAR(500),
                checked_in_at DATETIME NULL,
                CONSTRAINT UQ_Ticket UNIQUE (showtime_id, seat_number),
                FOREIGN KEY (showtime_id) REFERENCES showtimes(id) ON DELETE CASCADE,
                FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE NO ACTION
            );
        """,
        'concessions': """
            CREATE TABLE concessions (
                id INT IDENTITY(1,1) PRIMARY KEY,
                name NVARCHAR(100) NOT NULL,
                description NVARCHAR(255),
                price FLOAT NOT NULL CHECK (price >= 0),
                cost FLOAT DEFAULT 0 CHECK (cost >= 0),
                category NVARCHAR(50),
                image_url NVARCHAR(500),
                stock_quantity INT DEFAULT 0 CHECK (stock_quantity >= 0),
                status NVARCHAR(20) DEFAULT 'available' CHECK (status IN ('available', 'out_of_stock', 'discontinued')),
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE()
            );
        """,
        'concession_orders': """
            CREATE TABLE concession_orders (
                id INT IDENTITY(1,1) PRIMARY KEY,
                ticket_id INT NOT NULL,
                concession_id INT NOT NULL,
                quantity INT NOT NULL CHECK (quantity > 0),
                unit_price FLOAT NOT NULL CHECK (unit_price >= 0),
                total_price FLOAT NOT NULL CHECK (total_price >= 0),
                created_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
                FOREIGN KEY (concession_id) REFERENCES concessions(id) ON DELETE NO ACTION
            );
        """,
        'reviews': """
            CREATE TABLE reviews (
                id INT IDENTITY(1,1) PRIMARY KEY,
                movie_id INT NOT NULL,
                customer_id INT NOT NULL,
                rating INT NOT NULL CHECK (rating >= 1 AND rating <= 5),
                comment NVARCHAR(MAX),
                status NVARCHAR(20) DEFAULT 'approved' CHECK (status IN ('pending', 'approved', 'rejected')),
                created_at DATETIME DEFAULT GETDATE(),
                updated_at DATETIME DEFAULT GETDATE(),
                FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
                FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
                CONSTRAINT UQ_Customer_Movie_Review UNIQUE (customer_id, movie_id)
            );
        """,
        'promotions': """
            CREATE TABLE promotions (
                id INT IDENTITY(1,1) PRIMARY KEY,
                code NVARCHAR(50) NOT NULL UNIQUE,
                description NVARCHAR(255),
                discount_type NVARCHAR(20) CHECK (discount_type IN ('percentage', 'fixed_amount')),
                discount_value FLOAT NOT NULL CHECK (discount_value > 0),
                min_purchase FLOAT DEFAULT 0 CHECK (min_purchase >= 0),
                max_discount FLOAT NULL CHECK (max_discount >= 0),
                usage_limit INT NULL CHECK (usage_limit > 0),
                usage_count INT DEFAULT 0 CHECK (usage_count >= 0),
                start_date DATETIME NOT NULL,
                end_date DATETIME NOT NULL,
                status NVARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'expired')),
                created_at DATETIME DEFAULT GETDATE(),
                CHECK (end_date > start_date)
            );
        """,
        'audit_logs': """
            CREATE TABLE audit_logs (
                id INT IDENTITY(1,1) PRIMARY KEY,
                user_id INT NULL,
                user_type NVARCHAR(20),
                action NVARCHAR(100) NOT NULL,
                table_name NVARCHAR(100),
                record_id INT NULL,
                old_value NVARCHAR(MAX),
                new_value NVARCHAR(MAX),
                ip_address NVARCHAR(50),
                created_at DATETIME DEFAULT GETDATE()
            );
        """
    }
    
    for table_name, table_sql in tables.items():
        try:
            cursor.execute(f"""
                IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='{table_name}' AND xtype='U')
                {table_sql}
            """)
            logger.info(f"✅ Table {table_name} created/verified")
        except Exception as e:
            logger.error(f"Error creating table {table_name}: {e}")
            raise

def create_indexes(cursor):
    indexes = [
        ("idx_movies_status", "movies", "status"),
        ("idx_movies_release_date", "movies", "release_date DESC"),
        ("idx_showtimes_date_time", "showtimes", "show_date, show_time"),
        ("idx_showtimes_movie", "showtimes", "movie_id"),
        ("idx_showtimes_screen", "showtimes", "screen_id"),
        ("idx_tickets_showtime_status", "tickets", "showtime_id, status", "customer_id, booking_time"),
        ("idx_tickets_customer", "tickets", "customer_id", "status, booking_time, showtime_id"),
        ("idx_tickets_status", "tickets", "status"),
        ("idx_screens_cinema", "screens", "cinema_id"),
        ("idx_employees_cinema", "employees", "cinema_id"),
        ("idx_employees_username", "employees", "username"),
        ("idx_customers_phone", "customers", "phone"),
        ("idx_customers_email", "customers", "email"),
        ("idx_reviews_movie", "reviews", "movie_id"),
        ("idx_reviews_customer", "reviews", "customer_id"),
        ("idx_concession_orders_ticket", "concession_orders", "ticket_id"),
        ("idx_audit_logs_user", "audit_logs", "user_id, created_at DESC"),
        ("idx_promotions_code", "promotions", "code"),
    ]
    
    for idx_name, table, columns, *includes in indexes:
        include_clause = f" INCLUDE({includes[0]})" if includes else ""
        try:
            cursor.execute(f"""
                IF NOT EXISTS (
                    SELECT * FROM sys.indexes 
                    WHERE name='{idx_name}'
                    AND object_id = OBJECT_ID('{table}')
                )
                CREATE INDEX {idx_name} ON {table}({columns}){include_clause};
            """)
            logger.info(f"✅ Index {idx_name} created/verified")
        except Exception as e:
            logger.error(f"Error creating index {idx_name}: {e}")

def seed_roles(cursor):
    cursor.execute("SELECT COUNT(*) FROM roles;")
    if cursor.fetchone()[0] == 0:
        roles = [
            ("Admin", "Quản trị viên hệ thống", "all"),
            ("Quản lý", "Người quản lý rạp chiếu phim", "manage_cinema,manage_employees,view_reports"),
            ("Nhân viên bán vé", "Nhân viên bán vé tại quầy", "sell_tickets,view_showtimes"),
            ("Kỹ thuật viên", "Nhân viên vận hành kỹ thuật", "manage_screens,manage_showtimes")
        ]
        cursor.executemany("""
            INSERT INTO roles (role_name, description, permissions) 
            VALUES (?, ?, ?)
        """, roles)
        logger.info("✅ Roles seeded")

def seed_employees(cursor):
    cursor.execute("SELECT COUNT(*) FROM employees;")
    if cursor.fetchone()[0] == 0:
        admin_password = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        staff_password = bcrypt.hashpw("123456".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        cursor.execute("SELECT id FROM roles WHERE role_name = N'Admin';")
        admin_role = cursor.fetchone()
        cursor.execute("SELECT id FROM roles WHERE role_name = N'Quản lý';")
        manager_role = cursor.fetchone()
        cursor.execute("SELECT id FROM roles WHERE role_name = N'Nhân viên bán vé';")
        staff_role = cursor.fetchone()
        cursor.execute("SELECT id FROM roles WHERE role_name = N'Kỹ thuật viên';")
        tech_role = cursor.fetchone()

        if all([admin_role, manager_role, staff_role, tech_role]):
            employees = [
                ("Administrator", "admin", admin_password, admin_role[0], "0900000000", "admin@cinema.com", None, "active"),
                ("Nguyễn Văn Quản", "manager1", staff_password, manager_role[0], "0901234567", "manager1@cinema.com", None, "active"),
                ("Trần Thị Vé", "staff1", staff_password, staff_role[0], "0912345678", "staff1@cinema.com", None, "active"),
                ("Lê Văn Kỹ", "tech1", staff_password, tech_role[0], "0923456789", "tech1@cinema.com", None, "active")
            ]
            cursor.executemany("""
                INSERT INTO employees (name, username, password_hash, role_id, phone, email, cinema_id, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, employees)
            logger.info("✅ Employees seeded")

def seed_customers(cursor):
    cursor.execute("SELECT COUNT(*) FROM customers;")
    if cursor.fetchone()[0] == 0:
        customer_password = bcrypt.hashpw("123456".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        customers = [
            ("Nguyễn Văn A", "0901111111", "nguyenvana@email.com", customer_password, "1990-01-15", "regular", 100, "active"),
            ("Trần Thị B", "0902222222", "tranthib@email.com", customer_password, "1992-05-20", "vip", 5000, "active"),
            ("Lê Văn C", "0903333333", "levanc@email.com", customer_password, "1988-11-30", "silver", 500, "active"),
            ("Phạm Thị D", "0904444444", "phamthid@email.com", customer_password, "1995-03-10", "regular", 200, "active"),
            ("Hoàng Văn E", "0905555555", "hoangvane@email.com", customer_password, "1993-07-25", "gold", 1500, "active")
        ]
        
        cursor.executemany("""
            INSERT INTO customers (name, phone, email, password_hash, date_of_birth, membership_level, points, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, customers)
        logger.info("✅ Customers seeded")

def seed_genres(cursor):
    cursor.execute("SELECT COUNT(*) FROM genres;")
    if cursor.fetchone()[0] == 0:
        genres = [
            ("Hành động", "Phim hành động, võ thuật"),
            ("Hài", "Phim hài hước, giải trí"),
            ("Kinh dị", "Phim kinh dị, ma quỷ"),
            ("Tình cảm", "Phim tình cảm, lãng mạn"),
            ("Khoa học viễn tưởng", "Phim khoa học viễn tưởng"),
            ("Hoạt hình", "Phim hoạt hình, animation"),
            ("Phiêu lưu", "Phim phiêu lưu, mạo hiểm"),
            ("Kịch", "Phim kịch tính, nghệ thuật"),
            ("Gia đình", "Phim cho gia đình"),
            ("Tài liệu", "Phim tài liệu")
        ]
        cursor.executemany("""
            INSERT INTO genres (name, description) 
            VALUES (?, ?)
        """, genres)
        logger.info("✅ Genres seeded")

def seed_cinemas(cursor):
    cursor.execute("SELECT COUNT(*) FROM cinemas;")
    if cursor.fetchone()[0] == 0:
        cinemas = [
            ("CGV Vincom Center", "191 Bà Triệu, Hai Bà Trưng", "Hà Nội", "0243.974.3333", "IMAX, 4DX, Dolby Atmos", "active"),
            ("Lotte Cinema Landmark", "720A Điện Biên Phủ, Quận 3", "TP.HCM", "1900.545.436", "IMAX, ScreenX, Dolby Atmos", "active"),
            ("Galaxy Cinema Nguyễn Du", "116 Nguyễn Du, Quận 1", "TP.HCM", "1900.2224", "Dolby Atmos, Premium", "active"),
            ("BHD Star Cineplex", "3/2 Street, Quận 10", "TP.HCM", "1900.2099", "IMAX, Gold Class", "active")
        ]
        cursor.executemany("""
            INSERT INTO cinemas (name, address, city, phone, facilities, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, cinemas)
        logger.info("✅ Cinemas seeded")

def seed_screens(cursor):
    cursor.execute("SELECT COUNT(*) FROM screens;")
    if cursor.fetchone()[0] == 0:
        cursor.execute("SELECT id FROM cinemas ORDER BY id;")
        cinema_rows = cursor.fetchall()
        if cinema_rows:
            screens = []
            screen_types = ["Standard", "VIP", "IMAX", "4DX", "Premium"]
            for cinema in cinema_rows:
                for i in range(1, 6):
                    screen_type = screen_types[(i-1) % len(screen_types)]
                    capacity = 120 if screen_type == "VIP" else (200 if screen_type == "IMAX" else 150)
                    screens.append((cinema[0], f"Phòng {i}", capacity, screen_type, "active"))
            
            cursor.executemany("""
                INSERT INTO screens (cinema_id, screen_name, seat_capacity, screen_type, status)
                VALUES (?, ?, ?, ?, ?)
            """, screens)
            logger.info("✅ Screens seeded")

def seed_movies(cursor):
    cursor.execute("SELECT COUNT(*) FROM movies;")
    if cursor.fetchone()[0] == 0:
        movies = [
            ("Avengers: Endgame", "Các siêu anh hùng tập hợp để đánh bại Thanos và cứu vũ trụ", 181, "2019-04-26", "Russo Brothers", "Robert Downey Jr., Chris Evans, Scarlett Johansson", "PG-13", None, None, "showing"),
            ("Parasite", "Câu chuyện về hai gia đình thuộc hai tầng lớp xã hội khác nhau", 132, "2019-05-30", "Bong Joon-ho", "Song Kang-ho, Lee Sun-kyun, Cho Yeo-jeong", "R", None, None, "showing"),
            ("Toy Story 4", "Woody và những người bạn trong cuộc phiêu lưu mới đầy cảm động", 100, "2019-06-21", "Josh Cooley", "Tom Hanks, Tim Allen, Annie Potts", "G", None, None, "showing"),
            ("Joker", "Câu chuyện về sự trỗi dậy của kẻ phản diện huyền thoại", 122, "2019-10-04", "Todd Phillips", "Joaquin Phoenix, Robert De Niro", "R", None, None, "showing"),
            ("The Lion King", "Simba trở về để đòi lại vương quốc của mình", 118, "2019-07-19", "Jon Favreau", "Donald Glover, Beyoncé, James Earl Jones", "PG", None, None, "showing"),
            ("Spider-Man: Far From Home", "Peter Parker đối mặt với mối đe dọa mới tại châu Âu", 129, "2019-07-02", "Jon Watts", "Tom Holland, Jake Gyllenhaal, Zendaya", "PG-13", None, None, "showing"),
            ("Frozen II", "Elsa và Anna trong hành trình khám phá nguồn gốc phép thuật", 103, "2019-11-22", "Chris Buck, Jennifer Lee", "Kristen Bell, Idina Menzel, Josh Gad", "PG", None, None, "coming_soon"),
            ("John Wick 3", "John Wick chiến đấu để sống sót với giá treo thưởng 14 triệu đô", 131, "2019-05-17", "Chad Stahelski", "Keanu Reeves, Halle Berry, Ian McShane", "R", None, None, "showing")
        ]
        cursor.executemany("""
            INSERT INTO movies (title, description, duration, release_date, director, cast, rating, poster_url, trailer_url, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, movies)
        logger.info("✅ Movies seeded")

def seed_concessions(cursor):
    """Thêm dữ liệu mẫu cho concessions"""
    cursor.execute("SELECT COUNT(*) FROM concessions;")
    if cursor.fetchone()[0] == 0:
        concessions = [
            # (name, description, price, cost, category, stock_quantity)
            ("Bắp nước lớn", "Bắp nước vàng ngon lành", 50000, 15000, "Bắp nước", 100),
            ("Bắp nước vừa", "Bắp nước vàng ngon lành", 35000, 10000, "Bắp nước", 100),
            ("Bắp nước nhỏ", "Bắp nước vàng ngon lành", 25000, 8000, "Bắp nước", 100),
            ("Nước ngọt Coca lớn", "Coca lạnh mát", 40000, 12000, "Nước ngọt", 80),
            ("Nước ngọt Coca vừa", "Coca lạnh mát", 30000, 9000, "Nước ngọt", 80),
            ("Nước ngọt Sprite", "Sprite sảng khoái", 30000, 9000, "Nước ngọt", 60),
            ("Nước cam tươi", "Cam vắt tươi", 35000, 12000, "Nước trái cây", 50),
            ("Nước dâu tây", "Dâu tây tươi", 40000, 14000, "Nước trái cây", 40),
            ("Hotdog", "Hotdog nóng hổi", 45000, 18000, "Đồ ăn", 50),
            ("Bánh kẹp phô mai", "Bánh mềm phô mai", 50000, 20000, "Đồ ăn", 40),
            ("Khoai tây chiên", "Khoai tây giòn rụm", 35000, 12000, "Đồ ăn", 60),
            ("Kẹo bắp nước", "Kẹo bắp nước ngọt", 15000, 5000, "Kẹo", 100),
            ("Socola", "Socola ngon tuyệt", 20000, 7000, "Kẹo", 80),
            ("Kẹo mút", "Kẹo nhiều màu", 10000, 3000, "Kẹo", 100),
        ]
        cursor.executemany("""
            INSERT INTO concessions (name, description, price, cost, category, stock_quantity, status)
            VALUES (?, ?, ?, ?, ?, ?, 'available')
        """, concessions)
        logger.info("✅ Concessions seeded")

def seed_showtimes(cursor):
    cursor.execute("SELECT COUNT(*) FROM showtimes;")
    if cursor.fetchone()[0] == 0:
        cursor.execute("SELECT id, duration FROM movies WHERE status='showing' ORDER BY id;")
        movie_rows = cursor.fetchall()
        cursor.execute("SELECT id, seat_capacity, screen_type FROM screens WHERE status='active' ORDER BY id;")
        screen_rows = cursor.fetchall()
        cursor.execute("""
            SELECT TOP 1 id FROM employees 
            WHERE role_id = (SELECT id FROM roles WHERE role_name=N'Quản lý')
        """)
        manager_row = cursor.fetchone()

        if movie_rows and screen_rows and manager_row:
            showtimes = []
            manager_id = manager_row[0]
            time_slots = ["09:00", "12:00", "15:00", "18:00", "21:00"]
            
            for day_offset in range(7):
                show_date = (datetime.now() + timedelta(days=day_offset)).date()
                for screen in screen_rows[:4]:
                    screen_id, capacity, screen_type = screen
                    for time_slot in time_slots:
                        movie = movie_rows[len(showtimes) % len(movie_rows)]
                        movie_id, duration = movie
                        
                        start_time = datetime.strptime(time_slot, "%H:%M")
                        end_time = start_time + timedelta(minutes=duration + 15)
                        
                        if screen_type == "VIP":
                            price = 120000
                        elif screen_type == "IMAX":
                            price = 150000
                        elif screen_type == "4DX":
                            price = 180000
                        else:
                            price = 80000
                        
                        showtimes.append((
                            movie_id, screen_id, show_date, time_slot,
                            end_time.strftime("%H:%M:%S"), price, capacity, capacity, "scheduled", manager_id
                        ))

            cursor.executemany("""
                INSERT INTO showtimes (movie_id, screen_id, show_date, show_time, end_time, price, available_seats, total_seats, status, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, showtimes)
            logger.info(f"✅ {len(showtimes)} showtimes seeded")

def seed_promotions(cursor):
    logger.info("⏭️  Promotions table created (no seed data - UI not implemented yet)")

def create_and_seed():
    try:
        create_database()
        
        conn = get_connection(DB_NAME)
        cursor = conn.cursor()
        
        logger.info("Creating tables...")
        create_tables(cursor)
        
        logger.info("Creating indexes...")
        create_indexes(cursor)
        
        logger.info("Seeding data...")
        seed_roles(cursor)
        seed_employees(cursor)
        seed_customers(cursor)
        seed_genres(cursor)
        seed_cinemas(cursor)
        seed_screens(cursor)
        seed_movies(cursor)
        seed_concessions(cursor)
        seed_showtimes(cursor)
        seed_promotions(cursor)
        
        conn.close()
        
        logger.info("=" * 60)
        logger.info("🎉 Database initialization completed successfully!")
        logger.info("=" * 60)
        logger.info("\n📋 Default accounts:")
        logger.info("  Admin: username='admin', password='admin123'")
        logger.info("  Manager: username='manager1', password='123456'")
        logger.info("  Staff: username='staff1', password='123456'")
        logger.info("  Customer: phone='0901111111', password='123456'")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise

if __name__ == "__main__":
    create_and_seed()