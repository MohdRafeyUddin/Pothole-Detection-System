# Computer Vision Pothole Detection Module

This sub-module contains the Python code and machine learning models for detecting potholes in real-time using a USB/external camera feed and the Ultralytics YOLO architecture.

## Folder Contents
- `pothole_detection.py`: Main execution script featuring frame preprocessing, inference, anti-flicker filters, and alert logic.
- `requirements.txt`: List of Python libraries required to execute the module.
- `models/pothole_model.pt`: Pre-trained YOLO model weights tuned specifically for pothole detection.
- `test_images/`: Directory to place test photos for validation.

---

## Installation & Setup

### 1. Prerequisites
- Python 3.8 to 3.11 installed. Check version:
  ```bash
  python --version
  ```

### 2. Create a Virtual Environment
Isolating dependencies ensures the system runs without conflicts:
```bash
# Navigate to the computer_vision folder
cd computer_vision

# Create a virtual environment named '.venv'
python -m venv .venv

# Activate the virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate
```

### 3. Install Dependencies
Install all required libraries inside the virtual environment:
```bash
pip install -r requirements.txt
```

---

## Setup & Configuration

### Camera Selection
The script scans indices from `0` to `4` in the `connect_to_camera()` function to identify an active USB camera (such as an external camera or webcam):
- By default, it prioritizes indexes `1, 2, 3, 4` before falling back to index `0` (built-in webcam).
- You can manually override this order in the list inside `connect_to_camera()` (line 89 of `pothole_detection.py`).

### Model Loading
The script dynamically locates the model path relative to its own directory:
- It looks for `models/pothole_model.pt`.
- Ensure your model weights are saved at this exact path.

### IoT Integrations (Optional)
Open `pothole_detection.py` and modify the CONFIGURATION variables at the top of the file:
1. **Arduino Serial Link**: Set `ENABLE_ARDUINO = True` and specify your `ARDUINO_PORT` (e.g. `"COM5"` on Windows or `"/dev/ttyUSB0"` on Linux).
2. **ThingSpeak Logging**: Set `ENABLE_THINGSPEAK = True` and paste your key into `THINGSPEAK_API_KEY`.

---

## Running the Detection Script

Start the script within your activated virtual environment:
```bash
python pothole_detection.py
```

### Keyboard Shortcuts
- Press **`q`** while focusing on the video window to terminate the script and release resources.
