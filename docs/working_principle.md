# Working Principle

This document explains the technical working principle and execution sequence of the **Pothole Detection and Driver Alert System**.

---

## 1. System Block Diagram & Flow

The system integrates a cloud/camera computer vision subsystem and a physical telemetry sensor subsystem to maximize detection accuracy:

```text
       [Roadway Ahead]
              │
       ┌──────┴──────┐
       ▼             ▼
  [Camera Feed]  [Ultrasonic Pulses (HC-SR04)]
       │             │
  (Computer)         (NodeMCU ESP8266)
       │             │
  [YOLO Model]   [Distance telemetry subtraction]
       │             │
 [Pothole Bounding]  [Compare to 70cm baseline]
       │             │
  [HUD Banner]       [Determine pothole scale]
       │             │
       ▼             ▼
[Driver Screen]  [LCD Display + Piezo Buzzer Warning]
```

---

## 2. Telemetry Processing Pipeline

### Phase A: Computer Vision Processing
1. **Frame Capture**: A vehicle-mounted camera captures continuous frames of the roadway ahead.
2. **Preprocessing**: The frame is resized to $640 \times 480$ pixels. A bilateral filter is applied to remove noise while preserving road edges. CLAHE (Contrast Limited Adaptive Histogram Equalization) is performed to balance dark shadows and bright sunlight highlights.
3. **YOLO Inference**: The processed frame passes through a trained **YOLOv8** model network:
   - Extracted features predict bounding boxes with associated classification probabilities.
   - If a bounding box contains a classification confidence scoring higher than the threshold ($45\%$), a pothole candidate is recognized.
4. **Anti-Flicker Validation**: To prevent false positives from transient shadow patterns:
   - Detections are pushed into a 3-frame historical buffer.
   - Bounding boxes are only drawn on the dashboard monitor if they overlap significantly (IoU > 0.3) in at least 2 out of the 3 consecutive frames.
5. **Dashboard Output**: Confirmed potholes are highlighted in a red overlay, and a high-visibility warning banner (`WARNING: POTHOLE DETECTED`) is drawn on the screen.

### Phase B: IoT Sensor Subsystem
1. **Triggering**: The NodeMCU periodically (every 150ms) triggers the HC-SR04 ultrasonic sensor by pulsing its `TRIG` pin high for 10 microseconds.
2. **Telemetry Reading**: The HC-SR04 emits an 8-cycle ultrasonic burst. The returning wave drives the `ECHO` pin high. The NodeMCU measures the duration of this high signal.
3. **Distance Calculation**:
   $$\text{Distance (cm)} = \frac{\text{Duration (}\mu\text{s)} \times 0.034\text{ cm/}\mu\text{s}}{2}$$
4. **Comparison Step**: The calculated distance is compared against the normal flat-road height (configured at **70 cm**):
   $$\text{Difference} = \text{Current Distance} - 70\text{ cm}$$
5. **State Decision Tree**:
   - **Negative Difference** ($\le 0$): Represents road bumps or debris. The system ignores these to avoid false road-damage warnings.
   - **Flat Road** ($\le 5\text{ cm}$): Normal road condition. No alert.
   - **Deepening** ($>5\text{ cm}$): Represents a structural hole in the roadway (pothole). The depth categorizes the severity level:
     - **5 to 7 cm**: Small Pothole $\rightarrow$ Slow Warning Tone (1Hz).
     - **7 to 10 cm**: Medium Pothole $\rightarrow$ Medium Warning Tone (2Hz).
     - **Over 10 cm**: Big Pothole $\rightarrow$ Fast Emergency Tone (5Hz).
6. **Actuation**: The NodeMCU drives the LCD screen with parallel data, updating status strings and showing precise distance metrics. Simultaneously, it cycles digital port D8 to pulse the piezo buzzer in non-blocking intervals.
