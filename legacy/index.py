import cv2
import numpy as np
import time
import serial
from ultralytics import YOLO

# ==========================================
# --- CONFIGURATION SETTINGS ---
# ==========================================
MODEL_PATH = "pothole_model.pt" 

# Arduino Settings
ARDUINO_PORT = "COM5"
ARDUINO_BAUDRATE = 115200

# Inference settings
CONFIDENCE_THRESHOLD = 0.45 
IOU_THRESHOLD = 0.45        
MIN_BOX_DIM = 40            

# Visualization settings
BOX_COLOR = (0, 0, 255)      # RED for potholes
TEXT_COLOR = (255, 255, 255) # White text
FONT = cv2.FONT_HERSHEY_SIMPLEX
THICKNESS = 3

# Stability settings
FRAME_WINDOW = 3             
detection_history = []       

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
    
    return intersection_area / float(box1_area + box2_area - intersection_area)       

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

def main():
    print(f"Loading YOLO model: {MODEL_PATH}...")
    try:
        model = YOLO(MODEL_PATH)
    except Exception as e:
        print(f"Error loading model: {e}")
        return

    print("Initializing Camera Connection...")
    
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
        print("Could not connect to any camera. Please check your connections.")
        return

    arduino_last_state = 0
    print("Detection started! Press 'q' to exit.")
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("\nConnection lost. Attempting to reconnect...")
            cap.release()
            
            reconnect_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(reconnect_frame, "Reconnecting to camera...", (100, 240), FONT, 1, (0, 0, 255), 2)
            cv2.imshow("Pothole Detection", reconnect_frame)
            cv2.waitKey(1)
            
            time.sleep(2)
            cap, current_url = connect_to_camera()
            if not cap:
                print("Reconnection failed. Will keep trying...")
                continue 
            else:
                continue

        h, w = frame.shape[:2]
        new_w = 640
        new_h = int(h * (new_w / w))
        frame = cv2.resize(frame, (new_w, new_h))

        results = model.predict(
            source=frame, 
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
                
                if width <= MIN_BOX_DIM or height <= MIN_BOX_DIM:
                    continue

                conf = float(box.conf[0])
                current_detections.append((x1, y1, x2, y2, conf))

        global detection_history
        detection_history.append(current_detections)
        if len(detection_history) > FRAME_WINDOW:
            detection_history.pop(0)

        confirmed_detections = []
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

        if confirmed_detections:
            # First, draw the semi-transparent overlay
            if confirmed_detections:
                overlay = frame.copy()
                for d in confirmed_detections:
                    x1, y1, x2, y2, conf = d
                    cv2.rectangle(overlay, (x1, y1), (x2, y2), BOX_COLOR, -1)
                
                alpha = 0.3
                cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
            
            # Then draw the thick outline and text on the blended frame
            for d in confirmed_detections:
                x1, y1, x2, y2, conf = d
                
                # Draw thick RED bounding box (OUTLINE)
                cv2.rectangle(frame, (x1, y1), (x2, y2), BOX_COLOR, THICKNESS)
                
                label = f"Pothole ({conf:.2f})"
                (t_w, t_h), _ = cv2.getTextSize(label, FONT, 0.7, 2)
                
                # Filled rectangle behind text
                cv2.rectangle(frame, (x1, y1 - t_h - 15), (x1 + t_w + 10, y1), BOX_COLOR, -1)
                
                # White text on red background
                cv2.putText(frame, label, (x1 + 5, y1 - 10), FONT, 0.7, TEXT_COLOR, 2)

        # --- Arduino Integration ---
        is_pothole_detected = len(confirmed_detections) > 0
        pothole_status = 1 if is_pothole_detected else 0
        if pothole_status == 1 and arduino_last_state == 0:
            if arduino is not None and arduino.is_open:
                try:
                    arduino.write(b'P')
                    print("[Arduino] Sent 'P' (Pothole Detected)")
                except Exception as e:
                    print(f"[Arduino] Error sending signal: {e}")
        arduino_last_state = pothole_status

        cv2.imshow("Pothole Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    if cap:
        cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
