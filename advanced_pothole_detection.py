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
# Path to your trained model
MODEL_PATH = "pothole_model.pt" 

# Arduino Settings
ARDUINO_PORT = "COM5"
ARDUINO_BAUDRATE = 115200

# ThingSpeak Settings
THINGSPEAK_API_KEY = "T077JOLPB4ZR7HX3"  # Replace with actual API key
THINGSPEAK_URL = "https://api.thingspeak.com/update"
THINGSPEAK_DELAY = 15  # Delay between requests in seconds
last_thingspeak_time = 0
last_sent_status = -1

# Inference settings
CONFIDENCE_THRESHOLD = 0.45         # Lower base confidence for higher recall
IOU_THRESHOLD = 0.40                # Non-Max Suppression threshold
MIN_BOX_DIM = 40                    # Allow slightly smaller boxes (width > 40 and height > 40)

# Visualization settings
BOX_COLOR = (0, 0, 255)      # RED for potholes
TEXT_COLOR = (255, 255, 255) # White text
FONT = cv2.FONT_HERSHEY_SIMPLEX
THICKNESS = 3                # Thick RED bounding box

# Stability settings (Anti-Flicker)
FRAME_WINDOW = 3             # Number of consecutive frames required
detection_history = []       # Stores detections from previous frames

def preprocess_frame(frame):
    """
    Applies CLAHE, brightness adjustment, and noise reduction for wet/rain conditions.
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
    Sends data to ThingSpeak in a separate thread to prevent video lag.
    """
    def _send():
        try:
            if "?" in THINGSPEAK_URL:
                url = f"{THINGSPEAK_URL}&field2={pothole_detected}"
            else:
                url = f"{THINGSPEAK_URL}?api_key={THINGSPEAK_API_KEY}&field2={pothole_detected}"
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                print(f"[ThingSpeak] Successfully sent field2={pothole_detected}")
            else:
                print(f"[ThingSpeak] Failed to send. Status code: {response.status_code}")
        except Exception as e:
            print(f"[ThingSpeak] Error sending data: {e}")
            
    thread = threading.Thread(target=_send)
    thread.daemon = True
    thread.start()

def connect_to_camera():
    """
    Connects to the first available USB camera (preferring Iriun external camera).
    """
    print("Searching for USB cameras...")
    
    # Scan camera indexes (0-5) to find Iriun
    # Prefer external camera over laptop webcam by checking 1-5 first, then 0.
    for i in [1, 2, 3, 4, 5, 0]:
        cap = cv2.VideoCapture(i)
        
        if cap.isOpened():
            # Camera stability settings to reduce lag and always read latest frame
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            ret, _ = cap.read()
            if ret:
                print(f"Using USB camera at index {i}")
                return cap, f"USB_{i}"
            cap.release()
            
    return None, None

def calculate_iou(box1, box2):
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
    
    iou = intersection_area / float(box1_area + box2_area - intersection_area)
    return iou

