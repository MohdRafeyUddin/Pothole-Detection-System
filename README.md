# Pothole Detection and Driver Alert System using IoT and Computer Vision

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](#)
[![Python Version](https://img.shields.io/badge/python-3.8%20%7C%203.9%20%7C%203.10%20%7C%203.11-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-NodeMCU%20ESP8266%20%7C%20Windows%20%7C%20Linux-orange.svg)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An intelligent, hybrid vehicle safety system that integrates real-time **Computer Vision (YOLO)** and **Internet of Things (IoT) ultrasonic telemetry** to pre-detect road potholes visually and verify their depth physically, providing early driver alerts through LCD displays and piezo alarms.

---

## 📸 System Showcase

![System Mockup](images/pothole_system_mockup.png)
*Figure 1: Conceptual illustration showing the unified driver dashboard containing the real-time YOLO visual feed and the physical IoT hardware telemetry.*

---

## ✨ Features

- **✔ Real-Time Pothole Detection**: Leverages a high-performance **YOLOv8** model to spot potholes in the road surface ahead.
- **✔ Anti-Flicker Visual Tracking**: Incorporates frame-by-frame Intersection over Union (IoU) filtering to eliminate transient false detections.
- **✔ Active Depth Verification**: Measures physical distance to the road surface using an under-carriage ultrasonic sensor to cross-verify potholes.
- **✔ Severity Classification**: Classifies defects into **Small**, **Medium**, and **BIG** categories based on verified displacement depth.
- **✔ Sound Warning Actuation**: Drives a piezo buzzer with progressive, non-blocking frequency beeps corresponding to alert urgency.
- **✔ LCD HUD Display**: Provides clear, real-time metrics (distance in cm, depth difference, and safety classifications) directly to the driver's dash.

---

## 🛠️ Technologies Used

- **Hardware**: NodeMCU ESP8266, HC-SR04 Ultrasonic Sensor, 16x2 Character LCD, Sharp 27CN Piezo Buzzer, resistors (2kΩ), USB cabling.
- **Computer Vision**: OpenCV, Ultralytics YOLOv8, NumPy.
- **IoT & Control**: C++ (Arduino IDE Framework), PySerial, ThingSpeak API Cloud Logging.
- **Tooling**: Git, VS Code, Markdown documentation.

---

## 📁 Repository Structure

```text
Pothole-Detection-System/
├── computer_vision/
│   ├── pothole_detection.py      # Main Python camera processing script
│   ├── requirements.txt          # Python package requirements
│   ├── README.md                 # Setup guide for the CV subsystem
│   ├── models/
│   │   └── pothole_model.pt      # Pre-trained YOLOv8 weights (placeholder/target)
│   └── test_images/              # Folder for validation photos
├── nodemcu_code/
│   └── pothole_detector.ino      # C++ firmware for NodeMCU ESP8266
├── hardware/
│   ├── connections.md            # Detailed wiring tables & voltage divider math
│   ├── components.md             # Complete hardware Bill of Materials (BOM)
│   └── circuit_diagram.png       # Generated wiring connection diagram
├── docs/
│   ├── setup_guide.md            # Environmental setup & firmware flashing guide
│   ├── working_principle.md      # Detailed algorithmic workflows
│   └── project_explanation.md    # Problem statement, proposed solution, & design
├── images/
│   └── pothole_system_mockup.png # Conceptual mockup graphic
├── legacy/                       # Backup folder for historical codebase
│   ├── old_requirements.txt      # Legacy dependencies
│   ├── index.py                  # Legacy implementation
│   └── advanced_pothole_detection.py # Legacy backup script
├── .gitignore                    # Environment filter rules for clean repository
└── README.md                     # Main landing page
```

---

## 🔌 Hardware Connections Summary

Below is a brief summary of the connections. For complete detail and the voltage divider safety instructions, view [connections.md](hardware/connections.md).

### Schematic Layout
![Circuit Schematic](hardware/circuit_diagram.png)
*Figure 2: Complete hardware connection diagram showing NodeMCU, LCD, sensor, and buzzer layout.*

### Pin Connections Table
- **LCD 16x2**: RS -> **D1**, E -> **D2**, D4 -> **D3**, D5 -> **D4**, D6 -> **D7**, D7 -> **D0**. Power: VSS/RW/LED- -> **GND**, VDD/LED+ -> **Vin (5V)**.
- **HC-SR04**: VCC -> **Vin (5V)**, GND -> **GND**, TRIG -> **D5**, ECHO -> **D6** *(via a protective 2kΩ/2kΩ voltage divider)*.
- **Piezo Buzzer**: Positive (+) -> **D8**, Negative (-) -> **GND**.

---

## 📊 System Architecture & Data Flow

```mermaid
graph TD
    %% Subsystems
    subgraph CV_Subsystem ["Computer Vision Subsystem (Python)"]
        A[Dashboard Camera] -->|Read Frames| B[Frame Preprocessing]
        B -->|Enhance Contrast| C[YOLOv8 Inference]
        C -->|Pothole Box Coordinates| D[Anti-Flicker Filter]
        D -->|Confirm Detections| E[Dashboard HUD Display]
        E -->|Overlay warning| F[WARNING: POTHOLE DETECTED]
    end

    subgraph IoT_Subsystem ["IoT & Sensor Subsystem (NodeMCU)"]
        G[HC-SR04 Ultrasonic] -->|Echo Travel Duration| H[NodeMCU ESP8266]
        H -->|Compute Distance| I{Difference = Dist - 70cm}
        I -->|<= 5cm| J[Normal Road - Buzzer OFF]
        I -->|6 to 7cm| K[Small Pothole - Slow Beep]
        I -->|8 to 10cm| L[Medium Pothole - Medium Beep]
        I -->|> 10cm| M[BIG POTHOLE - Fast Emergency Beep]
        J & K & L & M -->|Render Telemetry| N[16x2 LCD Display]
    end

    %% Serial Link
    F -.->|USB Serial Link COM5| H
```

---

## 🚀 Quick Setup Guide

### 1. Program the Microcontroller
1. Connect the NodeMCU to your PC using a micro-USB cable.
2. In the Arduino IDE, add the ESP8266 board package URL `http://arduino.esp8266.com/stable/package_esp8266com_index.json` under Preferences.
3. Install the **LiquidCrystal** library using the Library Manager.
4. Select board **NodeMCU 1.0 (ESP-12E Module)** and flash the sketch: [pothole_detector.ino](nodemcu_code/pothole_detector.ino).

### 2. Configure Python CV Environment
1. Navigate to the vision module folder:
   ```bash
   cd computer_vision
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```
3. Install dependencies and run detection:
   ```bash
   pip install -r requirements.txt
   python pothole_detection.py
   ```
*(For detailed steps, troubleshooting, and serial port overrides, review the [setup_guide.md](docs/setup_guide.md)).*

---

## 🔮 Future Enhancements

- **🛰️ GPS Location Mapping**: Log longitude and latitude coordinate strings to record pothole locations on maps.
- **☁️ Cloud Web Dashboard**: Stream data via Wi-Fi to database nodes (e.g. Firebase or ThingSpeak) for road maintenance agencies.
- **📱 Driver Mobile App**: Broadcast alerts to a companion smartphone application over Bluetooth Low Energy (BLE).
- **🚗 V2V Warning Network**: Enable Vehicle-to-Vehicle (V2V) alerts to warn trailing vehicles of upcoming road defects.

---

## 📝 GitHub Setup Commands

To initialize and upload this project to the target repository:
```bash
git init
git add .
git commit -m "Complete AI IoT pothole detection system"
git branch -M main
git remote add origin https://github.com/MohdRafeyUddin/Pothole-Detection-System.git
git push -u origin main
```
