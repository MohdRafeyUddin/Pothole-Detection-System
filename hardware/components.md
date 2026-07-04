# Component List: Hardware & Software Requirements

This document enumerates the materials required to assemble and configure the entire **Pothole Detection and Driver Alert System**.

---

## 1. Hardware Bill of Materials (BOM)

| Component Name | Quantity | Specifications / Purpose |
|:---|:---:|:---|
| **NodeMCU ESP8266 Amica** | 1 | Microcontroller board with built-in Wi-Fi, based on the ESP-12E chip. Interfaces sensor readings and drives alerts. |
| **HC-SR04 Ultrasonic Sensor** | 1 | Non-contact distance measurement sensor. Works by transmitting ultrasound pulses and timing their echo reflections to detect depth changes. |
| **Sharp 27CN Piezo Buzzer** | 1 | 5V sound alert buzzer. Signals sound tones based on the pothole severity (slow, medium, fast beeps). |
| **16x2 Character LCD Display** | 1 | Parallel LCD (HD44780 chipset compatible). Displays real-time road conditions and distance stats to the driver. |
| **2kΩ Resistors** | 2 | Carbon film resistors ($1/4$ Watt). Configures the protective voltage divider circuit for the ESP8266's D6 input pin. |
| **Jumper Wires** | 1 Pack | Male-to-Male (M-M) and Female-to-Male (F-M) DuPont cables to interconnect elements on the breadboard. |
| **Solderless Breadboard** | 1 | standard medium prototyping board. |
| **Micro-USB Cable** | 1 | Connects NodeMCU to the computer for programming (power & data transfer). |

---

## 2. Software & Development Tools

### Embedded Firmware Toolchain
- **Arduino IDE** (v1.8.x or v2.x): Integrated Development Environment used to compile and flash the NodeMCU sketch. [Download Link](https://www.arduino.cc/en/software).
- **CP210x USB to UART Bridge Driver**: Virtual COM port driver for NodeMCU boards featuring CP2102 chips. [Silicon Labs Driver Page](https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers).
- **ESP8266 Arduino Core BSP**: Board Support Package adding NodeMCU boards to the Arduino compiler list.

### Machine Learning & Computer Vision
- **Python (v3.8 - v3.11)**: Base environment runtime.
- **OpenCV Python (`opencv-python`)**: Library for image and video frame manipulation, resizing, filtering, and visual overlays.
- **Ultralytics YOLO (`ultralytics`)**: Framework used to load and execute the pre-trained `pothole_model.pt` object detection model.
- **NumPy (`numpy`)**: Required for numerical matrix arrays representation in frame manipulation.
- **PySerial (`pyserial`)**: Enables Python to transmit trigger packets to the NodeMCU via a USB Serial interface.
- **Requests (`requests`)**: Used for background HTTP requests to update ThingSpeak channel fields.

### IDE & Version Control
- **Visual Studio Code / Antigravity**: Primary text editor and coding helper.
- **Git & GitHub**: Version control tools to initialize local commits and push directories to the target remote repository: [Pothole-Detection-System](https://github.com/MohdRafeyUddin/Pothole-Detection-System).
