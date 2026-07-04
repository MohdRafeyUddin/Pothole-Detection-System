# Project Explanation

This document provides a comprehensive overview of the **Pothole Detection and Driver Alert System**, detailing the underlying problem, the proposed solution, and the architecture of the integrated system.

---

## 1. Problem Statement

Road maintenance is a critical factor for vehicle longevity and traffic safety. Potholes—depressions in a road surface where traffic has broken away—are a primary cause of:
- **Vehicle Damage**: Suspending systems, tires, rims, and wheel alignments are highly vulnerable to impact stress.
- **Accidents**: Drivers often swerve unpredictably to avoid potholes, leading to collisions with other vehicles, pedestrians, or obstacles.
- **Economic Loss**: Slow commutes, vehicular repairs, and high road infrastructure rehabilitation costs impact economies globally.

Traditional pothole reporting relies on manual inspections or user reports, which are slow, inconsistent, and fail to alert drivers in real-time.

---

## 2. Proposed Solution

This project implements an **intelligent, real-time alert system** combining **Computer Vision (AI)** and **Internet of Things (IoT)** hardware:
1. **Visual Pre-detection**: A dashboard-mounted camera scans the path ahead. A YOLO-based deep learning model detects pothole outlines on the road surface, providing early warnings even before the vehicle arrives at the defect.
2. **Physical Verification**: An under-carriage mounted HC-SR04 ultrasonic sensor measures the road's topography. As the vehicle drives over, any sudden increase in distance verifies the presence and exact depth of the pothole.
3. **Driver Alert Actuation**: Immediate warnings are delivered via a 16x2 LCD display showing the pothole size (Small, Medium, Big) and a buzzer sounding distinct beeping patterns corresponding to the danger level.

---

## 3. System Architecture

The project has a modular structure divided into two primary subsystems:

```text
    ┌─────────────────────────────────────────────────────────┐
    │                 VEHICLE DASHBOARD / CPU                 │
    │                                                         │
    │  ┌────────────┐      ┌───────────────┐                  │
    │  │ USB Camera │ ───> │  Python App   │                  │
    │  └────────────┘      │  (YOLO + CV2) │                  │
    │                      └───────┬───────┘                  │
    └──────────────────────────────┼──────────────────────────┘
                                   │ USB Serial (Optional)
                                   ▼
    ┌─────────────────────────────────────────────────────────┐
    │                   UNDER-CARRIAGE / IoT                  │
    │                                                         │
    │  ┌────────────┐      ┌───────────────┐      ┌────────┐  │
    │  │ Ultrasonic │ ───> │ NodeMCU board │ ───> │ Buzzer │  │
    │  │  (HC-SR04) │      │   (ESP8266)   │      └────────┘  │
    │  └────────────┘      └───────┬───────┘                  │
    │                              │                          │
    │                              ▼                          │
    │                         ┌─────────┐                     │
    │                         │ 16x2LCD │                     │
    │                         └─────────┘                     │
    └─────────────────────────────────────────────────────────┘
```

### Subsystems:
- **Computer Vision Subsystem (Local Python Runtime)**: Runs a convolutional neural network (CNN) model (YOLO) optimized to execute on low-power devices. It processes video streams and provides visual HUD alarms on the driver's screen.
- **IoT Subsystem (ESP8266 Microcontroller)**: Evaluates road surface distance telemetry in real-time. Runs dedicated C++ firmware using non-blocking interrupt routines to actuate sound warnings and print metrics on the dashboard LCD.

---

## 4. Workflows

### Computer Vision Workflow
1. **Acquire Input Frame**: Read raw frame from the USB Camera.
2. **Enhance Frame Quality**: Filter and equalize frame contrast to compensate for varying illumination (such as glare, overcast, or damp asphalt).
3. **Evaluate Network**: Feed the frame to the custom-trained YOLO network.
4. **Filter Detections**: Ignore detections with confidence under $45\%$ or dimensions smaller than 40x40 pixels.
5. **Anti-Flicker Validation**: Buffer detections over 3 frames to verify overlapping boxes, eliminating false detections.
6. **Overlay UI**: Render red bounding boxes, confidence tags, and the warning banner on the video canvas.

### IoT Sensor Workflow
1. **Measure Distance**: NodeMCU triggers an ultrasonic pulse and measures echo flight duration.
2. **Compute Depth**: Calculate distance in centimeters.
3. **Subtract Baseline**: Calculate `Difference = Current Distance - 70 cm`.
4. **Classify Pothole**:
   - If Difference $\le 5$ cm: Normal Road (no warning).
   - If $5 < \text{Difference} \le 7$ cm: Small Pothole (slow warning tone).
   - If $7 < \text{Difference} \le 10$ cm: Medium Pothole (medium warning tone).
   - If Difference $> 10$ cm: Big Pothole (fast warning tone).
5. **Actuate LCD and Buzzer**: Write warnings to the Liquid Crystal Display and set buzzer toggle interval parameters.
