#include <Arduino.h>
#include "BLEDevice.h"
#include "BLEServer.h"
#include "BLEUtils.h"
#include "BLE2902.h"
#include "BLEAdvertising.h"
#include "BLEClient.h"

// BLE Service and Characteristic UUIDs for WTSDCL
#define WTSDCL_SERVICE_UUID    "0000ffe5-0000-1000-8000-00805f9a34fb"
#define SERVICE_UUID           "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"  // Keep for server mode
#define CHARACTERISTIC_UUID_RX "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
#define CHARACTERISTIC_UUID_TX "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"

BLEServer* pServer = NULL;
BLECharacteristic* pTxCharacteristic;
BLEScan* pBLEScan;

struct AngleData {
  float roll;
  float pitch;
  float yaw;
  unsigned long timestamp;
};

AngleData angleData;
uint8_t buffer[11];
int bufferIndex = 0;
unsigned long lastDataTime = 0;
bool connected = false;
const unsigned long CONNECTION_TIMEOUT = 5000;

// Calibration variables
bool calibrationMode = false;
bool autoZeroOnStart = true;
int calibrationSamples = 0;
const int CALIBRATION_COUNT = 50;   // Take 50 samples for calibration
const int AUTO_ZERO_COUNT = 10;     // Take 10 samples for auto-zero on startup
float rollOffset = 0;
float pitchOffset = 0;
float yawOffset = 0;
float rollSum = 0;
float pitchSum = 0;
float yawSum = 0;

// Data logging for plotting
const int MAX_DATA_POINTS = 500;
float rollHistory[MAX_DATA_POINTS];
float pitchHistory[MAX_DATA_POINTS];
float yawHistory[MAX_DATA_POINTS];
unsigned long timeHistory[MAX_DATA_POINTS];
int dataIndex = 0;

// Forward declarations
void processIncomingData(uint8_t* data, int length);
void parseWTSDCLData(uint8_t* data);
void checkDataTimeout();
bool verifyChecksum(uint8_t* data);
void parseAngleData(uint8_t* data);
void printAngleData();
void startCalibration();
void addDataPoint();
void outputPlotData();
void checkSerialCommands();

class MyServerCallbacks: public BLEServerCallbacks {
    void onConnect(BLEServer* pServer) {
      Serial.println("BLE Client connected!");
      connected = true;
      lastDataTime = millis();
    };

    void onDisconnect(BLEServer* pServer) {
      Serial.println("BLE Client disconnected!");
      connected = false;
      bufferIndex = 0;
      BLEDevice::startAdvertising(); // restart advertising
    }
};

class MyCallbacks: public BLECharacteristicCallbacks {
    void onWrite(BLECharacteristic *pCharacteristic) {
      std::string rxValue = pCharacteristic->getValue();

      if (rxValue.length() > 0) {
        Serial.print("Received via BLE: ");
        Serial.print(rxValue.length());
        Serial.println(" bytes");
        
        processIncomingData((uint8_t*)rxValue.c_str(), rxValue.length());
      }
    }
};

void setup() {
  Serial.begin(115200);
  Serial.println("Arduino Nano ESP32 starting...");

  // Create the BLE Device
  BLEDevice::init("NanoESP32_WIT");

  // Create the BLE Server
  pServer = BLEDevice::createServer();
  pServer->setCallbacks(new MyServerCallbacks());

  // Create the BLE Service
  BLEService *pService = pServer->createService(SERVICE_UUID);

  // Create a BLE Characteristic
  pTxCharacteristic = pService->createCharacteristic(
                      CHARACTERISTIC_UUID_TX,
                      BLECharacteristic::PROPERTY_NOTIFY
                    );
                      
  pTxCharacteristic->addDescriptor(new BLE2902());

  BLECharacteristic * pRxCharacteristic = pService->createCharacteristic(
                       CHARACTERISTIC_UUID_RX,
                       BLECharacteristic::PROPERTY_WRITE
                     );

  pRxCharacteristic->setCallbacks(new MyCallbacks());

  // Start the service
  pService->start();

  // Start advertising
  BLEAdvertising *pAdvertising = BLEDevice::getAdvertising();
  pAdvertising->addServiceUUID(SERVICE_UUID);
  pAdvertising->setScanResponse(false);
  pAdvertising->setMinPreferred(0x0);  // set value to 0x00 to not advertise this parameter
  BLEDevice::startAdvertising();
  
  Serial.println("Arduino Nano ESP32 BLE initialized");
  Serial.println("Waiting for WT901 BLE connection...");
  Serial.println("Device name: NanoESP32_WIT");
  Serial.println("\nType 'help' for available commands");
  
  // Also scan for WT901 devices
  pBLEScan = BLEDevice::getScan();
  pBLEScan->setActiveScan(true);
  Serial.println("Starting BLE scan for WT901 device...");
}

