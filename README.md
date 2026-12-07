# StayGenius AI – Smart Hotel ERP Management System

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.0-000000?style=for-the-badge&logo=flask&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-ML_Pricing-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)
![Gunicorn](https://img.shields.io/badge/Gunicorn-WSGI_Ready-499848?style=for-the-badge&logo=gunicorn&logoColor=white)

> **B.Tech Final-Year Major Project (Session 2026–2027)**
> **Department of Information Technology**
> **Acropolis Institute of Technology and Research (AITR), Indore** | Affiliated to **RGPV, Bhopal**

---

## Project Team & Academic Mentorship

| Role | Name | Enrollment / Designation |
| :--- | :--- | :--- |
| **Team Member 1** | **Palak Sawle** | `0827CD231051` |
| **Team Member 2** | **Rashi Sharma** | `0827CD243D04` |
| **Team Member 3** | **Kashak Chouhan** | `0827CD243D01` |
| **Project Guide** | **Prof. Reshma Shivhare** | Faculty Guide, Department of IT |
| **Project Coordinator** | **Prof. Deepak Singh Chouhan** | Project Coordinator, Department of IT |

---

## System Overview

**StayGenius AI** is a full-stack monolithic **Smart Hotel ERP Management System** powered by **Python Flask**, **Jinja2**, **Bootstrap 5**, **Chart.js**, **Scikit-Learn**, and **MySQL (`staygenius_db`)**. It centralizes guest bookings, live room inventory, dynamic pricing optimization, smart housekeeping dispatch, digital room keys with simulated IoT door locks, and an AI concierge chatbot inside one cohesive web application.

*Note: All room charges, folios, and billing records are settled directly at the hotel front desk and recorded in MySQL (`payments` & `bookings` tables). No third-party online payment gateway is used.*

### Core Modules

1. **Public Luxury Portal & Live Booking Engine (`/`)**
   - Real-time property room counts (`Available`, `Occupied`, `Reserved`, `Maintenance`) synced directly from MySQL.
   - Date-range conflict checking (`GET /api/rooms/available`) preventing double bookings or selection of occupied/maintenance rooms.
   - Direct reservation submission (`POST /book`) updating `bookings`, `rooms`, `guests`, and AI pricing rates atomically.
2. **Admin Portal Authentication (`/login`)**
   - Luxury split-screen management login with password visibility toggle, remember-me support, and 1-click evaluation fill.
3. **Executive ERP Dashboard (`/dashboard`)**
   - Real-time MySQL health indicator (`GET /api/db/status`) and 8 live operational KPIs (`GET /api/stats/summary`).
   - Interactive Chart.js occupancy breakdown and 7-day booking trend analytics.
   - Searchable/filterable Front-Desk Bookings Log and direct room creation modal.
4. **Room Inventory Management (`/rooms`)**
   - Full CRUD operations (`GET`, `POST`, `PUT`, `DELETE /api/rooms`) with floor, category, occupancy, and pricing management.
5. **AI Dynamic Pricing Engine (`/dynamic-pricing`)**
   - Uses **Pandas** + **Scikit-Learn `LinearRegression`** (with NumPy OLS fallback) to compute demand multipliers from room demand scores, live hotel occupancy, room tier, and status pressure.
6. **Smart Housekeeping Operations (`/housekeeping`)**
   - Staff task assignment, priority tagging (`Low`, `Medium`, `High`, `Urgent`), and automatic room status synchronization (`Cleaned & Prepped` marks rooms `Available`).
7. **Guest Directory & Analytics (`/guests`, `/analytics`)**
   - Live guest profiles, VIP tier classification, stay histories, ADR/RevPAR KPIs, and CSV financial/booking exports.
8. **Digital Room Keys & Door Lock Simulation (`/guest/login`, `/guest/digital-room-key`, `/digital-room-keys`)**
   - Tokenized guest room key provisioning, simulated electronic solenoid door lock/unlock control (`door_lock_service.py`), QR room verification, and real-time admin door status matrix & audit logs.
9. **AI Concierge Chatbot (`/api/chatbot/ask`)**
   - TF-IDF cosine similarity + keyword-boosted FAQ matching backed by `faq_knowledge_base` and `chatbot_logs` tables.

---

## Technology Stack

- **Backend & WSGI:** Python 3.13, Flask 3.1.0, Werkzeug 3.1.3, Gunicorn
- **Database:** MySQL (`staygenius_db` via PyMySQL + Cryptography TLS support) with optional offline SQLite fallback
- **AI / Data Science:** Pandas, NumPy, Scikit-Learn (`LinearRegression`, `TfidfVectorizer`, `cosine_similarity`)
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, Jinja2 Templates, Vanilla ES6 JavaScript, Chart.js, Font Awesome 6.5

---

## Directory Structure

```text
StayGenius-AI/
├── app.py                   # Monolithic Flask controller, REST APIs, ML pricing & routing
├── db.py                    # MySQL/SQLite query engine, transactions & Phase 2 auto-migrations
├── db_config.py             # Environment-driven database configuration (DB_HOST, DB_USER, etc.)
├── door_lock_service.py     # Electronic door lock abstraction & software simulation driver
├── hotel_service.py         # Reference hotel data service layer
├── init_db.py               # Database schema & operational seed utility (MySQL & SQLite)
├── master_phase2.py         # Standalone Phase 2 ML pricing reference module
├── schema.sql               # Complete MySQL DDL schema and initial seed data
├── requirements.txt         # Production Python dependencies (Flask, PyMySQL, Gunicorn, ML libs)
├── Procfile                 # Production Gunicorn process definition for Render / Railway
├── .env.example             # Safe environment variable template
├── .gitignore               # Excludes __pycache__, .env, venv, logs, OS/IDE artifacts
├── README.md                # Project documentation & deployment guide
├── templates/               # Jinja2 HTML5 templates
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   ├── rooms.html
│   ├── dynamic_pricing.html
│   ├── guests.html
│   ├── housekeeping.html
│   ├── analytics.html
│   ├── guest_login.html
│   ├── digital_key.html
│   └── admin_digital_keys.html
└── static/                  # CSS, client-side JS controllers, and brand assets
    ├── css/
    ├── js/
    └── images/
```

---

## Local Setup & Running Instructions

### Prerequisites
- **Python 3.10+** (verified on Python 3.13)
- **MySQL Server 8.0+** running on `localhost:3306` (XAMPP, WAMP, or MySQL Community Server)

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/staygenius-ai-smart-hotel-erp.git
cd staygenius-ai-smart-hotel-erp
```

### 2. Create a Virtual Environment & Install Dependencies
```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and update your local MySQL credentials:
```bash
cp .env.example .env
```
```env
FLASK_ENV=development
SECRET_KEY=change-this-to-a-random-secret-key
PORT=5000

DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=staygenius_db
DB_SSL=false
USE_SQLITE_FALLBACK=false
```

### 4. Initialize Database Schema & Seed Data
Ensure your MySQL service is running, then execute:
```bash
python init_db.py
```
*(Or import `schema.sql` directly via MySQL Workbench / CLI: `mysql -u root -p < schema.sql`)*

For offline testing without a MySQL server:
```bash
python init_db.py --sqlite
# Set USE_SQLITE_FALLBACK=true in .env
```

### 5. Run the Application Locally
```bash
python app.py
```
Open your browser at:
- **Public Hotel Website & Booking:** `http://127.0.0.1:5000/`
- **Admin Portal Login:** `http://127.0.0.1:5000/login` (`admin@staygenius.com` / `Admin@123`)
- **Executive ERP Dashboard:** `http://127.0.0.1:5000/dashboard`

---

## Cloud Database & Production Deployment Guide

StayGenius AI is structured as a single full-stack Flask + Gunicorn service connected to a managed cloud MySQL database.

### Step A: Provision Free-Tier Cloud MySQL
Choose any managed MySQL provider:
- **Aiven for MySQL** (Free Tier MySQL 8) — requires `DB_SSL=true`
- **Railway MySQL** — provides `MYSQLHOST`, `MYSQLPORT`, `MYSQLUSER`, `MYSQLPASSWORD`, `MYSQLDATABASE`
- **Clever Cloud MySQL** (Free Dev Plan)

After provisioning the database:
1. Note the connection details (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`).
2. Import the schema and seed data using `init_db.py` (pointing `.env` or shell variables to the cloud DB) or via MySQL CLI/Workbench:
   ```bash
   python init_db.py
   ```
   *(The script automatically creates all 11 tables and seeds rooms, bookings, front-desk payment logs, guests, housekeeping tasks, FAQ knowledge base, and the admin account `admin@staygenius.com` / `Admin@123`.)*

### Step B: Deploy Flask + Gunicorn on Render (or Railway)
1. Push this repository to GitHub (`.env` is safely excluded via `.gitignore`).
2. On **Render.com**, click **New + -> Web Service** and connect your GitHub repository.
3. Configure service settings:
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120 app:app` *(also defined in `Procfile`)*
4. Add the following **Environment Variables** in the hosting dashboard:

| Key | Example Value |
| :--- | :--- |
| `FLASK_ENV` | `production` |
| `SECRET_KEY` | `<strong-64-char-random-string>` |
| `DB_HOST` | `<cloud-mysql-host>` |
| `DB_PORT` | `<cloud-mysql-port>` |
| `DB_USER` | `<cloud-mysql-user>` |
| `DB_PASSWORD` | `<cloud-mysql-password>` |
| `DB_NAME` | `<cloud-mysql-db-name>` |
| `DB_SSL` | `true` *(for Aiven; `false` if provider doesn't require TLS)* |

5. Deploy and verify `/api/health`, `/`, `/login`, `/dashboard`, `/rooms`, `/housekeeping`, and `/digital-room-keys`.

---

## Default Evaluation Credentials

| Portal | URL | Credentials |
| :--- | :--- | :--- |
| **Admin ERP** | `/login` | `admin@staygenius.com` / `Admin@123` |
| **Guest Digital Key** | `/guest/login` | Booking `SG-1089` / `priya.p@corp.in` (1-click chips available on login page) |

---

*Developed for Academic Evaluation — Department of Information Technology, Acropolis Institute of Technology and Research, Indore (RGPV Bhopal), Session 2026–2027.*
