# WTSDCL Bluetooth Accelerometer Project

This project connects an Arduino Nano ESP32 to a WTSDCL Bluetooth accelerometer/gyroscope sensor via BLE and provides real-time angle plotting capabilities.

## Hardware Setup
- **Arduino**: Arduino Nano ESP32 (ABX00083) with ESP32-S3, USB-C, Wi-Fi, Bluetooth, HID Support
- **Sensor**: WTSDCL (WT901SDCL-BT50) Bluetooth accelerometer/gyroscope
- **Connection**: BLE (Bluetooth Low Energy)
- **COM Port**: COM4 (115200 baud)

## Project Structure
```
wt901_bluetooth_project/
├── platformio.ini              # PlatformIO configuration for Arduino Nano ESP32
├── src/main.cpp                # Arduino code for BLE connection and data parsing
├── real_time_plotter.py        # Original Python plotter (has Unicode issues on Windows)
├── simple_plotter.py           # Simplified Python plotter
├── interactive_plotter.py      # Full-featured plotter with controls (RECOMMENDED)
├── test_imports.py             # Test script for Python dependencies
├── test_com4.py               # COM port testing script
└── install_requirements.bat   # Installs required Python packages
```

## Key Features
- **Auto-zeroing on startup**: Sets initial position as 0° reference for all axes
- **Real-time BLE data collection**: Connects to WTSDCL sensor automatically
- **Absolute angle plotting**: Shows orientation relative to startup position (not movement)
- **Interactive controls**: Calibrate, zero, pause/resume via keyboard or GUI buttons
- **Data logging**: Stores last 500 data points for analysis

## Arduino Code Details
- **BLE Service UUID**: `0000ffe5-0000-1000-8000-00805f9a34fb` (WTSDCL specific)
- **Data Format**: 28-byte packets starting with `0x55 0x61`
- **Angle Parsing**: Extracts absolute orientation angles from specific byte positions
- **Auto-calibration**: Takes 10 samples on startup and sets as zero reference

## Serial Commands (via PlatformIO Serial Monitor)
- `cal` or `calibrate` - Start manual calibration (re-zero current position)
- `zero` - Clear all calibration offsets
- `help` - Show all available commands

## Python Plotting Scripts

### Interactive Plotter (RECOMMENDED)
```bash
python interactive_plotter.py
```
**Features:**
- Real-time plotting with keyboard controls
- Control window with buttons
- Built-in calibration commands
- Pause/resume/clear data functions

**Keyboard Controls (in plot window):**
- `c` - Calibrate sensor
- `z` - Zero offsets
- `p` - Pause/resume plot
- `r` - Reset/clear all data
- `h` - Show Arduino help
- `q` - Quit

### Required Python Packages
```bash
pip install matplotlib pyserial numpy
```
Or run: `install_requirements.bat`

## Common Workflow Issues & Solutions

### COM Port Access
**Problem**: "Could not open COM4: Permission denied"
**Solution**: Close PlatformIO Serial Monitor before running Python scripts

### Switching Between Monitor and Plotter
1. **Stop PlatformIO Serial Monitor**: Click red "Stop" button in bottom panel
2. **Run Python plotter**: `python interactive_plotter.py`
3. **Use plotter controls**: No need to switch back to PlatformIO monitor

### Data Type Explanation
- **Raw sensor data**: Accelerometer/gyroscope readings (not used directly)
- **Absolute angles**: Processed orientation angles relative to startup position
- **Relative angles**: Current angle minus startup reference angle (what we plot)

## Sensor Data Protocol
- **WTSDCL MAC**: `f1:83:64:71:33:8b`
- **Packet format**: 28 bytes starting with `0x55 0x61`
- **Angle extraction**: Multiple byte positions tested to find actual orientation data
- **Scaling**: Various scaling factors tried (divide by 100, or standard WT901 scaling)

## Build and Upload Commands
```bash
# Clean and build
pio run --target clean
pio run

# Upload to Arduino
pio run --target upload

# Monitor serial output  
pio device monitor --baud 115200
```

## Troubleshooting
1. **No data in plotter**: Ensure WTSDCL sensor is powered and paired
2. **Unicode errors**: Use `simple_plotter.py` or `interactive_plotter.py` (emojis removed)
3. **Port busy**: Close all serial monitors before running Python scripts
4. **Wrong angles**: Check debug output to verify correct byte interpretation

## Debug Features
- Debug output every 100 samples shows different byte interpretations
- Auto-zero complete message shows initial reference angles
- Data point counters confirm data flow

This project provides a complete solution for real-time IMU data visualization with automatic calibration and interactive controls.