void loop() {
  // Check for serial commands
  checkSerialCommands();
  
  // Scan for BLE devices periodically
  static unsigned long lastScan = 0;
  if (millis() - lastScan > 10000 && !connected) { // Scan every 10 seconds if not connected
    Serial.println("Scanning for WT901 BLE devices...");
    BLEScanResults foundDevices = pBLEScan->start(5, false);
    Serial.print("Devices found: ");
    Serial.println(foundDevices.getCount());
    
    for (int i = 0; i < foundDevices.getCount(); i++) {
      BLEAdvertisedDevice device = foundDevices.getDevice(i);
      Serial.print("Found: ");
      Serial.print(device.getName().c_str());
      Serial.print(" (");
      Serial.print(device.getAddress().toString().c_str());
      Serial.println(")");
      
      // Look for WTSDCL device name or specific MAC address
      if (device.getName().find("WTSDCL") != std::string::npos || 
          device.getAddress().toString() == "f1:83:64:71:33:8b") {
        Serial.println("WTSDCL sensor found! Attempting to connect...");
        
        // Stop scanning and connect as client
        pBLEScan->stop();
        
        BLEClient* pClient = BLEDevice::createClient();
        if (pClient->connect(&device)) {
          Serial.println("Successfully connected to WTSDCL!");
          connected = true;
          lastDataTime = millis();
          
          // Get the WTSDCL service and discover characteristics
          BLERemoteService* pRemoteService = pClient->getService(WTSDCL_SERVICE_UUID);
          if (pRemoteService == nullptr) {
            Serial.println("Failed to find WTSDCL service!");
          } else {
            Serial.println("Found WTSDCL service! Discovering characteristics...");
            
            // Get all characteristics in this service
            std::map<std::string, BLERemoteCharacteristic*>* pCharacteristics = pRemoteService->getCharacteristics();
            
            for (auto& characteristic : *pCharacteristics) {
              Serial.print("Found characteristic: ");
              Serial.println(characteristic.first.c_str());
              
              BLERemoteCharacteristic* pChar = characteristic.second;
              
              // Check if this characteristic supports notifications
              if (pChar->canNotify()) {
                Serial.println("  - Supports notifications! Setting up...");
                pChar->registerForNotify([](BLERemoteCharacteristic* pBLERemoteCharacteristic, uint8_t* pData, size_t length, bool isNotify) {
                  Serial.print("Received ");
                  Serial.print(length);
                  Serial.print(" bytes: ");
                  for (int i = 0; i < length; i++) {
                    Serial.print("0x");
                    Serial.print(pData[i], HEX);
                    Serial.print(" ");
                  }
                  Serial.println();
                  processIncomingData(pData, length);
                });
              }
              
              // Check if this characteristic supports reading
              if (pChar->canRead()) {
                Serial.println("  - Supports reading! Getting initial value...");
                std::string value = pChar->readValue();
                if (value.length() > 0) {
                  Serial.print("  - Initial value: ");
                  for (int i = 0; i < value.length(); i++) {
                    Serial.print("0x");
                    Serial.print((uint8_t)value[i], HEX);
                    Serial.print(" ");
                  }
                  Serial.println();
                  processIncomingData((uint8_t*)value.c_str(), value.length());
                }
              }
            }
          }
        } else {
          Serial.println("Failed to connect to WTSDCL");
        }
      }
    }
    pBLEScan->clearResults();
    lastScan = millis();
  }
  
  checkDataTimeout();
  delay(100);
}


void processIncomingData(uint8_t* data, int length) {
  // WTSDCL sends 28-byte packets starting with 0x55 0x61
  if (length == 28 && data[0] == 0x55 && data[1] == 0x61) {
    parseWTSDCLData(data);
    printAngleData();
    lastDataTime = millis();
  } else {
    Serial.print("Unexpected data format: ");
    Serial.print(length);
    Serial.println(" bytes");
  }
}

