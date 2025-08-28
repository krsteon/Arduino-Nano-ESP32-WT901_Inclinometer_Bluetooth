import serial
import time

print("Testing COM4 access...")
print("Make sure PlatformIO Serial Monitor is CLOSED!")

try:
    print("Attempting to open COM4...")
    ser = serial.Serial('COM4', 115200, timeout=2)
    print("[SUCCESS] COM4 opened successfully!")
    
    print("Listening for 10 seconds...")
    start_time = time.time()
    line_count = 0
    
    while time.time() - start_time < 10:
        if ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if line:
                line_count += 1
                print(f"[{line_count}] {line}")
                if line_count >= 10:  # Show first 10 lines
                    break
    
    ser.close()
    print(f"\n[DONE] Received {line_count} lines")
    
    if line_count > 0:
        print("✓ Arduino is sending data!")
        print("✓ You can now run: python simple_plotter.py")
    else:
        print("! No data received. Check:")
        print("  - Is Arduino code uploaded?")
        print("  - Is WTSDCL sensor connected and paired?")
    
except serial.SerialException as e:
    print(f"[ERROR] Cannot access COM4: {e}")
    print("\nTroubleshooting:")
    print("1. Close ALL PlatformIO Serial Monitor windows")
    print("2. Close any other serial monitor software")
    print("3. Try unplugging and reconnecting the Arduino")
    print("4. Check Windows Device Manager for COM port issues")

except Exception as e:
    print(f"[ERROR] Unexpected error: {e}")