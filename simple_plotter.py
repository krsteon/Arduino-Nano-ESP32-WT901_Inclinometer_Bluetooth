import serial
import serial.tools.list_ports
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import re
import time
import threading

print("WTSDCL Simple Real-time Plotter")
print("===============================")

# Configuration
PORT = 'COM4'
BAUD_RATE = 115200

# Data storage
times = deque(maxlen=500)
rolls = deque(maxlen=500)
pitches = deque(maxlen=500)
yaws = deque(maxlen=500)

# Global variables
ser = None
start_time = None
data_count = 0
connected = False

def connect_to_arduino():
    """Connect to Arduino"""
    global ser, connected
    try:
        ser = serial.Serial(PORT, BAUD_RATE, timeout=1)
        print(f"[OK] Connected to {PORT}")
        connected = True
        time.sleep(2)  # Let Arduino reset
        return True
    except Exception as e:
        print(f"[ERROR] Failed to connect: {e}")
        print("\nAvailable ports:")
        for port in serial.tools.list_ports.comports():
            print(f"  {port.device}: {port.description}")
        return False

def read_serial_data():
    """Read data from Arduino in background"""
    global start_time, data_count
    
    while connected and ser and ser.is_open:
        try:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                
                # Parse angle data: "Time: 12345ms | Roll: 1.23° | Pitch: -2.34° | Yaw: 45.67°"
                pattern = r'Time: (\d+)ms.*Roll: ([-\d.]+)°.*Pitch: ([-\d.]+)°.*Yaw: ([-\d.]+)°'
                match = re.search(pattern, line)
                
                if match:
                    timestamp = int(match.group(1))
                    roll = float(match.group(2))
                    pitch = float(match.group(3))
                    yaw = float(match.group(4))
                    
                    # Convert to seconds from start
                    if start_time is None:
                        start_time = timestamp
                    time_seconds = (timestamp - start_time) / 1000.0
                    
                    # Add to data
                    times.append(time_seconds)
                    rolls.append(roll)
                    pitches.append(pitch)
                    yaws.append(yaw)
                    
                    data_count += 1
                    if data_count % 50 == 0:
                        print(f"[DATA] Points: {data_count} | R:{roll:.1f}° P:{pitch:.1f}° Y:{yaw:.1f}°")
                        
        except Exception as e:
            print(f"[ERROR] Reading data: {e}")
            break
            
        time.sleep(0.01)

def update_plot(frame):
    """Update the plot"""
    if len(times) > 1:
        plt.cla()
        plt.plot(times, rolls, 'r-', label='Roll', linewidth=2)
        plt.plot(times, pitches, 'g-', label='Pitch', linewidth=2) 
        plt.plot(times, yaws, 'b-', label='Yaw', linewidth=2)
        plt.legend()
        plt.title('WTSDCL Sensor - Real-time Angles')
        plt.xlabel('Time (seconds)')
        plt.ylabel('Angle (degrees)')
        plt.grid(True, alpha=0.3)

def main():
    global connected
    
    # Connect to Arduino
    if not connect_to_arduino():
        input("Press Enter to exit...")
        return
    
    # Start reading data in background
    reader_thread = threading.Thread(target=read_serial_data, daemon=True)
    reader_thread.start()
    
    print("[INFO] Waiting for data...")
    time.sleep(3)
    
    print("[INFO] Starting plot... (Close window to exit)")
    print("\nFor commands, use PlatformIO Serial Monitor:")
    print("  - 'cal' to calibrate")
    print("  - 'zero' to clear offsets")
    print("  - 'help' for all commands\n")
    
    # Create plot
    fig = plt.figure(figsize=(12, 6))
    ani = animation.FuncAnimation(fig, update_plot, interval=100, cache_frame_data=False)
    
    try:
        plt.show()
    except KeyboardInterrupt:
        print("[INFO] Interrupted by user")
    finally:
        connected = False
        if ser and ser.is_open:
            ser.close()
        print("[OK] Disconnected")

if __name__ == "__main__":
    main()