void parseWTSDCLData(uint8_t* data) {
  // WTSDCL 28-byte packet analysis - looking for actual angle data
  // Based on typical WT901 protocol, angles are usually in specific positions
  
  // Try different positions for angle data (little-endian 16-bit values)
  // These are likely the processed angle outputs, not raw sensor data
  
  // Position 1: Check bytes that might contain angle data
  int16_t angle1 = (data[3] << 8) | data[2];   // Bytes 2-3
  int16_t angle2 = (data[5] << 8) | data[4];   // Bytes 4-5  
  int16_t angle3 = (data[7] << 8) | data[6];   // Bytes 6-7
  
  // Position 2: Try later bytes that might be processed angles
  int16_t angle4 = (data[9] << 8) | data[8];   // Bytes 8-9
  int16_t angle5 = (data[11] << 8) | data[10]; // Bytes 10-11
  int16_t angle6 = (data[13] << 8) | data[12]; // Bytes 12-13
  
  // WT901 typically scales angles as: angle_degrees = raw_value / 32768.0 * 180.0
  // But for absolute orientation, it might be different scaling
  
  // Try different scaling factors to find the right one
  float rawRoll = angle1 / 100.0;    // Common scaling: divide by 100 for degrees
  float rawPitch = angle2 / 100.0;
  float rawYaw = angle3 / 100.0;
  
  // Alternative: try the standard WT901 scaling
  if (abs(rawRoll) > 180 || abs(rawPitch) > 180 || abs(rawYaw) > 360) {
    // If values are too large, try different bytes or scaling
    rawRoll = angle4 / 32768.0 * 180.0;
    rawPitch = angle5 / 32768.0 * 180.0; 
    rawYaw = angle6 / 32768.0 * 180.0;
  }
  
  // Handle automatic zeroing on startup
  if (autoZeroOnStart) {
    rollSum += rawRoll;
    pitchSum += rawPitch;
    yawSum += rawYaw;
    calibrationSamples++;
    
    if (calibrationSamples >= AUTO_ZERO_COUNT) {
      rollOffset = rollSum / AUTO_ZERO_COUNT;
      pitchOffset = pitchSum / AUTO_ZERO_COUNT;
      yawOffset = yawSum / AUTO_ZERO_COUNT;
      
      Serial.println("\n=== AUTO-ZERO COMPLETE ===");
      Serial.print("Initial Roll: "); Serial.print(rollOffset, 2); Serial.println("° (set as 0°)");
      Serial.print("Initial Pitch: "); Serial.print(pitchOffset, 2); Serial.println("° (set as 0°)");
      Serial.print("Initial Yaw: "); Serial.print(yawOffset, 2); Serial.println("° (set as 0°)");
      Serial.println("All angles now relative to startup position");
      Serial.println("==========================\n");
      
      autoZeroOnStart = false;
      calibrationSamples = 0;
      rollSum = pitchSum = yawSum = 0;
    } else {
      Serial.print("Auto-zeroing... ");
      Serial.print(calibrationSamples);
      Serial.print("/");
      Serial.println(AUTO_ZERO_COUNT);
      return;
    }
  }
  
  // Handle manual calibration
  if (calibrationMode) {
    rollSum += rawRoll;
    pitchSum += rawPitch;
    yawSum += rawYaw;
    calibrationSamples++;
    
    if (calibrationSamples >= CALIBRATION_COUNT) {
      rollOffset = rollSum / CALIBRATION_COUNT;
      pitchOffset = pitchSum / CALIBRATION_COUNT;
      yawOffset = yawSum / CALIBRATION_COUNT;
      
      Serial.println("\n=== MANUAL CALIBRATION COMPLETE ===");
      Serial.print("New Roll offset: "); Serial.println(rollOffset, 3);
      Serial.print("New Pitch offset: "); Serial.println(pitchOffset, 3);
      Serial.print("New Yaw offset: "); Serial.println(yawOffset, 3);
      Serial.println("===================================\n");
      
      calibrationMode = false;
      calibrationSamples = 0;
      rollSum = pitchSum = yawSum = 0;
    } else {
      Serial.print("Manual calibrating... ");
      Serial.print(calibrationSamples);
      Serial.print("/");
      Serial.println(CALIBRATION_COUNT);
      return;
    }
  }
  
  // Apply calibration offsets
  angleData.roll = rawRoll - rollOffset;
  angleData.pitch = rawPitch - pitchOffset;
  angleData.yaw = rawYaw - yawOffset;
  angleData.timestamp = millis();
  
  // Add to data history for plotting
  addDataPoint();
  
  // Debug: Show raw interpretations occasionally to help find correct angle data
  static int debugCounter = 0;
  debugCounter++;
  if (debugCounter % 100 == 0) {  // Show every 100 samples
    Serial.println("\n=== DEBUG: Raw Data Interpretations ===");
    Serial.print("Pos1 (2-3,4-5,6-7): "); 
    Serial.print(angle1/100.0, 1); Serial.print("° ");
    Serial.print(angle2/100.0, 1); Serial.print("° ");
    Serial.print(angle3/100.0, 1); Serial.println("°");
    
    Serial.print("Pos2 (8-9,10-11,12-13): ");
    Serial.print(angle4/100.0, 1); Serial.print("° ");
    Serial.print(angle5/100.0, 1); Serial.print("° ");
    Serial.print(angle6/100.0, 1); Serial.println("°");
    
    Serial.print("Using: R=");
    Serial.print(rawRoll, 2); Serial.print("° P=");
    Serial.print(rawPitch, 2); Serial.print("° Y=");
    Serial.print(rawYaw, 2); Serial.println("°");
    Serial.println("=====================================\n");
  }
}

