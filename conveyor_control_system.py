"""
Conveyor Control System Simulation
Author: Sai Charan Pasupuleti
Project: Industrial Automation - PLC Logic Implementation

This program simulates a 3-zone conveyor system with PLC-style control logic,
demonstrating interlocks, permissives, sensor integration, and safety systems.
"""

import time
import random
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict
import csv
from datetime import datetime

class SensorState(Enum):
    """Enum for sensor states"""
    CLEAR = 0
    DETECTED = 1
    FAULT = 2

class ConveyorState(Enum):
    """Enum for conveyor operational states"""
    STOPPED = 0
    RUNNING = 1
    FAULT = 2
    ESTOP = 3

@dataclass
class SensorData:
    """Data structure for sensor readings"""
    timestamp: float
    sensor_id: str
    state: SensorState
    distance_mm: float = 0.0

@dataclass
class ConveyorZone:
    """Represents a conveyor zone with motor and sensors"""
    zone_id: int
    motor_speed: float = 0.0
    state: ConveyorState = ConveyorState.STOPPED
    entry_sensor: SensorState = SensorState.CLEAR
    exit_sensor: SensorState = SensorState.CLEAR
    accumulation_count: int = 0

class ConveyorControlSystem:
    """
    Simulates a 3-zone conveyor system with PLC-style logic
    Implements interlocks, permissives, and handshaking between zones
    """

    def __init__(self):
        self.zones = [ConveyorZone(zone_id=i) for i in range(1, 4)]
        self.emergency_stop = False
        self.system_enabled = False
        self.cycle_count = 0
        self.fault_log = []
        self.data_log = []

    def check_permissives(self, zone_index: int) -> bool:
        """
        Check if zone has permission to run (PLC interlock logic)
        Zone can only run if downstream zone is clear or running
        """
        if self.emergency_stop:
            return False

        if not self.system_enabled:
            return False

        # Last zone always has permissive if enabled
        if zone_index == len(self.zones) - 1:
            return True

        # Check downstream zone
        downstream_zone = self.zones[zone_index + 1]

        # Interlock: Don't run if downstream is faulted or stopped with accumulation
        if downstream_zone.state == ConveyorState.FAULT:
            return False

        if downstream_zone.accumulation_count >= 5:  # Max accumulation limit
            return False

        return True

    def update_sensors(self, zone: ConveyorZone):
        """Simulate sensor behavior based on probability"""
        if zone.state == ConveyorState.RUNNING:
            # Simulate package detection
            if random.random() < 0.15:  # 15% chance per cycle
                zone.entry_sensor = SensorState.DETECTED
                zone.accumulation_count += 1
            else:
                zone.entry_sensor = SensorState.CLEAR

            # Exit sensor detects with slight delay
            if zone.accumulation_count > 0 and random.random() < 0.12:
                zone.exit_sensor = SensorState.DETECTED
                zone.accumulation_count = max(0, zone.accumulation_count - 1)
            else:
                zone.exit_sensor = SensorState.CLEAR
        else:
            zone.entry_sensor = SensorState.CLEAR
            zone.exit_sensor = SensorState.CLEAR

    def control_logic(self):
        """
        Main PLC control logic - scans all zones and updates states
        Implements ladder logic style sequential control
        """
        for idx, zone in enumerate(self.zones):
            # Emergency stop has highest priority
            if self.emergency_stop:
                zone.state = ConveyorState.ESTOP
                zone.motor_speed = 0.0
                continue

            # Check permissives before allowing operation
            has_permissive = self.check_permissives(idx)

            if has_permissive and zone.state != ConveyorState.FAULT:
                zone.state = ConveyorState.RUNNING
                zone.motor_speed = 100.0  # Full speed
            elif not has_permissive and zone.state == ConveyorState.RUNNING:
                # Controlled stop when losing permissive
                zone.motor_speed = max(0, zone.motor_speed - 20)
                if zone.motor_speed == 0:
                    zone.state = ConveyorState.STOPPED

            # Simulate random fault (0.5% chance)
            if zone.state == ConveyorState.RUNNING and random.random() < 0.005:
                zone.state = ConveyorState.FAULT
                zone.motor_speed = 0.0
                self.log_fault(f"Zone {zone.zone_id} motor fault detected")

            # Update sensor states
            self.update_sensors(zone)

    def log_fault(self, message: str):
        """Log fault messages with timestamp"""
        fault_entry = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'message': message
        }
        self.fault_log.append(fault_entry)

    def log_data(self):
        """Log system data for each cycle"""
        log_entry = {
            'cycle': self.cycle_count,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'zone1_state': self.zones[0].state.name,
            'zone1_speed': self.zones[0].motor_speed,
            'zone1_accum': self.zones[0].accumulation_count,
            'zone2_state': self.zones[1].state.name,
            'zone2_speed': self.zones[1].motor_speed,
            'zone2_accum': self.zones[1].accumulation_count,
            'zone3_state': self.zones[2].state.name,
            'zone3_speed': self.zones[2].motor_speed,
            'zone3_accum': self.zones[2].accumulation_count,
            'e_stop': self.emergency_stop
        }
        self.data_log.append(log_entry)

    def reset_fault(self, zone_index: int):
        """Reset fault condition for a zone"""
        if 0 <= zone_index < len(self.zones):
            self.zones[zone_index].state = ConveyorState.STOPPED
            self.zones[zone_index].motor_speed = 0.0

    def print_status(self):
        """Print current system status to console"""
        print(f"\n{'='*70}")
        print(f"Cycle: {self.cycle_count} | System: {'ENABLED' if self.system_enabled else 'DISABLED'} | E-Stop: {self.emergency_stop}")
        print(f"{'='*70}")
        for zone in self.zones:
            print(f"Zone {zone.zone_id}: {zone.state.name:10s} | Speed: {zone.motor_speed:5.1f}% | "
                  f"Entry: {zone.entry_sensor.name:8s} | Exit: {zone.exit_sensor.name:8s} | "
                  f"Accum: {zone.accumulation_count}")
        print(f"{'='*70}")

    def run_simulation(self, cycles: int = 100):
        """Run the conveyor system simulation"""
        print("\n*** CONVEYOR CONTROL SYSTEM SIMULATION ***")
        print("Simulating PLC Logic with 3-Zone Material Handling System\n")

        # Enable system
        self.system_enabled = True

        for cycle in range(cycles):
            self.cycle_count = cycle

            # Execute control logic
            self.control_logic()

            # Log data
            self.log_data()

            # Print status every 20 cycles
            if cycle % 20 == 0:
                self.print_status()

            # Simulate emergency stop event
            if cycle == 50:
                print("\n[!] EMERGENCY STOP ACTIVATED")
                self.emergency_stop = True
                self.log_fault("Emergency stop button pressed")

            # Reset emergency stop
            if cycle == 60:
                print("\n[✓] Emergency stop reset - System resuming")
                self.emergency_stop = False

            # Simulate fault reset
            if cycle == 75:
                for idx, zone in enumerate(self.zones):
                    if zone.state == ConveyorState.FAULT:
                        self.reset_fault(idx)
                        print(f"[✓] Zone {zone.zone_id} fault cleared")

            time.sleep(0.05)  # Simulate PLC scan time

        # Final status
        self.print_status()

        # Export data
        self.export_logs()

    def export_logs(self):
        """Export system logs to CSV files"""
        # Export data log
        if self.data_log:
            with open('conveyor_system_data.csv', 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.data_log[0].keys())
                writer.writeheader()
                writer.writerows(self.data_log)
            print(f"\n[✓] Data log exported: conveyor_system_data.csv ({len(self.data_log)} records)")

        # Export fault log
        if self.fault_log:
            with open('conveyor_fault_log.csv', 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.fault_log[0].keys())
                writer.writeheader()
                writer.writerows(self.fault_log)
            print(f"[✓] Fault log exported: conveyor_fault_log.csv ({len(self.fault_log)} records)")


# Run the simulation
if __name__ == "__main__":
    system = ConveyorControlSystem()
    system.run_simulation(cycles=100)

    print("\n" + "="*70)
    print("SIMULATION COMPLETE")
    print("="*70)