def main():
    global last_thingspeak_time
    print(f"Loading model: {MODEL_PATH}...")
    try:
        model = YOLO(MODEL_PATH)
    except Exception as e:
        print(f"Error loading model: {e}")
        print("Ensure 'pothole_model.pt' exists in the directory.")
        return

    print("Initializing...")
    
    # Initialize Arduino
    arduino = None
    try:
        arduino = serial.Serial(ARDUINO_PORT, ARDUINO_BAUDRATE, timeout=1)
        time.sleep(2)
        print(f"Connected to Arduino on {ARDUINO_PORT}")
    except Exception as e:
        print("Arduino not connected")
        
    cap, current_url = connect_to_camera()
    
    if not cap:
        print("!!! Could not connect to any camera. Please check your IP and USB connections.")
        return

    prev_time = 0
    arduino_last_state = 0

    print("Detection started! Press 'q' to exit.")
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("\nConnection lost. Attempting to reconnect...")
            cap.release()
            
            reconnect_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(reconnect_frame, "Reconnecting...", (100, 240), FONT, 1, (0, 0, 255), 2)
            cv2.imshow("Advanced Pothole Detection", reconnect_frame)
            cv2.waitKey(1)

            time.sleep(2)
            cap, _ = connect_to_camera()
            if not cap:
                print("Reconnection failed. Will keep trying...")
                continue
            continue

        h, w = frame.shape[:2]
        new_w = 640
        new_h = int(h * (new_w / w))
        frame = cv2.resize(frame, (new_w, new_h))

        processed_frame = preprocess_frame(frame)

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
                
                # Filtering: Width > 60 AND Height > 60
                if width <= MIN_BOX_DIM or height <= MIN_BOX_DIM:
                    continue

                conf = float(box.conf[0])
                current_detections.append((x1, y1, x2, y2, conf))

        # --- Stability Logic (Anti-Flicker) ---
        global detection_history
        detection_history.append(current_detections)
        if len(detection_history) > FRAME_WINDOW:
            detection_history.pop(0)

        confirmed_detections = []
        # Multi-frame confirmation: 2 out of 3 frames
        if len(detection_history) > 0:
            for current_det in current_detections:
                overlap_count = 1  # Found in current frame
                for past_frame_dets in detection_history[:-1]:
                    has_overlap = False
                    for past_det in past_frame_dets:
                        if calculate_iou(current_det[:4], past_det[:4]) > 0.3:
                            has_overlap = True
                            break
                    if has_overlap:
                        overlap_count += 1
                
                # Confirm if seen in at least 2 frames (current + 1 past)
                if overlap_count >= 2:
                    confirmed_detections.append(current_det)

        is_pothole_detected = False
        
        if confirmed_detections:
            overlay = frame.copy()
            for d in confirmed_detections:
                x1, y1, x2, y2, conf = d
                # Semi-transparent red overlay on detected area
                cv2.rectangle(overlay, (x1, y1), (x2, y2), BOX_COLOR, -1)
                
            alpha = 0.3
            cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
            
            for d in confirmed_detections:
                is_pothole_detected = True
                x1, y1, x2, y2, conf = d
                
                # Draw thick RED bounding box (OUTLINE)
                cv2.rectangle(frame, (x1, y1), (x2, y2), BOX_COLOR, THICKNESS)
                
                # Label with background for visibility
                label = f"Pothole ({conf:.2f})"
                (t_w, t_h), _ = cv2.getTextSize(label, FONT, 0.7, 2)
                
                # Filled rectangle behind text
                cv2.rectangle(frame, (x1, y1 - t_h - 15), (x1 + t_w + 10, y1), BOX_COLOR, -1)
                
                # White text on red background
                cv2.putText(frame, label, (x1 + 5, y1 - 10), FONT, 0.7, TEXT_COLOR, 2)

        # --- Arduino Integration ---
        pothole_status = 1 if is_pothole_detected else 0
        if pothole_status == 1 and arduino_last_state == 0:
            if arduino is not None and arduino.is_open:
                try:
                    arduino.write(b'P')
                    print("[Arduino] Sent 'P' (Pothole Detected)")
                except Exception as e:
                    print(f"[Arduino] Error sending signal: {e}")
        arduino_last_state = pothole_status

        # --- ThingSpeak Integration ---
        global last_thingspeak_time, last_sent_status
        current_time = time.time()
        
        # Only evaluate sending if 15 seconds have passed
        if current_time - last_thingspeak_time >= THINGSPEAK_DELAY:
            pothole_status = 1 if is_pothole_detected else 0
            
            # Avoid sending duplicate data repeatedly
            if pothole_status != last_sent_status:
                send_to_thingspeak(pothole_status)
                last_thingspeak_time = current_time
                last_sent_status = pothole_status

        fps = 1 / (current_time - prev_time) if (current_time - prev_time) > 0 else 0
        prev_time = current_time
        cv2.putText(frame, f"FPS: {int(fps)}", (20, 50), FONT, 1, (0, 255, 255), 2)

        cv2.imshow("Advanced Pothole Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
