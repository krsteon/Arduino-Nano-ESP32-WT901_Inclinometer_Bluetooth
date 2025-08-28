import serial
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import numpy as np
import re
import threading
import time

class AnglePlotter:
    def __init__(self, port='COM4', baud_rate=115200):
        self.port = port
        self.baud_rate = baud_rate
        self.ser = None
        
        # Data storage for the last 500 points
        self.times = deque(maxlen=500)
        self.rolls = deque(maxlen=500)
        self.pitches = deque(maxlen=500)
        self.yaws = deque(maxlen=500)
        
        # Convert to seconds for better readability
        self.start_time = None
        
        # Setup plot
        self.fig, self.ax = plt.subplots(figsize=(12, 8))
        self.ax.set_title('WTSDCL Sensor - Real-time Angle Data (Last 500 seconds)')
        self.ax.set_xlabel('Time (seconds)')
        self.ax.set_ylabel('Angle (degrees)')
        self.ax.grid(True, alpha=0.3)
        self.ax.legend(['Roll', 'Pitch', 'Yaw'])
        
        # Initialize empty lines
        self.roll_line, = self.ax.plot([], [], 'r-', label='Roll', linewidth=2)
        self.pitch_line, = self.ax.plot([], [], 'g-', label='Pitch', linewidth=2)
        self.yaw_line, = self.ax.plot([], [], 'b-', label='Yaw', linewidth=2)
        self.ax.legend()
        
        # Status
        self.connected = False
        self.data_count = 0
        
    def connect_serial(self):
        """Connect to the Arduino via serial"""
        try:
            import serial.tools.list_ports  # Import at top to avoid naming conflicts
            self.ser = serial.Serial(self.port, self.baud_rate, timeout=1)
            print(f"[OK] Connected to {self.port} at {self.baud_rate} baud")
            self.connected = True
            time.sleep(2)  # Give Arduino time to reset
            return True
        except serial.SerialException as e:
            print(f"[ERROR] Failed to connect to {self.port}: {e}")
            print("Available ports:")
            for port in serial.tools.list_ports.comports():
                print(f"  - {port.device}: {port.description}")
            return False
    
    def parse_angle_data(self, line):
        """Parse angle data from Arduino output"""
        # Look for lines like: "Time: 12345ms | Roll: 1.23° | Pitch: -2.34° | Yaw: 45.67°"
        pattern = r'Time: (\d+)ms.*Roll: ([-\d.]+)°.*Pitch: ([-\d.]+)°.*Yaw: ([-\d.]+)°'
        match = re.search(pattern, line)
        
        if match:
            timestamp_ms = int(match.group(1))
            roll = float(match.group(2))
            pitch = float(match.group(3))
            yaw = float(match.group(4))
            
            # Convert to seconds from start
            if self.start_time is None:
                self.start_time = timestamp_ms
            
            time_seconds = (timestamp_ms - self.start_time) / 1000.0
            
            # Add to data storage
            self.times.append(time_seconds)
            self.rolls.append(roll)
            self.pitches.append(pitch)
            self.yaws.append(yaw)
            
            self.data_count += 1
            if self.data_count % 50 == 0:  # Print every 50 data points
                print(f"[DATA] Points: {self.data_count} | Latest: R:{roll:.1f}° P:{pitch:.1f}° Y:{yaw:.1f}°")
            
            return True
        return False
    
    def read_serial_data(self):
        """Background thread to continuously read serial data"""
        while self.connected and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        self.parse_angle_data(line)
            except serial.SerialException:
                print("Serial connection lost")
                self.connected = False
                break
            except Exception as e:
                print(f"Error reading serial data: {e}")
            
            time.sleep(0.01)  # Small delay to prevent CPU overload
    
    def update_plot(self, frame):
        """Update the plot with new data"""
        if len(self.times) > 0:
            # Update line data
            times_array = np.array(self.times)
            self.roll_line.set_data(times_array, np.array(self.rolls))
            self.pitch_line.set_data(times_array, np.array(self.pitches))
            self.yaw_line.set_data(times_array, np.array(self.yaws))
            
            # Adjust axis limits
            if len(times_array) > 1:
                self.ax.set_xlim(min(times_array), max(times_array))
                
                # Set Y limits with some padding
                all_angles = list(self.rolls) + list(self.pitches) + list(self.yaws)
                if all_angles:
                    y_min, y_max = min(all_angles), max(all_angles)
                    y_range = y_max - y_min
                    padding = max(5, y_range * 0.1)  # At least 5 degrees padding
                    self.ax.set_ylim(y_min - padding, y_max + padding)
        
        return [self.roll_line, self.pitch_line, self.yaw_line]
    
    def send_command(self, command):
        """Send command to Arduino"""
        if self.ser and self.ser.is_open:
            self.ser.write((command + '\n').encode())
            print(f"[CMD] Sent command: {command}")
        else:
            print("[ERROR] Not connected to Arduino")
    
    def start_plotting(self):
        """Start the real-time plotting"""
        if not self.connect_serial():
            return
        
        # Start background thread for reading serial data
        serial_thread = threading.Thread(target=self.read_serial_data, daemon=True)
        serial_thread.start()
        
        # Give some time for data to start flowing
        print("[INFO] Waiting for data...")
        time.sleep(3)
        
        # Start animation
        print("[INFO] Starting real-time plot...")
        print("\n" + "="*60)
        print("CONTROLS:")
        print("- Close the plot window to exit")
        print("- Use PlatformIO serial monitor for commands:")
        print("  * 'cal' or 'calibrate' - Start calibration")
        print("  * 'zero' - Clear offsets")
        print("  * 'help' - Show all commands")
        print("="*60 + "\n")
        
        # Create animation
        ani = animation.FuncAnimation(
            self.fig, 
            self.update_plot, 
            interval=50,  # Update every 50ms
            blit=True,
            cache_frame_data=False
        )
        
        # Show plot
        try:
            plt.show()
        except KeyboardInterrupt:
            print("\n[INFO] Interrupted by user")
        finally:
            self.connected = False
            if self.ser and self.ser.is_open:
                self.ser.close()
            print("[OK] Disconnected")

def main():
    print("WTSDCL Real-time Angle Plotter")
    print("==============================")
    
    # Try to auto-detect Arduino port
    import serial.tools.list_ports
    arduino_port = None
    
    for port in serial.tools.list_ports.comports():
        if 'arduino' in port.description.lower() or 'usb serial' in port.description.lower():
            arduino_port = port.device
            break
    
    if not arduino_port:
        arduino_port = 'COM4'  # Default fallback
        print(f"[WARN] Using default port: {arduino_port}")
    else:
        print(f"[INFO] Auto-detected Arduino on: {arduino_port}")
    
    # Create and start plotter
    plotter = AnglePlotter(port=arduino_port)
    plotter.start_plotting()

if __name__ == "__main__":
    main()