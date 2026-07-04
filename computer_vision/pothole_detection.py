import os
import cv2
import numpy as np
import time
import requests
import threading
import serial
from ultralytics import YOLO

# ==========================================
# --- CONFIGURATION SETTINGS ---
# ==========================================
# Locate path to model file relative to this script directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(SCRIPT_DIR, "models", "pothole_model.pt")

# Arduino Connection Settings
ARDUINO_PORT = "COM5"            # Default serial port (change as needed)
ARDUINO_BAUDRATE = 115200        # NodeMCU standard baudrate
ENABLE_ARDUINO = False           # Set to True to enable Serial notifications to NodeMCU

# ThingSpeak IoT Settings
THINGSPEAK_API_KEY = "YOUR_API_KEY"  # Replace with actual API key
THINGSPEAK_URL = "https://api.thingspeak.com/update"
THINGSPEAK_DELAY = 15            # Interval limit for free API rate limits (seconds)
ENABLE_THINGSPEAK = False        # Set to True to enable ThingSpeak data uploading

# Inference and Filtering Parameters
CONFIDENCE_THRESHOLD = 0.45      # Minimum confidence detection threshold
IOU_THRESHOLD = 0.45             # Intersection over Union for NMS filtering
MIN_BOX_DIM = 40                 # Minimum box dimension in pixels to filter noise

# Visualization Options
BOX_COLOR = (0, 0, 255)          # RED bounding box
TEXT_COLOR = (255, 255, 255)     # WHITE text
WARNING_BG = (0, 0, 255)         # RED background for on-screen alarm HUD
WARNING_TEXT = (255, 255, 255)   # WHITE text for warning label
FONT = cv2.FONT_HERSHEY_SIMPLEX

# Anti-Flicker Frame Buffer Settings
FRAME_WINDOW = 3
detection_history = []

def preprocess_frame(frame):
    """
    Applies bilateral filters and CLAHE contrast equalization for robustness 
    against poor lighting, shadows, and rainy weather.
    """
    filtered = cv2.bilateralFilter(frame, 9, 75, 75)
    lab = cv2.cvtColor(filtered, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)
    limg = cv2.merge((cl, a, b))
    enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
    return enhanced

def send_to_thingspeak(pothole_detected):
    """
    Spawns a separate daemon thread to log telemetry status to ThingSpeak 
    without causing any frame drops in the video processing thread.
    """
    if not ENABLE_THINGSPEAK:
        return
        
    def _send():
        try:
            url = f"{THINGSPEAK_URL}?api_key={THINGSPEAK_API_KEY}&field2={pothole_detected}"
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                print(f"[ThingSpeak] Successfully uploaded status: field2={pothole_detected}")
            else:
                print(f"[ThingSpeak] Failed upload. Status code: {response.status_code}")
        except Exception as e:
            print(f"[ThingSpeak] Error writing data: {e}")
            
    thread = threading.Thread(target=_send)
    thread.daemon = True
    thread.start()

def connect_to_camera():
    """
    Scans for active video camera modules across index 0 to 4.
    Returns Open VideoCapture instance or None.
    """
    print("[SYSTEM] Scanning for camera device...")
    for i in [1, 2, 3, 4, 0]:
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            # Setup resolution parameters
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1) # Minimize buffer latency
            
            ret, _ = cap.read()
            if ret:
                print(f"[SYSTEM] Camera found on index {i}")
                return cap
            cap.release()
    return None

def calculate_iou(box1, box2):
    """
    Calculates Intersection over Union of two bounding boxes.
    """
    x1_1, y1_1, x2_1, y2_1 = box1
    x1_2, y1_2, x2_2, y2_2 = box2
    
    x_left = max(x1_1, x1_2)
    y_top = max(y1_1, y1_2)
    x_right = min(x2_1, x2_2)
    y_bottom = min(y2_1, y2_2)
    
    if x_right < x_left or y_bottom < y_top:
        return 0.0
        
    intersection_area = (x_right - x_left) * (y_bottom - y_top)
    box1_area = (x2_1 - x1_1) * (y2_1 - y1_1)
    box2_area = (x2_2 - x1_2) * (y2_2 - y1_2)
    
    return intersection_area / float(box1_area + box2_area - intersection_area)

