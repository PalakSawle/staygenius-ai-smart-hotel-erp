"""
====================================================================
STAYGENIUS AI: SMART HOTEL ERP & DYNAMIC PRICING SYSTEM (MASTER FILE)
====================================================================
Author: Palak Sawle
Project: StayGenius AI (Phase 1 & Phase 2 Integrated)
Technologies: Python, Flask, MySQL, Pandas, Scikit-Learn
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
import pandas as pd
from sklearn.linear_model import LinearRegression
import numpy as np

app = Flask(__name__)
app.secret_key = 'staygenius_master_secret_key'

# ====================================================================
# 1. DATABASE CONFIGURATION & CONNECTION UTILITY
# ====================================================================
db_config = {
    'host': 'localhost',
    'user': 'root',         # Apne MySQL username se replace karein
    'password': '',         # Apna MySQL password yahan daalein
    'database': 'staygenius_db'
}

def get_db_connection():
    try:
        conn = mysql.connector.connect(**db_config)
        return conn
    except mysql.connector.Error as err:
        print(f"Database Connection Error: {err}")
        return None

# ====================================================================
# 2. SQL SETUP SCRIPT (Run this once in MySQL Workbench / phpMyAdmin)
# ====================================================================
"""
CREATE DATABASE IF NOT EXISTS staygenius_db;
USE staygenius_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'admin',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS rooms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    room_number VARCHAR(20) NOT NULL UNIQUE,
    room_type VARCHAR(50) NOT NULL,
    base_price DECIMAL(10,2) NOT NULL,
    current_price DECIMAL(10,2) NOT NULL, -- Phase 2: Dynamic Price
    status VARCHAR(30) DEFAULT 'Available',
    demand_score FLOAT DEFAULT 1.0,        -- Phase 2: AI Demand Factor
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    guest_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    room_id INT,
    check_in DATE NOT NULL,
    check_out DATE NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    booking_status VARCHAR(30) DEFAULT 'Confirmed',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE SET NULL
);

INSERT INTO users (username, password, role) 
VALUES ('admin', 'admin123', 'admin')
ON DUPLICATE KEY UPDATE username=username;

INSERT INTO rooms (room_number, room_type, base_price, current_price, status, demand_score) VALUES 
('101', 'Deluxe', 3500.00, 3500.00, 'Available', 1.0),
('102', 'Standard', 2000.00, 2000.00, 'Available', 1.0),
('201', 'Suite', 7500.00, 7500.00, 'Available', 1.2),
('202', 'Deluxe', 3500.00, 3850.00, 'Occupied', 1.1)
ON DUPLICATE KEY UPDATE room_number=room_number;
"""

# ====================================================================
# 3. PHASE 2: AI DYNAMIC PRICING ENGINE LOGIC
# ====================================================================
def calculate_dynamic_prices():
    """
    AI/ML logic to predict and update room prices based on occupancy 
    and demand scores using a lightweight Scikit-Learn regression approach.
    """
    conn = get_db_connection()
    if not conn:
        return
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, base_price, demand_score FROM rooms")
    rooms = cursor.fetchall()
    
    # Mock training dataset for demand vs price surge factor mapping
    # Features: [demand_score, occupancy_factor] -> Price Multiplier
    X_train = np.array([[1.0, 0.2], [1.2, 0.5], [1.5, 0.8], [2.0, 0.95]])
    y_train = np.array([1.0, 1.15, 1.35, 1.60]) # Multiplier rates
    
    model = LinearRegression()
    model.fit(X_train, y_train)
    
    for room in rooms:
        r_id = room['id']
        base = float(room['base_price'])
        d_score = float(room['demand_score'])
        
        # Predict multiplier using AI model (simulating 50% current occupancy baseline)
        predicted_multiplier = model.predict([[d_score, 0.5]])[0]
        new_price = round(base * max(1.0, predicted_multiplier), 2)
        
        # Update live price in database
        up_cursor = conn.cursor()
        up_cursor.execute("UPDATE rooms SET current_price = %s WHERE id = %s", (new_price, r_id))
        conn.commit()
        up_cursor.close()
        
    cursor.close()
    conn.close()

# ====================================================================
# 4. FLASK WEB ROUTES (Phase 1 & Phase 2 Endpoints)
# ====================================================================

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (username, password))
            user = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if user:
                session['user'] = user['username']
                flash('Login Successful!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid Username or Password', 'danger')
        else:
            flash('Database disconnected! Please check your MySQL service.', 'danger')
            
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
        
    # Run Dynamic Pricing update calculation on dashboard load
    calculate_dynamic_prices()
    
    conn = get_db_connection()
    total_rooms, total_bookings, active_guests = 0, 0, 0
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) as count FROM rooms")
        total_rooms = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM bookings")
        total_bookings = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM rooms WHERE status='Occupied'")
        active_guests = cursor.fetchone()['count']
        
        cursor.close()
        conn.close()
        
    return render_template('dashboard.html', total_rooms=total_rooms, total_bookings=total_bookings, active_guests=active_guests)

@app.route('/rooms')
def rooms():
    # Ensure prices are dynamically optimized before listing
    calculate_dynamic_prices()
    
    conn = get_db_connection()
    room_list = []
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM rooms")
        room_list = cursor.fetchall()
        cursor.close()
        conn.close()
        
    return render_template('rooms.html', rooms=room_list)

@app.route('/dynamic-pricing')
def dynamic_pricing_view():
    """Phase 2 Dedicated Analytics & Pricing Endpoint"""
    if 'user' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    room_pricing_data = []
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT room_number, room_type, base_price, current_price, demand_score, status FROM rooms")
        room_pricing_data = cursor.fetchall()
        cursor.close()
        conn.close()
        
    return render_template('dynamic_pricing.html', pricing_data=room_pricing_data)

if __name__ == '__main__':
    print("Starting StayGenius AI Server with MySQL & Dynamic Pricing Integration...")
    app.run(debug=True, port=5000)
