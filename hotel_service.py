"""
StayGenius AI - Hotel ERP Service Layer & Data Calculations
Phase 1: Architecture for Future MySQL Database Integration

Author: Senior Full-Stack Developer & Software Architect
Description:
    This module acts as the Data Access / Service Layer for hotel statistics,
    rooms, and bookings.

    Current State (Phase 1):
    - Uses structured in-memory datasets representing the hotel's tables.
    - All dashboard statistics are DYNAMICALLY CALCULATED from actual room
      and booking records using query-like calculations (counts, filters, sums).
    - Zero fake database connections or mocked database drivers.

    Future State (Phase 2):
    - The functions in this class will directly translate to SQLAlchemy ORM queries:
      e.g. db.session.query(Room).filter_by(status='Available').count()
      e.g. db.session.query(func.sum(Booking.amount)).filter(Booking.check_in == today).scalar()
"""

from datetime import datetime, date

class HotelDataService:
    """
    Service layer providing CRUD operations and statistical aggregations
    ready to be backed by MySQL in Phase 2.
    """

    def __init__(self):
        self._rooms = []
        self._bookings = []
        self.reset_to_default_data()

    def reset_to_default_data(self):
        """Initializes 30 structured room records and realistic booking records."""
        # 30 Sample Rooms: 22 Occupied, 8 Available, 0 Maintenance (Default ERP state)
        self._rooms = [
            # Floor 1 (Rooms 101 - 110)
            {"id": "room-101", "number": "101", "type": "Standard", "price": 2000, "capacity": 2, "bed_type": "Double Bed", "status": "Available", "floor": 1},
            {"id": "room-102", "number": "102", "type": "Deluxe", "price": 3000, "capacity": 2, "bed_type": "King Bed", "status": "Occupied", "floor": 1},
            {"id": "room-103", "number": "103", "type": "Suite", "price": 5000, "capacity": 4, "bed_type": "King Bed", "status": "Available", "floor": 1},
            {"id": "room-104", "number": "104", "type": "Standard", "price": 2200, "capacity": 2, "bed_type": "Twin Bed", "status": "Available", "floor": 1},
            {"id": "room-105", "number": "105", "type": "Standard", "price": 2000, "capacity": 2, "bed_type": "Double Bed", "status": "Occupied", "floor": 1},
            {"id": "room-106", "number": "106", "type": "Deluxe", "price": 3200, "capacity": 2, "bed_type": "King Bed", "status": "Occupied", "floor": 1},
            {"id": "room-107", "number": "107", "type": "Deluxe", "price": 3000, "capacity": 2, "bed_type": "Queen Bed", "status": "Occupied", "floor": 1},
            {"id": "room-108", "number": "108", "type": "Standard", "price": 2100, "capacity": 2, "bed_type": "Double Bed", "status": "Occupied", "floor": 1},
            {"id": "room-109", "number": "109", "type": "Suite", "price": 5200, "capacity": 4, "bed_type": "King Bed", "status": "Occupied", "floor": 1},
            {"id": "room-110", "number": "110", "type": "Standard", "price": 2000, "capacity": 2, "bed_type": "Twin Bed", "status": "Occupied", "floor": 1},

            # Floor 2 (Rooms 201 - 210)
            {"id": "room-201", "number": "201", "type": "Deluxe", "price": 3500, "capacity": 2, "bed_type": "King Bed", "status": "Available", "floor": 2},
            {"id": "room-202", "number": "202", "type": "Deluxe", "price": 3200, "capacity": 3, "bed_type": "Queen Bed", "status": "Occupied", "floor": 2},
            {"id": "room-203", "number": "203", "type": "Suite", "price": 5500, "capacity": 4, "bed_type": "King Bed", "status": "Available", "floor": 2},
            {"id": "room-204", "number": "204", "type": "Suite", "price": 4800, "capacity": 3, "bed_type": "King Bed", "status": "Occupied", "floor": 2},
            {"id": "room-205", "number": "205", "type": "Deluxe", "price": 3400, "capacity": 2, "bed_type": "King Bed", "status": "Occupied", "floor": 2},
            {"id": "room-206", "number": "206", "type": "Deluxe", "price": 3200, "capacity": 2, "bed_type": "Queen Bed", "status": "Occupied", "floor": 2},
            {"id": "room-207", "number": "207", "type": "Suite", "price": 5300, "capacity": 4, "bed_type": "King Bed", "status": "Occupied", "floor": 2},
            {"id": "room-208", "number": "208", "type": "Deluxe", "price": 3300, "capacity": 2, "bed_type": "Double Bed", "status": "Available", "floor": 2},
            {"id": "room-209", "number": "209", "type": "Executive Suite", "price": 6800, "capacity": 4, "bed_type": "King Bed", "status": "Occupied", "floor": 2},
            {"id": "room-210", "number": "210", "type": "Deluxe", "price": 3500, "capacity": 3, "bed_type": "King Bed", "status": "Occupied", "floor": 2},

            # Floor 3 (Rooms 301 - 310)
            {"id": "room-301", "number": "301", "type": "Executive Suite", "price": 7500, "capacity": 4, "bed_type": "King Bed", "status": "Available", "floor": 3},
            {"id": "room-302", "number": "302", "type": "Presidential Suite", "price": 12000, "capacity": 6, "bed_type": "2 King Beds", "status": "Occupied", "floor": 3},
            {"id": "room-303", "number": "303", "type": "Executive Suite", "price": 7200, "capacity": 4, "bed_type": "King Bed", "status": "Occupied", "floor": 3},
            {"id": "room-304", "number": "304", "type": "Suite", "price": 5500, "capacity": 4, "bed_type": "King Bed", "status": "Occupied", "floor": 3},
            {"id": "room-305", "number": "305", "type": "Executive Suite", "price": 7800, "capacity": 4, "bed_type": "King Bed", "status": "Occupied", "floor": 3},
            {"id": "room-306", "number": "306", "type": "Deluxe", "price": 3800, "capacity": 2, "bed_type": "King Bed", "status": "Occupied", "floor": 3},
            {"id": "room-307", "number": "307", "type": "Suite", "price": 5600, "capacity": 3, "bed_type": "Queen Bed", "status": "Occupied", "floor": 3},
            {"id": "room-308", "number": "308", "type": "Executive Suite", "price": 7400, "capacity": 4, "bed_type": "King Bed", "status": "Available", "floor": 3},
            {"id": "room-309", "number": "309", "type": "Presidential Suite", "price": 12500, "capacity": 6, "bed_type": "2 King Beds", "status": "Occupied", "floor": 3},
            {"id": "room-310", "number": "310", "type": "Executive Suite", "price": 8000, "capacity": 4, "bed_type": "King Bed", "status": "Occupied", "floor": 3},
        ]

        # Sample Bookings
        # Designed so today's check-ins = 5, today's check-outs = 3, today's booking revenue = ₹25,000
        self._bookings = [
            # Today's Check-ins (5 records)
            {
                "id": "BK-1089",
                "guest_name": "Priya Patel",
                "guest_email": "priya.p@corp.in",
                "room_number": "102",
                "check_in": "2026-11-02",
                "check_out": "2026-11-05",
                "amount": 9000,
                "status": "Checked-In",
                "is_today_checkin": True,
                "is_today_checkout": False,
                "created_today": True
            },
            {
                "id": "BK-1088",
                "guest_name": "Anand Kulkarni",
                "guest_email": "anand.k@tech.com",
                "room_number": "201",
                "check_in": "2026-11-02",
                "check_out": "2026-11-04",
                "amount": 7000,
                "status": "Confirmed",
                "is_today_checkin": True,
                "is_today_checkout": False,
                "created_today": True
            },
            {
                "id": "BK-1087",
                "guest_name": "Rohit Mehta",
                "guest_email": "rohit.m@global.com",
                "room_number": "301",
                "check_in": "2026-11-02",
                "check_out": "2026-11-04",
                "amount": 5000,
                "status": "Checked-In",
                "is_today_checkin": True,
                "is_today_checkout": False,
                "created_today": True
            },
            {
                "id": "BK-1085",
                "guest_name": "David Jenkins",
                "guest_email": "djenkins@uktrade.org",
                "room_number": "203",
                "check_in": "2026-11-02",
                "check_out": "2026-11-07",
                "amount": 2500,
                "status": "Confirmed",
                "is_today_checkin": True,
                "is_today_checkout": False,
                "created_today": True
            },
            {
                "id": "BK-1084",
                "guest_name": "Aarav Singhania",
                "guest_email": "aarav.s@innovate.in",
                "room_number": "105",
                "check_in": "2026-11-02",
                "check_out": "2026-11-03",
                "amount": 1500,
                "status": "Confirmed",
                "is_today_checkin": True,
                "is_today_checkout": False,
                "created_today": True
            },

            # Today's Check-outs (3 records)
            {
                "id": "BK-1086",
                "guest_name": "Sneha Verma",
                "guest_email": "sneha.v@design.co",
                "room_number": "101",
                "check_in": "2026-10-31",
                "check_out": "2026-11-02",
                "amount": 4000,
                "status": "Checked-Out",
                "is_today_checkin": False,
                "is_today_checkout": True,
                "created_today": False
            },
            {
                "id": "BK-1083",
                "guest_name": "Vikram Malhotra",
                "guest_email": "vikram.m@finance.org",
                "room_number": "205",
                "check_in": "2026-10-30",
                "check_out": "2026-11-02",
                "amount": 6800,
                "status": "Checked-Out",
                "is_today_checkin": False,
                "is_today_checkout": True,
                "created_today": False
            },
            {
                "id": "BK-1082",
                "guest_name": "Meera Nair",
                "guest_email": "meera.nair@media.in",
                "room_number": "304",
                "check_in": "2026-10-29",
                "check_out": "2026-11-02",
                "amount": 11000,
                "status": "Checked-Out",
                "is_today_checkin": False,
                "is_today_checkout": True,
                "created_today": False
            }
        ]

        # Weekly Activity Dataset (Mon - Sun)
        self._weekly_booking_stats = [
            {"day": "Mon", "confirmed": 12, "checkins": 8},
            {"day": "Tue", "confirmed": 19, "checkins": 14},
            {"day": "Wed", "confirmed": 15, "checkins": 11},
            {"day": "Thu", "confirmed": 22, "checkins": 18},
            {"day": "Fri", "confirmed": 28, "checkins": 24},
            {"day": "Sat", "confirmed": 34, "checkins": 29},
            {"day": "Sun", "confirmed": 31, "checkins": 26}
        ]

    # -------------------------------------------------------------------------
    # DYNAMIC CALCULATIONS (SIMULATING SQL QUERIES)
    # -------------------------------------------------------------------------

    def calculate_total_rooms(self):
        """Equivalent to: SELECT COUNT(*) AS total FROM rooms;"""
        return len(self._rooms)

    def calculate_available_rooms(self):
        """Equivalent to: SELECT COUNT(*) AS available FROM rooms WHERE status = 'Available';"""
        return sum(1 for room in self._rooms if room.get("status") == "Available")

    def calculate_occupied_rooms(self):
        """Equivalent to: SELECT COUNT(*) AS occupied FROM rooms WHERE status = 'Occupied';"""
        return sum(1 for room in self._rooms if room.get("status") == "Occupied")

    def calculate_maintenance_rooms(self):
        """Equivalent to: SELECT COUNT(*) AS maintenance FROM rooms WHERE status = 'Maintenance';"""
        return sum(1 for room in self._rooms if room.get("status") == "Maintenance")

    def calculate_today_checkins(self):
        """Equivalent to: SELECT COUNT(*) AS checkins FROM bookings WHERE is_today_checkin = 1;"""
        return sum(1 for b in self._bookings if b.get("is_today_checkin"))

    def calculate_today_checkouts(self):
        """Equivalent to: SELECT COUNT(*) AS checkouts FROM bookings WHERE is_today_checkout = 1;"""
        return sum(1 for b in self._bookings if b.get("is_today_checkout"))

    def calculate_booking_revenue(self):
        """Equivalent to: SELECT SUM(amount) AS revenue FROM bookings WHERE created_today = 1;"""
        # Sums the amount of all bookings processed for today: ₹9,000 + ₹7,000 + ₹5,000 + ₹2,500 + ₹1,500 = ₹25,000
        return sum(b.get("amount", 0) for b in self._bookings if b.get("created_today"))

    def calculate_room_occupancy_breakdown(self):
        """Calculates percentages and counts from room records."""
        total = self.calculate_total_rooms()
        occupied = self.calculate_occupied_rooms()
        available = self.calculate_available_rooms()
        maintenance = self.calculate_maintenance_rooms()

        safe_total = total if total > 0 else 1
        occupied_pct = round((occupied / safe_total) * 100, 1)
        available_pct = round((available / safe_total) * 100, 1)
        maintenance_pct = round((maintenance / safe_total) * 100, 1)

        return {
            "total_rooms": total,
            "occupied_rooms": occupied,
            "available_rooms": available,
            "maintenance_rooms": maintenance,
            "occupied_percentage": occupied_pct,
            "available_percentage": available_pct,
            "maintenance_percentage": maintenance_pct,
            "data_source": "DEMO DATA (Prepared for MySQL)"
        }

    def get_weekly_booking_overview(self):
        """Returns weekly confirmed vs checked-in counts."""
        labels = [item["day"] for item in self._weekly_booking_stats]
        confirmed = [item["confirmed"] for item in self._weekly_booking_stats]
        checkins = [item["checkins"] for item in self._weekly_booking_stats]

        return {
            "labels": labels,
            "confirmed_bookings": confirmed,
            "checkins_completed": checkins,
            "total_confirmed_week": sum(confirmed),
            "total_checkins_week": sum(checkins),
            "data_source": "DEMO DATA (Prepared for MySQL)"
        }

    def get_recent_bookings(self, limit=10):
        """Equivalent to: SELECT * FROM bookings ORDER BY check_in DESC LIMIT 10;"""
        return self._bookings[:limit]

    # -------------------------------------------------------------------------
    # ROOM RECORD MUTATIONS (REFLECTS DYNAMICALLY IN STATS)
    # -------------------------------------------------------------------------

    def get_all_rooms(self):
        """Equivalent to: SELECT * FROM rooms ORDER BY number ASC;"""
        return self._rooms

    def update_room_status(self, room_id_or_number, new_status):
        """
        Equivalent to:
        UPDATE rooms SET status = %s WHERE id = %s OR number = %s;
        """
        for room in self._rooms:
            if room.get("id") == str(room_id_or_number) or room.get("number") == str(room_id_or_number):
                room["status"] = new_status
                return True, room
        return False, None

    def add_room(self, room_dict):
        """
        Equivalent to:
        INSERT INTO rooms (id, number, type, price, capacity, bed_type, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s);
        """
        # Ensure unique room number
        room_num = str(room_dict.get("number", "")).strip()
        for r in self._rooms:
            if str(r.get("number")) == room_num:
                return False, f"Room {room_num} already exists in inventory."

        new_room = {
            "id": room_dict.get("id", f"room-{room_num}"),
            "number": room_num,
            "type": room_dict.get("type", "Standard"),
            "price": float(room_dict.get("price", 2000)),
            "capacity": int(room_dict.get("capacity", 2)),
            "bed_type": room_dict.get("bed_type", "Double Bed"),
            "status": room_dict.get("status", "Available"),
            "amenities": room_dict.get("amenities", []),
            "image": room_dict.get("image", ""),
            "description": room_dict.get("description", "")
        }
        self._rooms.insert(0, new_room)
        return True, new_room

    def delete_room(self, room_id_or_number):
        """Equivalent to: DELETE FROM rooms WHERE id = %s OR number = %s;"""
        for i, room in enumerate(self._rooms):
            if room.get("id") == str(room_id_or_number) or room.get("number") == str(room_id_or_number):
                deleted = self._rooms.pop(i)
                return True, deleted
        return False, None

    def sync_rooms(self, client_rooms_list):
        """
        Synchronizes rooms list from client local persistence into backend memory.
        Ensures stats calculate accurately from whatever changes the user made.
        """
        if isinstance(client_rooms_list, list) and len(client_rooms_list) > 0:
            formatted = []
            for r in client_rooms_list:
                formatted.append({
                    "id": str(r.get("id", f"room-{r.get('number')}")),
                    "number": str(r.get("number")),
                    "type": r.get("type", "Standard"),
                    "price": float(r.get("price", 2000)),
                    "capacity": int(r.get("capacity", 2)),
                    "bed_type": r.get("bedType") or r.get("bed_type", "Double Bed"),
                    "status": r.get("status", "Available"),
                    "amenities": r.get("amenities", []),
                    "image": r.get("image", ""),
                    "description": r.get("description", "")
                })
            self._rooms = formatted
            return True
        return False

# Singleton instance of the data service
hotel_service = HotelDataService()
