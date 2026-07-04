# Software Setup Guide

Follow these step-by-step instructions to configure the development environments for both the NodeMCU ESP8266 microcontroller and the Python computer vision subsystem.

---

## 1. Arduino IDE Setup (Microcontroller Firmware)

### Step 1.1: Install Arduino IDE
1. Download and install the latest version of the **Arduino IDE** (v1.8.x or v2.x) from the official website: [arduino.cc/en/software](https://www.arduino.cc/en/software).

### Step 1.2: Add ESP8266 Board Manager URL
1. Open the Arduino IDE.
2. Go to **File** -> **Preferences**.
3. Locate the **Additional Boards Manager URLs** field and paste the following URL:
   ```text
   http://arduino.esp8266.com/stable/package_esp8266com_index.json
   ```
4. Click **OK** to save.

### Step 1.3: Install ESP8266 Board Package
1. Go to **Tools** -> **Board** -> **Boards Manager...**
2. In the search box, type **ESP8266**.
3. Find **esp8266** by **ESP8266 Community** and click **Install**. Wait for the installation to finish.

### Step 1.4: Select the NodeMCU Board
1. Go to **Tools** -> **Board** -> **ESP8266 Boards**.
2. Select **NodeMCU 1.0 (ESP-12E Module)**.
3. Configure the following port parameters:
   - **Upload Speed**: `115200`
   - **Port**: Select the COM port corresponding to your connected NodeMCU (e.g. `COM5` on Windows, `/dev/ttyUSB0` on Linux/macOS). *(If no port appears, download and install the CP210x driver linked in components.md)*.

### Step 1.5: Install Required Libraries
The sketch uses the standard **LiquidCrystal** library for parallel LCD interaction.
1. Go to **Sketch** -> **Include Library** -> **Manage Libraries...**
2. In the search bar, type **LiquidCrystal**.
3. Select the library by **Arduino, Adafruit** and click **Install**.

### Step 1.6: Compile & Flash the Code
1. Open [pothole_detector.ino](file:///C:/Users/rafey/Desktop/pothole/Pothole-Detection-System/nodemcu_code/pothole_detector.ino) in the Arduino IDE.
2. Verify the wiring matches [connections.md](file:///C:/Users/rafey/Desktop/pothole/Pothole-Detection-System/hardware/connections.md).
3. Click the **Verify** button (check icon) to compile.
4. Click the **Upload** button (arrow icon) to write the firmware to the ESP8266.

---

## 2. Python Environment Setup (Computer Vision Subsystem)

The computer vision part executes on your local computer, utilizing camera images to identify potholes and optionally transmit signals to the ESP8266 over Serial.

### Step 2.1: Open Project Directory
Open your terminal/command prompt and navigate into the `computer_vision` subdirectory:
```bash
cd C:/Users/rafey/Desktop/pothole/Pothole-Detection-System/computer_vision
```

### Step 2.2: Establish Virtual Environment
Create an isolated environment to prevent dependency conflicts with system packages:
```bash
# Create environment
python -m venv .venv

# Activate environment
# On Windows (Command Prompt):
.venv\Scripts\activate
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate
```

### Step 2.3: Install Packages
Upgrade `pip` and install all required modules using the requirements file:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 2.4: Execute the Vision Script
Start the real-time detection pipeline:
```bash
python pothole_detection.py
```
*Note: Make sure your webcam or external camera is plugged in before executing the script.*