void checkDataTimeout() {
  if (connected && (millis() - lastDataTime > CONNECTION_TIMEOUT)) {
    Serial.println("Warning: No data received for 5 seconds");
    lastDataTime = millis();
  }
}

bool verifyChecksum(uint8_t* data) {
  uint8_t sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += data[i];
  }
  return (sum == data[10]);
}

void parseAngleData(uint8_t* data) {
  int16_t rollRaw = (data[3] << 8) | data[2];
  int16_t pitchRaw = (data[5] << 8) | data[4];
  int16_t yawRaw = (data[7] << 8) | data[6];
  
  angleData.roll = rollRaw / 32768.0 * 180.0;
  angleData.pitch = pitchRaw / 32768.0 * 180.0;
  angleData.yaw = yawRaw / 32768.0 * 180.0;
  angleData.timestamp = millis();
}

void printAngleData() {
  Serial.print("Time: ");
  Serial.print(angleData.timestamp);
  Serial.print("ms | Roll: ");
  Serial.print(angleData.roll, 2);
  Serial.print("° | Pitch: ");
  Serial.print(angleData.pitch, 2);
  Serial.print("° | Yaw: ");
  Serial.print(angleData.yaw, 2);
  Serial.println("°");
}

void startCalibration() {
  Serial.println("\n=== STARTING CALIBRATION ===");
  Serial.println("Keep the sensor still and level...");
  Serial.println("===============================");
  calibrationMode = true;
  calibrationSamples = 0;
  rollSum = pitchSum = yawSum = 0;
}

void addDataPoint() {
  rollHistory[dataIndex] = angleData.roll;
  pitchHistory[dataIndex] = angleData.pitch;
  yawHistory[dataIndex] = angleData.yaw;
  timeHistory[dataIndex] = angleData.timestamp;
  
  dataIndex = (dataIndex + 1) % MAX_DATA_POINTS;
}

void outputPlotData() {
  Serial.println("\n=== PLOT DATA OUTPUT ===");
  Serial.println("Format: Time(ms),Roll,Pitch,Yaw");
  
  int startIndex = (dataIndex == 0) ? 0 : dataIndex;
  for (int i = 0; i < MAX_DATA_POINTS; i++) {
    int idx = (startIndex + i) % MAX_DATA_POINTS;
    if (timeHistory[idx] != 0) { // Only output valid data points
      Serial.print(timeHistory[idx]);
      Serial.print(",");
      Serial.print(rollHistory[idx], 3);
      Serial.print(",");
      Serial.print(pitchHistory[idx], 3);
      Serial.print(",");
      Serial.println(yawHistory[idx], 3);
    }
  }
  Serial.println("=== END PLOT DATA ===\n");
}

void checkSerialCommands() {
  if (Serial.available()) {
    String command = Serial.readStringUntil('\n');
    command.trim();
    command.toLowerCase();
    
    if (command == "cal" || command == "calibrate") {
      startCalibration();
    } else if (command == "plot" || command == "data") {
      outputPlotData();
    } else if (command == "zero") {
      rollOffset = pitchOffset = yawOffset = 0;
      Serial.println("Offsets cleared (set to zero)");
    } else if (command == "help") {
      Serial.println("\n=== AVAILABLE COMMANDS ===");
      Serial.println("cal/calibrate - Start calibration");
      Serial.println("plot/data     - Output data for plotting");
      Serial.println("zero          - Clear calibration offsets");
      Serial.println("help          - Show this help");
      Serial.println("==========================\n");
    } else if (command.length() > 0) {
      Serial.println("Unknown command. Type 'help' for available commands.");
    }
  }
}