# Hardware Wiring & Pin Connections

This document details the hardware layout, pin assignments, and crucial electrical considerations for the **Pothole Detection and Driver Alert System**.

---

## 1. Connection Reference Tables

### NodeMCU ESP8266 to 16x2 Character LCD (Parallel 4-Bit Mode)
The LCD requires standard parallel connections. Below is the pin mapping:

| LCD Pin | LCD Label | NodeMCU Pin | GPIO Pin | Description |
|:---:|:---|:---:|:---:|:---|
| **1** | VSS | **GND** | GND | Ground |
| **2** | VDD | **Vin** | 5V | LCD Logic Supply (5V) |
| **3** | VO | **GND** | GND | Contrast Control (Set to ground for max contrast) |
| **4** | RS | **D1** | GPIO5 | Register Select |
| **5** | R/W | **GND** | GND | Read/Write (Write mode active) |
| **6** | E | **D2** | GPIO4 | Enable Signal |
| **11** | D4 | **D3** | GPIO0 | Data Line 4 |
| **12** | D5 | **D4** | GPIO2 | Data Line 5 |
| **13** | D6 | **D7** | GPIO13 | Data Line 6 |
| **14** | D7 | **D0** | GPIO16 | Data Line 7 |
| **15** | LED+ | **Vin** | 5V | Backlight Anode (+) |
| **16** | LED- | **GND** | GND | Backlight Cathode (-) |

### NodeMCU ESP8266 to HC-SR04 Ultrasonic Sensor
The HC-SR04 operates at 5V. To prevent damage to the NodeMCU's 3.3V logic input, a **voltage divider** is required on the ECHO line.

| HC-SR04 Pin | NodeMCU Pin | Voltage Level | Description |
|:---:|:---:|:---:|:---|
| **VCC** | **Vin** | 5V Input | Power Supply |
| **GND** | **GND** | Ground | Ground |
| **TRIG** | **D5** | 3.3V Output (from NodeMCU) | Trigger Pulse Input |
| **ECHO** | **D6** *(via divider)* | 5V Output -> 2.5V Input | Echo Echo Return Pulse |

### NodeMCU ESP8266 to Piezo Buzzer (Sharp 27CN)
A small alert buzzer is driven directly from D8.

| Buzzer Lead | NodeMCU Pin | Description |
|:---:|:---:|:---|
| **Positive (+)** | **D8** (GPIO15) | Active High Output |
| **Negative (-)** | **GND** | Common Ground |

---

## 2. Voltage Divider Circuit (Crucial Safety Note)

> [!WARNING]
> **Do not connect the HC-SR04 ECHO pin directly to NodeMCU D6.** 
> The NodeMCU ESP8266 runs on **3.3V logic**. The HC-SR04 outputs **5V** logic high signals. Connecting the ECHO pin directly can degrade or burn out the NodeMCU GPIO pins.

To step down the 5V ECHO output to a safe ~2.5V level, construct a 1:1 voltage divider using two **2kΩ resistors**:

```text
ECHO Pin (HC-SR04 Output)
      |
    [2kΩ Resistor]
      |
      +----- NodeMCU D6 (GPIO12 Input)
      |
    [2kΩ Resistor]
      |
    GND (Common Ground)
```

### Calculation:
$$V_{out} = V_{in} \times \frac{R_2}{R_1 + R_2} = 5\text{V} \times \frac{2\text{k}\Omega}{2\text{k}\Omega + 2\text{k}\Omega} = 2.5\text{V}$$
A 2.5V logic level is safely read by the ESP8266 as `HIGH` (which expects minimum $0.75 \times V_{cc} \approx 2.47\text{V}$).

---

## 3. Circuit Overview & Connections Schematic

The overall system layout can be visualized in the [Circuit Diagram](file:///C:/Users/rafey/Desktop/pothole/Pothole-Detection-System/hardware/circuit_diagram.png) page.
1. **Powering the system**: Connect the NodeMCU to a USB 5V adapter. This provides 5V raw on the `Vin` pins of the board, which subsequently powers the LCD logic, LCD backlight, and the HC-SR04 sensor.
2. **Piezo Buzzer Connection**: The Sharp 27CN buzzer requires low current. It is driven from digital pin D8. For heavier/louder alarm buzzers, utilize a NPN transistor (e.g. BC547) circuit.