def main():
    print(f"[SYSTEM] Initializing model load: {MODEL_PATH}")
    if not os.path.exists(MODEL_PATH):
        print(f"[ERROR] Pothole model file not found at: '{MODEL_PATH}'")
        print("[ACTION] Please save your trained 'pothole_model.pt' inside the 'computer_vision/models/' folder.")
        return
        
    try:
        model = YOLO(MODEL_PATH)
        print("[SYSTEM] YOLO Model loaded successfully.")
    except Exception as e:
        print(f"[ERROR] Failed to load model structure: {e}")
        return

    # Arduino Serial Link setup
    arduino = None
    if ENABLE_ARDUINO:
        print(f"[SYSTEM] Connecting to NodeMCU over serial port '{ARDUINO_PORT}'...")
        try:
            arduino = serial.Serial(ARDUINO_PORT, ARDUINO_BAUDRATE, timeout=1)
            time.sleep(2)  # Wait for microcontroller auto-reset
            print("[SYSTEM] NodeMCU serial connection active.")
        except Exception as e:
            print(f"[WARNING] Could not connect to Serial port: {e}. Standalone mode active.")

    cap = connect_to_camera()
    if not cap:
        print("[ERROR] No valid camera capture devices detected.")
        return

    prev_time = 0
    arduino_last_state = 0
    last_thingspeak_time = 0
    last_sent_status = -1

    print("[SYSTEM] Video inference online. Focus window and press 'q' to shut down.")

    while True:
        ret, frame = cap.read()
        
        # Handle camera loss gracefully
        if not ret:
            print("\n[WARNING] Camera stream interrupted. Trying to establish link...")
            cap.release()
            
            # Show connection lost banner on dashboard
            reconnect_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(reconnect_frame, "Link Lost. Reconnecting Camera...", (70, 240), FONT, 0.7, (0, 0, 255), 2)
            cv2.imshow("Driver Dashboard - Pothole Detection", reconnect_frame)
            cv2.waitKey(1)
            
            time.sleep(2)
            cap = connect_to_camera()
            if not cap:
                continue
            continue

        # Keep frame dimensions standard
        h, w = frame.shape[:2]
        new_w = 640
        new_h = int(h * (new_w / w))
        frame = cv2.resize(frame, (new_w, new_h))

        # Filter contrast noise
        processed_frame = preprocess_frame(frame)

        # Run predictions
        results = model.predict(
            source=processed_frame, 
            conf=CONFIDENCE_THRESHOLD, 
            iou=IOU_THRESHOLD, 
            device='cpu', 
            verbose=False
        )

        current_detections = []

        for r in results:
            boxes = r.boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0]
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                
                width = x2 - x1
                height = y2 - y1
                
                # Check for minimum dimensions to prevent small noise boxes
                if width <= MIN_BOX_DIM or height <= MIN_BOX_DIM:
                    continue

                conf = float(box.conf[0])
                current_detections.append((x1, y1, x2, y2, conf))

        # Anti-Flicker confirmation logic
        global detection_history
        detection_history.append(current_detections)
        if len(detection_history) > FRAME_WINDOW:
            detection_history.pop(0)

        confirmed_detections = []
        if len(detection_history) > 0:
            for current_det in current_detections:
                overlap_count = 1
                for past_frame_dets in detection_history[:-1]:
                    has_overlap = False
                    for past_det in past_frame_dets:
                        if calculate_iou(current_det[:4], past_det[:4]) > 0.3:
                            has_overlap = True
                            break
                    if has_overlap:
                        overlap_count += 1
                
                # Check if seen in at least 2 frames (anti-noise)
                if overlap_count >= 2:
                    confirmed_detections.append(current_det)

        is_pothole_detected = len(confirmed_detections) > 0

        # Draw UI boxes & warning displays
        if is_pothole_detected:
            # 1. Overlay semi-transparent fill
            overlay = frame.copy()
            for d in confirmed_detections:
                x1, y1, x2, y2, _ = d
                cv2.rectangle(overlay, (x1, y1), (x2, y2), BOX_COLOR, -1)
            
            alpha = 0.25
            cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

            # 2. Draw outline bounding boxes and tags
            for d in confirmed_detections:
                x1, y1, x2, y2, conf = d
                cv2.rectangle(frame, (x1, y1), (x2, y2), BOX_COLOR, 3)
                
                # Format label with percentage
                label = f"Pothole: {int(conf * 100)}%"
                (t_w, t_h), _ = cv2.getTextSize(label, FONT, 0.6, 2)
                cv2.rectangle(frame, (x1, y1 - t_h - 12), (x1 + t_w + 10, y1), BOX_COLOR, -1)
                cv2.putText(frame, label, (x1 + 5, y1 - 8), FONT, 0.6, TEXT_COLOR, 2)

            # 3. Create warning HUD panel at the top
            banner_h = 50
            cv2.rectangle(frame, (0, 0), (640, banner_h), WARNING_BG, -1)
            cv2.putText(frame, "WARNING: POTHOLE DETECTED", (125, 33), FONT, 0.75, WARNING_TEXT, 3)

        # Notify Arduino NodeMCU over Serial
        pothole_status = 1 if is_pothole_detected else 0
        if ENABLE_ARDUINO and arduino is not None and arduino.is_open:
            if pothole_status == 1 and arduino_last_state == 0:
                try:
                    arduino.write(b'P')
                    print("[SERIAL] Alert code 'P' dispatched.")
                except Exception as e:
                    print(f"[SERIAL] Error writing data: {e}")
        arduino_last_state = pothole_status

        # ThingSpeak upload triggers
        if ENABLE_THINGSPEAK:
            current_time = time.time()
            if current_time - last_thingspeak_time >= THINGSPEAK_DELAY:
                if pothole_status != last_sent_status:
                    send_to_thingspeak(pothole_status)
                    last_thingspeak_time = current_time
                    last_sent_status = pothole_status

        # Calculate Frame Rate (FPS)
        current_time = time.time()
        fps = 1 / (current_time - prev_time) if (current_time - prev_time) > 0 else 0
        prev_time = current_time
        
        # Display FPS text
        fps_y_position = 90 if is_pothole_detected else 40
        cv2.putText(frame, f"FPS: {int(fps)}", (20, fps_y_position), FONT, 0.7, (0, 255, 255), 2)

        # Display output feed
        cv2.imshow("Driver Dashboard - Pothole Detection", frame)

        # Detect termination
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Release resources
    cap.release()
    if arduino is not None:
        arduino.close()
    cv2.destroyAllWindows()
    print("[SYSTEM] Application closed successfully.")

if __name__ == "__main__":
    main()
