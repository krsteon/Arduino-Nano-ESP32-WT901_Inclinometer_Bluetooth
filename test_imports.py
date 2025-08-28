#!/usr/bin/env python3

print("Testing imports...")

try:
    import serial
    print("[OK] serial imported successfully")
    print(f"  Version: {serial.VERSION}")
except ImportError as e:
    print(f"[ERROR] Failed to import serial: {e}")

try:
    import matplotlib.pyplot as plt
    print("[OK] matplotlib imported successfully")
except ImportError as e:
    print(f"[ERROR] Failed to import matplotlib: {e}")

try:
    import numpy as np
    print("[OK] numpy imported successfully")
except ImportError as e:
    print(f"[ERROR] Failed to import numpy: {e}")

try:
    import serial.tools.list_ports
    ports = serial.tools.list_ports.comports()
    print("[OK] serial.tools.list_ports imported successfully")
    print("Available ports:")
    for port in ports:
        print(f"  - {port.device}: {port.description}")
except ImportError as e:
    print(f"[ERROR] Failed to import serial.tools.list_ports: {e}")

print("All imports tested!")