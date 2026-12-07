-- =============================================================================
-- StayGenius AI - Enterprise Hotel ERP MySQL Database Schema (Phase 1 & Phase 2)
-- Production Relational Schema for Rooms (with AI Dynamic Pricing), Guests,
-- Bookings, Payments, and Admin Users
-- =============================================================================

CREATE DATABASE IF NOT EXISTS staygenius_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE staygenius_db;

-- -----------------------------------------------------------------------------
-- 1. ROOMS TABLE (Phase 2 AI Dynamic Pricing Columns Included)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rooms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    number VARCHAR(20) NOT NULL UNIQUE,
    type VARCHAR(50) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    base_price DECIMAL(10, 2) NOT NULL,
    current_price DECIMAL(10, 2) NOT NULL,
    demand_score FLOAT NOT NULL DEFAULT 1.0,
    capacity INT NOT NULL DEFAULT 2,
    floor VARCHAR(20) NOT NULL DEFAULT 'Floor 1',
    bed_type VARCHAR(50) NOT NULL DEFAULT 'Double Bed',
    status ENUM('Available', 'Occupied', 'Reserved', 'Maintenance') NOT NULL DEFAULT 'Available',
    amenities TEXT,
    image VARCHAR(255),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_room_status (status),
    INDEX idx_room_type (type),
    INDEX idx_room_floor (floor)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 2. GUESTS TABLE
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS guests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    phone VARCHAR(30),
    id_proof VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_guest_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 3. BOOKINGS TABLE
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_code VARCHAR(50) NOT NULL UNIQUE,
    guest_id INT NULL,
    guest_name VARCHAR(100) NOT NULL,
    guest_email VARCHAR(100) NOT NULL,
    room_id INT NULL,
    room_number VARCHAR(20) NULL,
    preferred_room_type VARCHAR(50) NULL,
    special_requests TEXT NULL,
    check_in DATE NOT NULL,
    check_out DATE NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    status ENUM('Confirmed', 'Checked-In', 'Checked-Out', 'Reserved', 'Cancelled', 'Pending') NOT NULL DEFAULT 'Confirmed',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_booking_dates (check_in, check_out),
    INDEX idx_booking_status (status),
    INDEX idx_booking_room (room_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 4. PAYMENTS TABLE
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    payment_method VARCHAR(50) DEFAULT 'Online Booking',
    payment_status VARCHAR(50) DEFAULT 'Pending',
    payment_date DATE NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_payment_status (payment_status),
    INDEX idx_payment_date (payment_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 5. USERS / ADMINISTRATORS TABLE
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'General Manager',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =============================================================================
-- INITIAL OPERATIONAL SEED DATA (WITH BASE PRICE, DYNAMIC PRICE & DEMAND SCORE)
-- =============================================================================

INSERT IGNORE INTO rooms (number, type, price, base_price, current_price, demand_score, capacity, floor, bed_type, status, amenities, image, description) VALUES
('101', 'Standard', 2000.00, 2000.00, 2000.00, 1.00, 2, 'Floor 1', 'Double Bed', 'Available', 'Wi-Fi, AC, TV', 'https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80', 'Chic standard room with climate control and high-speed Wi-Fi.'),
('102', 'Deluxe', 3000.00, 3000.00, 3000.00, 1.35, 2, 'Floor 1', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Mini Bar', 'https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80', 'Spacious deluxe room with mini bar and 4K smart TV.'),
('103', 'Suite', 5000.00, 5000.00, 5000.00, 1.45, 4, 'Floor 1', 'King Bed', 'Available', 'Wi-Fi, AC, TV, Balcony', 'https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=800&q=80', 'Luxury suite offering scenic private balcony vistas.'),
('104', 'Standard', 2200.00, 2200.00, 2200.00, 0.95, 2, 'Floor 1', 'Twin Bed', 'Available', 'Wi-Fi, AC, TV, Work Desk', 'https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?auto=format&fit=crop&w=800&q=80', 'Ergonomic business room with high-speed fiber internet.'),
('105', 'Standard', 2000.00, 2000.00, 2000.00, 1.15, 2, 'Floor 1', 'Double Bed', 'Occupied', 'Wi-Fi, AC, TV', 'https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80', 'Comfortable double standard room.'),
('106', 'Deluxe', 3200.00, 3200.00, 3200.00, 1.30, 2, 'Floor 1', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Mini Bar', 'https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80', 'Deluxe king room with premium sound isolation.'),
('107', 'Deluxe', 3000.00, 3000.00, 3000.00, 1.25, 2, 'Floor 1', 'Queen Bed', 'Reserved', 'Wi-Fi, AC, TV', 'https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80', 'Reserved deluxe queen suite with garden view.'),
('108', 'Standard', 2100.00, 2100.00, 2100.00, 1.10, 2, 'Floor 1', 'Double Bed', 'Occupied', 'Wi-Fi, AC, TV', 'https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80', 'Cozy first-floor standard double room.'),
('109', 'Suite', 5200.00, 5200.00, 5200.00, 1.50, 4, 'Floor 1', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Balcony', 'https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=800&q=80', 'Grand garden suite with two king beds.'),
('110', 'Standard', 2000.00, 2000.00, 2000.00, 0.90, 2, 'Floor 1', 'Twin Bed', 'Maintenance', 'Wi-Fi, AC, TV', 'https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?auto=format&fit=crop&w=800&q=80', 'Quiet courtyard-facing twin room undergoing routine inspection.'),

('201', 'Deluxe', 3500.00, 3500.00, 3500.00, 1.40, 2, 'Floor 2', 'King Bed', 'Available', 'Wi-Fi, AC, TV, Mini Bar, Ocean View', 'https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80', 'High-floor deluxe room commanding stunning horizon views.'),
('202', 'Deluxe', 3200.00, 3200.00, 3200.00, 1.30, 3, 'Floor 2', 'Queen Bed', 'Occupied', 'Wi-Fi, AC, TV, Mini Bar', 'https://images.unsplash.com/photo-1591088398332-8a7791972843?auto=format&fit=crop&w=800&q=80', 'Family deluxe room accommodating up to 3 guests.'),
('203', 'Suite', 5500.00, 5500.00, 5500.00, 1.55, 4, 'Floor 2', 'King Bed', 'Available', 'Wi-Fi, AC, TV, Balcony, Jacuzzi', 'https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80', 'Luxury suite equipped with hydrotherapy jacuzzi tub.'),
('204', 'Suite', 4800.00, 4800.00, 4800.00, 1.45, 3, 'Floor 2', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Balcony', 'https://images.unsplash.com/photo-1631049307264-da0ec9d70304?auto=format&fit=crop&w=800&q=80', 'Corner suite with panoramic skyline vistas.'),
('205', 'Deluxe', 3400.00, 3400.00, 3400.00, 1.25, 2, 'Floor 2', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Mini Bar', 'https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80', 'Second-floor king room with work lounge.'),
('206', 'Deluxe', 3200.00, 3200.00, 3200.00, 1.20, 2, 'Floor 2', 'Queen Bed', 'Occupied', 'Wi-Fi, AC, TV', 'https://images.unsplash.com/photo-1591088398332-8a7791972843?auto=format&fit=crop&w=800&q=80', 'Mid-tier deluxe with rainfall shower.'),
('207', 'Suite', 5300.00, 5300.00, 5300.00, 1.50, 4, 'Floor 2', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Balcony', 'https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80', 'Premium balcony suite with luxury furnishings.'),
('208', 'Deluxe', 3300.00, 3300.00, 3300.00, 1.05, 2, 'Floor 2', 'Double Bed', 'Available', 'Wi-Fi, AC, TV', 'https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80', 'Clean double deluxe room ready for check-in.'),
('209', 'Executive Suite', 6800.00, 6800.00, 6800.00, 1.65, 4, 'Floor 2', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Lounge, Mini Bar', 'https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80', 'Spacious executive suite with private lounge.'),
('210', 'Deluxe', 3500.00, 3500.00, 3500.00, 1.35, 3, 'Floor 2', 'King Bed', 'Reserved', 'Wi-Fi, AC, TV, Mini Bar', 'https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80', 'Reserved deluxe suite for VIP arrival.'),

('301', 'Executive Suite', 7500.00, 7500.00, 7500.00, 1.60, 4, 'Floor 3', 'King Bed', 'Available', 'Wi-Fi, AC, TV, Balcony, Jacuzzi, Mini Bar', 'https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80', 'Penthouse-level executive retreat with butler service.'),
('302', 'Presidential Suite', 12000.00, 12000.00, 12000.00, 1.85, 6, 'Floor 3', '2 King Beds', 'Occupied', 'Wi-Fi, AC, TV, Balcony, Jacuzzi, Mini Bar, Ocean View', 'https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80', 'Top-floor presidential suite with private terrace.'),
('303', 'Executive Suite', 7200.00, 7200.00, 7200.00, 1.65, 4, 'Floor 3', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Jacuzzi', 'https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80', 'Executive suite with private hot tub.'),
('304', 'Suite', 5500.00, 5500.00, 5500.00, 1.50, 4, 'Floor 3', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Balcony', 'https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=800&q=80', 'Third-floor suite with expansive sun terrace.'),
('305', 'Executive Suite', 7800.00, 7800.00, 7800.00, 1.70, 4, 'Floor 3', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Balcony, Lounge', 'https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80', 'Executive corner suite with luxury living room.'),
('306', 'Deluxe', 3800.00, 3800.00, 3800.00, 1.35, 2, 'Floor 3', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Mini Bar', 'https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=800&q=80', 'Top-floor king deluxe with panoramic view.'),
('307', 'Suite', 5600.00, 5600.00, 5600.00, 1.45, 3, 'Floor 3', 'Queen Bed', 'Occupied', 'Wi-Fi, AC, TV', 'https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80', 'Quiet third-floor sanctuary suite.'),
('308', 'Executive Suite', 7400.00, 7400.00, 7400.00, 1.55, 4, 'Floor 3', 'King Bed', 'Available', 'Wi-Fi, AC, TV, Balcony', 'https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80', 'Executive suite prepped and ready for check-in.'),
('309', 'Presidential Suite', 12500.00, 12500.00, 12500.00, 1.90, 6, 'Floor 3', '2 King Beds', 'Occupied', 'Wi-Fi, AC, TV, Jacuzzi, Ocean View', 'https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80', 'Grand presidential suite with ocean vistas.'),
('310', 'Executive Suite', 8000.00, 8000.00, 8000.00, 1.75, 4, 'Floor 3', 'King Bed', 'Occupied', 'Wi-Fi, AC, TV, Jacuzzi, Balcony', 'https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=800&q=80', 'Sky-high executive suite with VIP terrace.');

-- Initial Bookings
INSERT IGNORE INTO bookings (booking_code, guest_name, guest_email, room_number, preferred_room_type, check_in, check_out, total_amount, status, created_at) VALUES
('SG-1089', 'Priya Patel', 'priya.p@corp.in', '102', 'Deluxe', CURDATE(), DATE_ADD(CURDATE(), INTERVAL 3 DAY), 9000.00, 'Checked-In', NOW()),
('SG-1088', 'Anand Kulkarni', 'anand.k@tech.com', '201', 'Deluxe', CURDATE(), DATE_ADD(CURDATE(), INTERVAL 2 DAY), 7000.00, 'Confirmed', NOW()),
('SG-1087', 'Rohit Mehta', 'rohit.m@global.com', '301', 'Executive Suite', CURDATE(), DATE_ADD(CURDATE(), INTERVAL 2 DAY), 15000.00, 'Checked-In', NOW()),
('SG-1085', 'David Jenkins', 'djenkins@uktrade.org', '203', 'Suite', CURDATE(), DATE_ADD(CURDATE(), INTERVAL 5 DAY), 27500.00, 'Confirmed', NOW()),
('SG-1084', 'Aarav Singhania', 'aarav.s@innovate.in', '105', 'Standard', CURDATE(), DATE_ADD(CURDATE(), INTERVAL 1 DAY), 2000.00, 'Confirmed', NOW()),
('SG-1086', 'Sneha Verma', 'sneha.v@design.co', '101', 'Standard', DATE_SUB(CURDATE(), INTERVAL 2 DAY), CURDATE(), 4000.00, 'Checked-Out', DATE_SUB(NOW(), INTERVAL 2 DAY)),
('SG-1083', 'Vikram Malhotra', 'vikram.m@finance.org', '205', 'Deluxe', DATE_SUB(CURDATE(), INTERVAL 3 DAY), CURDATE(), 10200.00, 'Checked-Out', DATE_SUB(NOW(), INTERVAL 3 DAY)),
('SG-1082', 'Meera Nair', 'meera.nair@media.in', '304', 'Suite', DATE_SUB(CURDATE(), INTERVAL 4 DAY), CURDATE(), 22000.00, 'Checked-Out', DATE_SUB(NOW(), INTERVAL 4 DAY)),
('SG-1081', 'Kavita Chawla', 'kavita.c@horizon.org', '107', 'Deluxe', DATE_ADD(CURDATE(), INTERVAL 1 DAY), DATE_ADD(CURDATE(), INTERVAL 4 DAY), 9000.00, 'Reserved', NOW()),
('SG-1080', 'Rajesh Gupta', 'rajesh.g@enterprises.in', '210', 'Deluxe', DATE_ADD(CURDATE(), INTERVAL 2 DAY), DATE_ADD(CURDATE(), INTERVAL 5 DAY), 10500.00, 'Reserved', NOW());

-- Initial Payments
INSERT IGNORE INTO payments (booking_id, amount, payment_method, payment_status, payment_date) VALUES
(1, 9000.00, 'Credit Card', 'Completed', CURDATE()),
(2, 7000.00, 'UPI', 'Completed', CURDATE()),
(3, 15000.00, 'Corporate Card', 'Completed', CURDATE()),
(4, 27500.00, 'Net Banking', 'Completed', CURDATE()),
(5, 2000.00, 'Cash', 'Completed', CURDATE()),
(6, 4000.00, 'Credit Card', 'Completed', DATE_SUB(CURDATE(), INTERVAL 2 DAY)),
(7, 10200.00, 'Debit Card', 'Completed', DATE_SUB(CURDATE(), INTERVAL 3 DAY)),
(8, 22000.00, 'Credit Card', 'Completed', DATE_SUB(CURDATE(), INTERVAL 4 DAY));

-- Initial Admin User
INSERT IGNORE INTO users (name, email, password_hash, role) VALUES
('Alexander Wright', 'admin@staygenius.com', 'Admin@123', 'General Manager & ERP Admin');

-- -----------------------------------------------------------------------------
-- 6. AI CHATBOT FAQ KNOWLEDGE BASE & LOGS TABLES
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS faq_knowledge_base (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category VARCHAR(50) NOT NULL,
    keywords TEXT NOT NULL,
    question VARCHAR(255) NOT NULL,
    answer TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_faq_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS chatbot_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(64) NULL,
    user_query TEXT NOT NULL,
    bot_reply TEXT NOT NULL,
    matched_category VARCHAR(50) DEFAULT 'General',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_chatbot_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 7. SMART HOUSEKEEPING TASKS TABLE
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS housekeeping_tasks (
    task_id INT AUTO_INCREMENT PRIMARY KEY,
    room_id INT NOT NULL,
    assigned_staff VARCHAR(100) NOT NULL,
    priority ENUM('Low', 'Medium', 'High', 'Urgent') NOT NULL DEFAULT 'Medium',
    status ENUM('Pending', 'In Progress', 'Cleaned & Prepped') NOT NULL DEFAULT 'Pending',
    notes TEXT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_hk_room (room_id),
    INDEX idx_hk_status (status),
    CONSTRAINT fk_hk_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -----------------------------------------------------------------------------
-- 8. DIGITAL ROOM KEYS & SMART DOOR UNLOCK TABLES
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS digital_room_keys (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guest_id INT NULL,
    booking_id INT NOT NULL,
    room_id INT NOT NULL,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    raw_key_preview VARCHAR(20) NULL,
    activation_time DATETIME NOT NULL,
    expiry_time DATETIME NOT NULL,
    status ENUM('active', 'revoked', 'expired') NOT NULL DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_key_token (token_hash),
    INDEX idx_key_booking (booking_id),
    INDEX idx_key_status (status),
    CONSTRAINT fk_key_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
    CONSTRAINT fk_key_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS door_access_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guest_id INT NULL,
    booking_id INT NULL,
    room_id INT NOT NULL,
    access_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    access_status ENUM('Granted', 'Denied') NOT NULL,
    door_status ENUM('Unlocked', 'Locked') NOT NULL,
    access_method VARCHAR(60) NOT NULL DEFAULT 'Mobile Dashboard',
    failure_reason VARCHAR(255) NULL,
    INDEX idx_door_log_room (room_id),
    INDEX idx_door_log_time (access_time),
    CONSTRAINT fk_door_log_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS room_door_status (
    id INT AUTO_INCREMENT PRIMARY KEY,
    room_id INT NOT NULL UNIQUE,
    door_status ENUM('LOCKED', 'UNLOCKED') NOT NULL DEFAULT 'LOCKED',
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    auto_lock_at DATETIME NULL,
    INDEX idx_room_door (room_id),
    CONSTRAINT fk_door_status_room FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;



