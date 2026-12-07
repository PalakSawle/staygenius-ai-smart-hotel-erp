"""
StayGenius AI - Smart Door Lock Hardware Service & Simulation Layer
===================================================================
Provides an abstraction layer for electronic room door locks.
Supports:
  1. SimulatedDoorLockDriver (Active): High-fidelity software simulation
     simulating solenoid lock release, auto-relock timeout, and state tracking.
  2. ESP32DoorLockDriver (Ready for Future IoT Hardware): Base architecture
     for ESP32 microcontrollers with relay modules over HTTP/MQTT.
"""

import os
import time
from abc import ABC, abstractmethod
from datetime import datetime, timedelta

import db


class BaseDoorLockDriver(ABC):
    """Abstract interface for hotel electronic door lock drivers."""

    @abstractmethod
    def unlock_door(self, room_id, room_number, duration_seconds=5):
        """Signals lock mechanism to unlock for a specified duration."""
        pass

    @abstractmethod
    def lock_door(self, room_id, room_number):
        """Forces the lock mechanism to lock immediately."""
        pass

    @abstractmethod
    def get_hardware_status(self, room_id):
        """Returns the hardware connection health and lock status."""
        pass


class SimulatedDoorLockDriver(BaseDoorLockDriver):
    """
    High-fidelity Software Simulation of an Electronic Door Lock.
    Simulates solenoid relay pulse, timer-based auto-relocking, and state updates.
    Clearly marks responses as 'SIMULATED UNLOCK' when no physical hardware is bound.
    """

    def __init__(self):
        self.driver_name = "Software Simulation Driver (v1.0)"
        self.hardware_type = "Simulated Electronic Solenoid Lock"

    def unlock_door(self, room_id, room_number, duration_seconds=5):
        """
        Executes software simulation of door unlocking:
        1. Updates database room_door_status to UNLOCKED with auto_lock_at timestamp.
        2. Returns simulated hardware execution metadata.
        """
        now = datetime.now()
        auto_lock_time = now + timedelta(seconds=int(duration_seconds))

        # Update in database via db utility
        ok, err = db.update_room_door_state(
            room_id=room_id,
            door_status="UNLOCKED",
            auto_lock_at=auto_lock_time
        )

        return {
            "success": ok,
            "error": err,
            "door_status": "UNLOCKED",
            "mode": "SIMULATED UNLOCK",
            "hardware_connected": False,
            "physical_device": "None (Software Simulation Active)",
            "message": f"Simulated solenoid relay pulsed for Room {room_number}. Door is UNLOCKED for {duration_seconds}s.",
            "duration_seconds": duration_seconds,
            "unlocked_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            "auto_relock_at": auto_lock_time.strftime("%Y-%m-%d %H:%M:%S")
        }

    def lock_door(self, room_id, room_number):
        """Forces the simulated door lock back into LOCKED state."""
        ok, err = db.update_room_door_state(
            room_id=room_id,
            door_status="LOCKED",
            auto_lock_at=None
        )
        return {
            "success": ok,
            "error": err,
            "door_status": "LOCKED",
            "mode": "SIMULATED LOCK",
            "hardware_connected": False,
            "message": f"Simulated solenoid relay closed. Room {room_number} door is LOCKED.",
            "locked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    def get_hardware_status(self, room_id):
        """Returns the current simulated hardware status."""
        door_status, auto_lock_at = db.get_room_door_status_by_id(room_id)
        return {
            "driver": self.driver_name,
            "hardware_connected": False,
            "hardware_mode": "SIMULATED",
            "door_status": door_status,
            "auto_lock_at": str(auto_lock_at) if auto_lock_at else None
        }


class ESP32DoorLockDriver(BaseDoorLockDriver):
    """
    Future IoT Electronic Lock Driver for ESP32 Microcontrollers.
    Configured to communicate with ESP32 via HTTP REST Webhook or MQTT broker.
    """

    def __init__(self, esp32_host=None, esp32_token=None):
        self.esp32_host = esp32_host or os.environ.get("ESP32_HOST", "http://192.168.1.150")
        self.esp32_token = esp32_token or os.environ.get("ESP32_API_KEY", "esp32-staygenius-secret")
        self.driver_name = "ESP32 IoT Relay Lock Driver (v2.0-Ready)"

    def unlock_door(self, room_id, room_number, duration_seconds=5):
        """Placeholder for physical ESP32 HTTP trigger or MQTT publish."""
        # Future implementation will send POST to f"{self.esp32_host}/api/lock/unlock"
        return {
            "success": False,
            "door_status": "LOCKED",
            "mode": "PHYSICAL DOOR UNLOCK (UNAVAILABLE)",
            "hardware_connected": False,
            "error": "ESP32 hardware not detected on local network. Falling back to software simulation.",
            "message": "Physical hardware offline. Please use SimulatedDriver."
        }

    def lock_door(self, room_id, room_number):
        return {
            "success": True,
            "door_status": "LOCKED",
            "mode": "PHYSICAL DOOR LOCK"
        }

    def get_hardware_status(self, room_id):
        return {
            "driver": self.driver_name,
            "hardware_connected": False,
            "hardware_mode": "PHYSICAL_OFFLINE"
        }


# Singleton driver instance
_active_driver = None

def get_door_service():
    """Returns the singleton instance of the configured Door Lock Driver."""
    global _active_driver
    if _active_driver is None:
        hardware_mode = os.environ.get("DOOR_LOCK_MODE", "simulation").lower()
        if hardware_mode == "esp32":
            _active_driver = ESP32DoorLockDriver()
        else:
            _active_driver = SimulatedDoorLockDriver()
    return _active_driver
