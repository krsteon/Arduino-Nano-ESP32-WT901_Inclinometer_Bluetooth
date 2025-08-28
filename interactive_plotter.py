import serial
import serial.tools.list_ports
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import re
import time
import threading
import tkinter as tk
from tkinter import ttk

print("WTSDCL Interactive Real-time Plotter")
print("====================================")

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
plot_paused = False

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

def send_command(command):
    """Send command to Arduino"""
    if ser and ser.is_open:
        ser.write((command + '\n').encode())
        print(f"[CMD] Sent: {command}")
    else:
        print("[ERROR] Not connected to Arduino")

def read_serial_data():
    """Read data from Arduino in background"""
    global start_time, data_count
    
    while connected and ser and ser.is_open:
        try:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                
                # Check for calibration messages
                if "CALIBRATION COMPLETE" in line:
                    print(f"[INFO] {line}")
                elif "Calibrating..." in line:
                    print(f"[CAL] {line}")
                
                # Parse angle data: "Time: 12345ms | Roll: 1.23° | Pitch: -2.34° | Yaw: 45.67°"
                pattern = r'Time: (\d+)ms.*Roll: ([-\d.]+)°.*Pitch: ([-\d.]+)°.*Yaw: ([-\d.]+)°'
                match = re.search(pattern, line)
                
                if match and not plot_paused:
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
                    if data_count % 100 == 0:
                        print(f"[DATA] Points: {data_count} | R:{roll:.1f}° P:{pitch:.1f}° Y:{yaw:.1f}°")
                        
        except Exception as e:
            print(f"[ERROR] Reading data: {e}")
            break
            
        time.sleep(0.01)

def update_plot(frame):
    """Update the plot"""
    if len(times) > 1 and not plot_paused:
        plt.cla()
        plt.plot(times, rolls, 'r-', label='Roll', linewidth=2)
        plt.plot(times, pitches, 'g-', label='Pitch', linewidth=2) 
        plt.plot(times, yaws, 'b-', label='Yaw', linewidth=2)
        plt.legend()
        plt.title('WTSDCL Sensor - Real-time Angles\n[c]alibrate [z]ero [p]ause [q]uit [h]elp')
        plt.xlabel('Time (seconds)')
        plt.ylabel('Angle (degrees)')
        plt.grid(True, alpha=0.3)

def on_key_press(event):
    """Handle keyboard input"""
    global plot_paused
    
    if event.key == 'c':
        print("\n[CMD] Starting calibration...")
        send_command('cal')
    elif event.key == 'z':
        print("\n[CMD] Clearing offsets...")
        send_command('zero')
    elif event.key == 'h':
        send_command('help')
    elif event.key == 'p':
        plot_paused = not plot_paused
        status = "PAUSED" if plot_paused else "RESUMED"
        print(f"\n[INFO] Plot {status}")
    elif event.key == 'q':
        print("\n[INFO] Quitting...")
        plt.close('all')
    elif event.key == 'r':
        # Reset/clear data
        times.clear()
        rolls.clear()
        pitches.clear()
        yaws.clear()
        global start_time, data_count
        start_time = None
        data_count = 0
        print("\n[INFO] Data cleared")

def create_control_window():
    """Create a control window with buttons"""
    root = tk.Tk()
    root.title("WTSDCL Controls")
    root.geometry("300x200")
    
    # Make window stay on top
    root.attributes('-topmost', True)
    
    # Control buttons
    ttk.Label(root, text="Arduino Commands:", font=('Arial', 12, 'bold')).pack(pady=5)
    
    button_frame = ttk.Frame(root)
    button_frame.pack(pady=10)
    
    ttk.Button(button_frame, text="Calibrate", command=lambda: send_command('cal')).pack(side='left', padx=5)
    ttk.Button(button_frame, text="Zero", command=lambda: send_command('zero')).pack(side='left', padx=5)
    ttk.Button(button_frame, text="Help", command=lambda: send_command('help')).pack(side='left', padx=5)
    
    # Plot controls
    ttk.Label(root, text="Plot Controls:", font=('Arial', 12, 'bold')).pack(pady=(10,5))
    
    plot_frame = ttk.Frame(root)
    plot_frame.pack(pady=5)
    
    def toggle_pause():
        global plot_paused
        plot_paused = not plot_paused
        status = "Resume" if plot_paused else "Pause"
        pause_btn.config(text=status)
        print(f"[INFO] Plot {'PAUSED' if plot_paused else 'RESUMED'}")
    
    pause_btn = ttk.Button(plot_frame, text="Pause", command=toggle_pause)
    pause_btn.pack(side='left', padx=5)
    
    def clear_data():
        times.clear()
        rolls.clear()
        pitches.clear()
        yaws.clear()
        global start_time, data_count
        start_time = None
        data_count = 0
        print("[INFO] Data cleared")
    
    ttk.Button(plot_frame, text="Clear Data", command=clear_data).pack(side='left', padx=5)
    
    # Status
    status_label = ttk.Label(root, text="Close this window to exit", fg='gray')
    status_label.pack(pady=10)
    
    # Handle window close
    def on_closing():
        global connected
        connected = False
        if ser and ser.is_open:
            ser.close()
        plt.close('all')
        root.destroy()
        print("[OK] Exiting...")
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    return root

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
    
    print("\n" + "="*60)
    print("CONTROLS:")
    print("Keyboard (in plot window):")
    print("  [c] - Calibrate sensor")
    print("  [z] - Zero/clear offsets") 
    print("  [p] - Pause/resume plot")
    print("  [r] - Reset/clear all data")
    print("  [h] - Show Arduino help")
    print("  [q] - Quit")
    print("\nOr use the Control Window buttons")
    print("="*60 + "\n")
    
    # Create control window in separate thread
    def run_control_window():
        root = create_control_window()
        root.mainloop()
    
    control_thread = threading.Thread(target=run_control_window, daemon=True)
    control_thread.start()
    
    # Create plot with keyboard controls
    fig = plt.figure(figsize=(14, 8))
    fig.canvas.mpl_connect('key_press_event', on_key_press)
    
    ani = animation.FuncAnimation(fig, update_plot, interval=100, cache_frame_data=False)
    
    try:
        print("[INFO] Starting interactive plot...")
        print("(Click on plot window to activate keyboard controls)")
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