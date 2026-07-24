import os
import sys
import time
import json
import csv
import threading
from datetime import datetime
from collections import deque

# Import modules and handle missing libraries gracefully
try:
    import cv2
except ImportError:
    print("ERROR: OpenCV 'cv2' library is missing. Install using: pip install opencv-python")
    sys.exit(1)

try:
    import numpy as np
except ImportError:
    print("ERROR: 'numpy' library is missing. Install using: pip install numpy")
    sys.exit(1)

# PySerial fallback for Simulation Mode
SERIAL_SUPPORT = True
try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("WARNING: 'pyserial' library is missing. Serial communication will run in simulation mode.")
    print("To enable hardware communication, run: pip install pyserial")
    SERIAL_SUPPORT = False

# Flask fallback for Web Dashboard
FLASK_SUPPORT = True
try:
    from flask import Flask, render_code_resource, Response, jsonify, render_template_string
except ImportError:
    print("WARNING: 'Flask' library is missing. Web dashboard will be disabled.")
    print("To enable the web dashboard, run: pip install flask")
    FLASK_SUPPORT = False

# Text-to-Speech fallback
TTS_SUPPORT = True
try:
    import pyttsx3
except ImportError:
    print("WARNING: 'pyttsx3' library is missing. Voice notifications will be disabled.")
    print("To enable voice alerts, run: pip install pyttsx3")
    TTS_SUPPORT = False

# Telegram API fallback
TELEGRAM_SUPPORT = True
import requests

# TensorFlow Lite fallback
try:
    import tensorflow as tf
    TFLITE_LOADER = tf.lite.Interpreter
except ImportError:
    try:
        import tflite_runtime.interpreter as tflite
        TFLITE_LOADER = tflite.Interpreter
    except ImportError:
        print("ERROR: TensorFlow or tflite_runtime is missing. Install using: pip install tensorflow")
        sys.exit(1)

# Automatic schematic generator import
try:
    from diagram_generator import generate_schematic
except ImportError:
    generate_schematic = None


# ==========================================
# CONFIGURATION & GLOBAL STATE
# ==========================================

CONFIG = {
    "model_path": None,
    "class_names": ["Black Rot", "ESCA", "Healthy", "Leaf Blight"],
    "confidence_threshold": 0.60,
    "debounce_frames": 5,
    "serial_port": "COM3", # Default port, will auto-detect if possible
    "baud_rate": 115200,
    "telegram_token": "",
    "telegram_chat_id": "",
    "enable_tts": True,
    "enable_telegram": False
}

# Global state dictionary
state = {
    "current_frame": None,
    "predictions_queue": deque(maxlen=CONFIG["debounce_frames"]),
    "current_class": "STANDBY",
    "current_confidence": 0.0,
    "stable_class": "STANDBY",
    "stable_confidence": 0.0,
    "last_sent_class": "STANDBY",
    "relay_states": [0, 0, 0, 0], # R1, R2, R3, R4
    "system_mode": "AI (Simulation)",
    "serial_connection": None,
    "telemetry_log": [],
    "camera_active": True,
    "last_telemetry_time": 0
}

# Ensure directories exist
os.makedirs("aiot_system", exist_ok=True)

# Generate schematic if it doesn't exist
if generate_schematic and not os.path.exists("aiot_system/schematic.png"):
    try:
        print("Auto-generating schematic diagram...")
        generate_schematic()
    except Exception as e:
        print(f"Warning: Failed to generate schematic: {e}")

# Resolve TFLite Model Path
possible_paths = [
    os.path.join(os.path.dirname(__file__), "exports", "best_data_model.tflite"),
    os.path.join(os.path.dirname(__file__), "..", "exports", "best_data_model.tflite"),
    "exports/best_data_model.tflite",
    "../exports/best_data_model.tflite",
    "best_data_model.tflite"
]

for path in possible_paths:
    if os.path.exists(path):
        CONFIG["model_path"] = path
        break

if not CONFIG["model_path"]:
    print("ERROR: 'best_data_model.tflite' model file not found in exports directory!")
    sys.exit(1)

print(f"Using TFLite model: {CONFIG['model_path']}")

# Load TFLite Model
interpreter = TFLITE_LOADER(model_path=CONFIG["model_path"])
interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
input_shape = input_details[0]["shape"] # [1, 224, 224, 3]

# Create empty history log CSV if it doesn't exist
HISTORY_FILE = "aiot_system/detection_history.csv"
if not os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Class Name", "Confidence", "Action Taken", "System Mode"])


# ==========================================
# TEXT-TO-SPEECH ALERT THREAD
# ==========================================

def speak_alert(text):
    if not CONFIG["enable_tts"] or not TTS_SUPPORT:
        return
    def tts_worker():
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 150) # Moderate speed
            engine.say(text)
            engine.runAndWait()
        except Exception as ex:
            print(f"TTS Error: {ex}")
    threading.Thread(target=tts_worker, daemon=True).start()


# ==========================================
# TELEGRAM NOTIFICATIONS
# ==========================================

def send_telegram_alert(class_name, confidence):
    if not CONFIG["enable_telegram"] or not TELEGRAM_SUPPORT:
        return
    if not CONFIG["telegram_token"] or not CONFIG["telegram_chat_id"]:
        return
    
    def telegram_worker():
        msg = (
            f"🚨 *WARNING: GRAPEVINE DISEASE DETECTED* 🚨\n\n"
            f"Disease: *{class_name}*\n"
            f"Confidence: *{confidence * 100.0:.1f}%*\n"
            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Action: Activating specific fungicide sprayer."
        )
        url = f"https://api.telegram.org/bot{CONFIG['telegram_token']}/sendMessage"
        payload = {
            "chat_id": CONFIG["telegram_chat_id"],
            "text": msg,
            "parse_mode": "Markdown"
        }
        try:
            requests.post(url, json=payload, timeout=5)
        except Exception as ex:
            print(f"Telegram Notification Error: {ex}")
            
    threading.Thread(target=telegram_worker, daemon=True).start()


# ==========================================
# SERIAL HARDWARE INTERACTION
# ==========================================

def init_serial():
    global state
    if not SERIAL_SUPPORT:
        state["system_mode"] = "AI (Simulation Mode)"
        return
        
    ports = list(serial.tools.list_ports.comports())
    available_ports = [p.device for p in ports]
    
    # Auto-detect ports on Windows
    port_to_open = CONFIG["serial_port"]
    if port_to_open not in available_ports and len(available_ports) > 0:
        port_to_open = available_ports[0]
        CONFIG["serial_port"] = port_to_open
        
    print(f"Attempting to open Serial Port: {port_to_open}...")
    try:
        ser = serial.Serial(port_to_open, CONFIG["baud_rate"], timeout=1)
        time.sleep(2) # Wait for NodeMCU reset
        state["serial_connection"] = ser
        state["system_mode"] = f"AI (Hardware Connected: {port_to_open})"
        print(f"Serial port {port_to_open} successfully opened!")
        
        # Start Serial Reader Thread
        threading.Thread(target=serial_reader_thread, daemon=True).start()
    except Exception as ex:
        state["system_mode"] = "AI (Simulation Mode - Hardware Offline)"
        print(f"WARNING: Serial Port {port_to_open} could not be opened: {ex}")
        print("Running in simulation mode. Connect NodeMCU and restart to control physical relay.")

def serial_reader_thread():
    global state
    ser = state["serial_connection"]
    while ser and ser.is_open:
        try:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8').strip()
                if line.startswith("{") and line.endswith("}"):
                    # Parse JSON telemetry sent by Arduino
                    data = json.loads(line)
                    state["relay_states"] = data.get("relays", state["relay_states"])
                    state["system_mode"] = "AI Mode" if data.get("mode") == "AI" else "Manual Override (NodeMCU)"
                    state["last_telemetry_time"] = time.time()
        except Exception as e:
            print(f"Serial read error: {e}")
            break

def send_serial_cmd(cmd_char, class_name, confidence):
    global state
    ser = state["serial_connection"]
    
    # In Simulation Mode, update the simulated relay states immediately
    if not ser or not ser.is_open:
        if cmd_char == '0':
            state["relay_states"] = [1, 0, 0, 0]
        elif cmd_char == '1':
            state["relay_states"] = [0, 1, 0, 0]
        elif cmd_char == '2':
            state["relay_states"] = [0, 0, 1, 0]
        elif cmd_char == '3':
            state["relay_states"] = [0, 0, 0, 1]
        else:
            state["relay_states"] = [0, 0, 0, 0]
        return
        
    try:
        # Expected format: CMD_CHAR;CLASS_NAME;CONFIDENCE\n
        msg = f"{cmd_char};{class_name};{confidence:.2f}\n"
        ser.write(msg.encode('utf-8'))
        ser.flush()
    except Exception as e:
        print(f"Serial write error: {e}")
        state["system_mode"] = "AI (Simulation Mode - Hardware Offline)"
        state["serial_connection"] = None


# ==========================================
# DEBOUNCE LOGIC & LOG HISTORY
# ==========================================

def log_detection(class_name, confidence):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    action_map = {
        "Black Rot": "Activated Relay 1: Fungicide A Sprayer",
        "ESCA": "Activated Relay 2: Fungicide B Sprayer",
        "Healthy": "Activated Relay 3: Green LED Indicator & Irrigation",
        "Leaf Blight": "Activated Relay 4: Fungicide C Sprayer",
        "STANDBY": "Deactivated all relays (Standby)"
    }
    action = action_map.get(class_name, "Standby")
    
    # Save to local CSV
    try:
        with open(HISTORY_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, class_name, f"{confidence * 100.0:.1f}%", action, state["system_mode"]])
    except Exception as ex:
        print(f"Failed to write history log: {ex}")
        
    # Append to recent state logs (limit to 50 items for dashboard)
    state["telemetry_log"].insert(0, {
        "time": timestamp,
        "class": class_name,
        "confidence": f"{confidence * 100.0:.1f}%",
        "action": action,
        "mode": state["system_mode"]
    })
    state["telemetry_log"] = state["telemetry_log"][:50]


def process_predictions():
    global state
    if len(state["predictions_queue"]) < CONFIG["debounce_frames"]:
        return

    # Find the most frequent prediction in our window
    prediction_list = list(state["predictions_queue"])
    class_counts = {}
    total_confidences = {}
    
    for c_name, conf in prediction_list:
        class_counts[c_name] = class_counts.get(c_name, 0) + 1
        total_confidences[c_name] = total_confidences.get(c_name, 0.0) + conf
        
    most_frequent_class = max(class_counts, key=class_counts.get)
    freq = class_counts[most_frequent_class]
    avg_conf = total_confidences[most_frequent_class] / freq
    
    # Apply threshold and frequency rules
    # If the class is detected in at least 4 out of 5 frames, and confidence is > 0.60
    if freq >= 4 and avg_conf >= CONFIG["confidence_threshold"]:
        state["stable_class"] = most_frequent_class
        state["stable_confidence"] = avg_conf
    else:
        # Switch to standby if no consistent detection
        state["stable_class"] = "STANDBY"
        state["stable_confidence"] = 0.0

    # State Change Detection
    if state["stable_class"] != state["last_sent_class"]:
        current = state["stable_class"]
        conf = state["stable_confidence"]
        
        # 1. Update Serial Controller
        char_map = {"Black Rot": '0', "ESCA": '1', "Healthy": '2', "Leaf Blight": '3', "STANDBY": 'S'}
        cmd_char = char_map.get(current, 'S')
        send_serial_cmd(cmd_char, current, conf)
        
        # 2. Text-to-Speech Warning
        if current == "Healthy":
            speak_alert("Grapevine leaf is healthy.")
        elif current == "STANDBY":
            pass # Stay quiet on standby
        else:
            speak_alert(f"Warning. {current} disease detected. Activating treatment system.")
            
        # 3. Telegram Notification
        if current != "Healthy" and current != "STANDBY":
            send_telegram_alert(current, conf)
            
        # 4. Log to database/CSV
        log_detection(current, conf)
        
        state["last_sent_class"] = current


# ==========================================
# WEBCAM CAPTURE & MODEL INFERENCE
# ==========================================

def run_inference_on_frame(frame):
    global state
    
    # 1. Image preprocessing
    resized = cv2.resize(frame, (224, 224))
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    
    # MobileNetV2 normalisation: (image / 127.5) - 1.0
    input_data = (rgb.astype(np.float32) / 127.5) - 1.0
    input_data = np.expand_dims(input_data, axis=0)
    
    # 2. Invoke interpreter
    interpreter.set_tensor(input_details[0]["index"], input_data)
    interpreter.invoke()
    output_data = interpreter.get_tensor(output_details[0]["index"])[0]
    
    # 3. Postprocess outputs
    class_idx = np.argmax(output_data)
    confidence = float(output_data[class_idx])
    predicted_class = CONFIG["class_names"][class_idx]
    
    # Filter predictions by confidence threshold
    if confidence >= CONFIG["confidence_threshold"]:
        state["current_class"] = predicted_class
        state["current_confidence"] = confidence
        state["predictions_queue"].append((predicted_class, confidence))
    else:
        state["current_class"] = "None (Low Confidence)"
        state["current_confidence"] = confidence
        state["predictions_queue"].append(("STANDBY", 0.0))
        
    # Process queue with debounce logic
    process_predictions()


def camera_loop():
    global state
    print("Starting webcam capture loop...")
    cap = cv2.VideoCapture(0)
    
    # Set camera resolution to lower values to optimize performance/FPS (640x480 is ideal)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    if not cap.isOpened():
        print("ERROR: Could not open webcam source. Verify if it's connected or in use.")
        state["camera_active"] = False
        return
        
    while state["camera_active"]:
        ret, frame = cap.read()
        if not ret:
            print("WARNING: Dropped frame from camera source.")
            time.sleep(0.03)
            continue
            
        # Run deep learning model prediction
        run_inference_on_frame(frame)
        
        # Draw overlay HUD onto frame for webcam preview & live stream
        annotated_frame = frame.copy()
        
        # Glassmorphic overlay color box
        overlay_color = (30, 30, 30) # Dark gray
        hud_h, hud_w = 120, 640
        cv2.rectangle(annotated_frame, (0, 0), (hud_w, hud_h), overlay_color, -1)
        
        # Display model stats
        cv2.putText(annotated_frame, "SMART FARMING - GRAPEVINE MONITORING", (15, 25), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        status_text = f"Stable Output: {state['stable_class']} ({state['stable_confidence']*100.0:.1f}%)"
        color = (144, 238, 144) if state['stable_class'] == "Healthy" else (0, 165, 255) # light green vs orange
        if state['stable_class'] == "STANDBY":
            color = (128, 128, 128) # gray
            status_text = "Stable Output: STANDBY (No Disease)"
            
        cv2.putText(annotated_frame, status_text, (15, 55), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
                    
        # Display Relay Active States in HUD
        relays_txt = f"Relays -> R1 (Rot): {state['relay_states'][0]} | R2 (ESCA): {state['relay_states'][1]} | R3 (Heal): {state['relay_states'][2]} | R4 (Blig): {state['relay_states'][3]}"
        cv2.putText(annotated_frame, relays_txt, (15, 85), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
        # Overlay frame to global state
        state["current_frame"] = annotated_frame
        
        # Slow down frame retrieval to match inference speed and avoid high CPU usage
        time.sleep(0.03) # ~30 FPS limit
        
    cap.release()
    cv2.destroyAllWindows()


# ==========================================
# FLASK WEB DASHBOARD & LIVE STREAM
# ==========================================

if FLASK_SUPPORT:
    app = Flask(__name__)
    
    # HTML Dashboard template as a string
    DASHBOARD_HTML = """
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Smart Grapevine AIoT Monitoring Dashboard</title>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
        <style>
            :root {
                --bg-color: #0B0F19;
                --card-bg: rgba(22, 28, 45, 0.7);
                --card-border: rgba(56, 189, 248, 0.2);
                --text-color: #F8FAFC;
                --text-muted: #94A3B8;
                --primary: #38BDF8;
                --success: #10B981;
                --warning: #F59E0B;
                --danger: #EF4444;
            }
            
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }
            
            body {
                font-family: 'Outfit', sans-serif;
                background-color: var(--bg-color);
                color: var(--text-color);
                padding: 20px;
                background-image: radial-gradient(circle at 10% 20%, rgba(30, 41, 59, 0.3) 0%, transparent 60%);
                min-height: 100vh;
            }
            
            header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 30px;
                border-bottom: 1px solid rgba(148, 163, 184, 0.1);
                padding-bottom: 15px;
            }
            
            h1 {
                font-size: 28px;
                font-weight: 700;
                background: linear-gradient(135deg, #38BDF8 0%, #A855F7 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            
            .sys-mode {
                font-size: 14px;
                padding: 6px 12px;
                border-radius: 20px;
                background-color: rgba(56, 189, 248, 0.15);
                border: 1px solid var(--primary);
                color: var(--primary);
                font-weight: 600;
            }
            
            .grid-container {
                display: grid;
                grid-template-columns: 1.5fr 1fr;
                gap: 20px;
                margin-bottom: 20px;
            }
            
            @media (max-width: 968px) {
                .grid-container {
                    grid-template-columns: 1fr;
                }
            }
            
            .card {
                background: var(--card-bg);
                border: 1px solid var(--card-border);
                border-radius: 16px;
                padding: 20px;
                backdrop-filter: blur(12px);
                box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
            }
            
            .card-title {
                font-size: 18px;
                font-weight: 600;
                margin-bottom: 15px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            
            .stream-container {
                display: flex;
                justify-content: center;
                align-items: center;
                background: #000;
                border-radius: 12px;
                overflow: hidden;
                aspect-ratio: 4/3;
                border: 1px solid rgba(148, 163, 184, 0.1);
            }
            
            .stream-container img {
                width: 100%;
                height: 100%;
                object-fit: cover;
            }
            
            .status-panel {
                display: flex;
                flex-direction: column;
                gap: 20px;
            }
            
            .stat-box {
                display: flex;
                flex-direction: column;
                gap: 5px;
                padding: 15px;
                background: rgba(30, 41, 59, 0.4);
                border-radius: 12px;
                border: 1px solid rgba(148, 163, 184, 0.05);
            }
            
            .stat-value {
                font-size: 24px;
                font-weight: 700;
            }
            
            .relay-grid {
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 15px;
            }
            
            .relay-indicator {
                display: flex;
                align-items: center;
                gap: 12px;
                padding: 12px;
                background: rgba(30, 41, 59, 0.4);
                border-radius: 12px;
                border: 1px solid rgba(148, 163, 184, 0.05);
            }
            
            .relay-led {
                width: 16px;
                height: 16px;
                border-radius: 50%;
                background: #475569;
                box-shadow: 0 0 0px #475569;
                transition: all 0.3s ease;
            }
            
            .relay-led.on {
                background: var(--success);
                box-shadow: 0 0 10px var(--success), 0 0 20px var(--success);
            }
            
            .relay-label {
                font-size: 13px;
                font-weight: 600;
            }
            
            .relay-desc {
                font-size: 11px;
                color: var(--text-muted);
            }
            
            .history-card {
                margin-top: 20px;
            }
            
            table {
                width: 100%;
                border-collapse: collapse;
                text-align: left;
                font-size: 14px;
            }
            
            th, td {
                padding: 12px;
                border-bottom: 1px solid rgba(148, 163, 184, 0.1);
            }
            
            th {
                color: var(--text-muted);
                font-weight: 600;
            }
            
            tr:hover {
                background: rgba(30, 41, 59, 0.2);
            }
            
            .badge {
                padding: 4px 8px;
                border-radius: 6px;
                font-size: 11px;
                font-weight: 700;
                text-transform: uppercase;
            }
            
            .badge-danger { background-color: rgba(239, 68, 68, 0.15); color: var(--danger); }
            .badge-warning { background-color: rgba(245, 158, 11, 0.15); color: var(--warning); }
            .badge-success { background-color: rgba(16, 185, 129, 0.15); color: var(--success); }
            .badge-secondary { background-color: rgba(148, 163, 184, 0.15); color: var(--text-muted); }
            
            /* Manual Trigger Section */
            .manual-control-section {
                display: flex;
                gap: 10px;
                margin-top: 15px;
            }
            
            .control-btn {
                flex: 1;
                padding: 8px 12px;
                background: rgba(56, 189, 248, 0.1);
                border: 1px solid rgba(56, 189, 248, 0.3);
                border-radius: 8px;
                color: var(--primary);
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s ease;
                font-size: 12px;
            }
            
            .control-btn:hover {
                background: var(--primary);
                color: var(--bg-color);
            }
        </style>
    </head>
    <body>
        <header>
            <div>
                <h1>SMART GRAPEVINE MONITOR</h1>
                <p style="color: var(--text-muted); font-size: 13px; margin-top: 3px;">Sistem Pengendali Actuator Berbasis AIoT - CNN MobileNetV2</p>
            </div>
            <div id="sys-mode" class="sys-mode">Connecting...</div>
        </header>
        
        <div class="grid-container">
            <!-- Left: Camera Stream -->
            <div class="card">
                <div class="card-title">Live Video Feed Stream <span class="badge badge-success">Active</span></div>
                <div class="stream-container">
                    <img src="/video_feed" alt="Video Stream">
                </div>
            </div>
            
            <!-- Right: Live AI Stats & Relays -->
            <div class="status-panel">
                <div class="card">
                    <div class="card-title">Hasil Prediksi AI (Stable)</div>
                    <div class="stat-box" style="margin-bottom: 15px;">
                        <span style="color: var(--text-muted); font-size: 12px;">Kelas Deteksi</span>
                        <span id="detected-class" class="stat-value">STANDBY</span>
                    </div>
                    <div class="stat-box">
                        <span style="color: var(--text-muted); font-size: 12px;">Kepercayaan (Confidence)</span>
                        <span id="detected-conf" class="stat-value">0.0%</span>
                    </div>
                </div>
                
                <div class="card">
                    <div class="card-title">Status Relay & Otot Mekanis</div>
                    <div class="relay-grid">
                        <div class="relay-indicator">
                            <div id="led-r1" class="relay-led"></div>
                            <div>
                                <div class="relay-label">RELAY 1</div>
                                <div class="relay-desc">Katup Fungisida A (Rot)</div>
                            </div>
                        </div>
                        <div class="relay-indicator">
                            <div id="led-r2" class="relay-led"></div>
                            <div>
                                <div class="relay-label">RELAY 2</div>
                                <div class="relay-desc">Katup Fungisida B (ESCA)</div>
                            </div>
                        </div>
                        <div class="relay-indicator">
                            <div id="led-r3" class="relay-led"></div>
                            <div>
                                <div class="relay-label">RELAY 3</div>
                                <div class="relay-desc">Katup Pengairan (Sehat)</div>
                            </div>
                        </div>
                        <div class="relay-indicator">
                            <div id="led-r4" class="relay-led"></div>
                            <div>
                                <div class="relay-label">RELAY 4</div>
                                <div class="relay-desc">Katup Fungisida C (Blight)</div>
                            </div>
                        </div>
                    </div>
                    
                    <div style="margin-top: 15px; border-top: 1px solid rgba(148, 163, 184, 0.1); padding-top: 10px;">
                        <span style="color: var(--text-muted); font-size: 12px; font-weight: 600;">Manual Override Uji Coba (Kirim Perintah Serial):</span>
                        <div class="manual-control-section">
                            <button onclick="sendControl('0')" class="control-btn">Fungisida A</button>
                            <button onclick="sendControl('1')" class="control-btn">Fungisida B</button>
                            <button onclick="sendControl('2')" class="control-btn">Sehat / Air</button>
                            <button onclick="sendControl('3')" class="control-btn">Fungisida C</button>
                            <button onclick="sendControl('S')" class="control-btn" style="color: var(--danger); border-color: rgba(239, 68, 68, 0.3);">OFF</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Bottom: History logs -->
        <div class="card history-card">
            <div class="card-title">Riwayat Log Deteksi (Detection History)</div>
            <div style="overflow-x: auto; max-height: 250px;">
                <table>
                    <thead>
                        <tr>
                            <th>Waktu (Timestamp)</th>
                            <th>Penyakit Terdeteksi</th>
                            <th>Nilai Akurasi (Conf)</th>
                            <th>Tindakan Sistem</th>
                            <th>Mode Rangkaian</th>
                        </tr>
                    </thead>
                    <tbody id="history-table-body">
                        <!-- Filled by AJAX -->
                    </tbody>
                </table>
            </div>
        </div>
        
        <script>
            function updateDashboard() {
                fetch('/api/status')
                    .then(response => response.json())
                    .then(data => {
                        // Update Mode
                        document.getElementById('sys-mode').textContent = data.system_mode;
                        
                        // Update Class and Confidence
                        const dClass = data.stable_class;
                        const dConf = (data.stable_confidence * 100).toFixed(1) + '%';
                        
                        const classEl = document.getElementById('detected-class');
                        classEl.textContent = dClass;
                        
                        // Color styling based on class
                        if (dClass === 'Healthy') {
                            classEl.style.color = '#10B981';
                        } else if (dClass === 'STANDBY') {
                            classEl.style.color = '#94A3B8';
                        } else {
                            classEl.style.color = '#EF4444';
                        }
                        
                        document.getElementById('detected-conf').textContent = dConf;
                        
                        // Update Relay LEDs
                        const r1 = data.relay_states[0];
                        const r2 = data.relay_states[1];
                        const r3 = data.relay_states[2];
                        const r4 = data.relay_states[3];
                        
                        r1 ? document.getElementById('led-r1').classList.add('on') : document.getElementById('led-r1').classList.remove('on');
                        r2 ? document.getElementById('led-r2').classList.add('on') : document.getElementById('led-r2').classList.remove('on');
                        r3 ? document.getElementById('led-r3').classList.add('on') : document.getElementById('led-r3').classList.remove('on');
                        r4 ? document.getElementById('led-r4').classList.add('on') : document.getElementById('led-r4').classList.remove('on');
                        
                        // Update Table
                        const tbody = document.getElementById('history-table-body');
                        tbody.innerHTML = '';
                        
                        data.logs.forEach(log => {
                            let badgeClass = 'badge-danger';
                            if (log.class === 'Healthy') badgeClass = 'badge-success';
                            if (log.class === 'STANDBY') badgeClass = 'badge-secondary';
                            
                            const row = `
                                <tr>
                                    <td>${log.time}</td>
                                    <td><span class="badge ${badgeClass}">${log.class}</span></td>
                                    <td>${log.confidence}</td>
                                    <td>${log.action}</td>
                                    <td>${log.mode}</td>
                                </tr>
                            `;
                            tbody.innerHTML += row;
                        });
                    });
            }
            
            function sendControl(cmd) {
                fetch('/api/control/' + cmd, { method: 'POST' })
                    .then(response => response.json())
                    .then(result => {
                        console.log('Serial Command Sent:', cmd, result);
                        updateDashboard();
                    });
            }
            
            // Poll data every 500ms for high responsiveness
            setInterval(updateDashboard, 500);
            updateDashboard();
        </script>
    </body>
    </html>
    """

    @app.route('/')
    def index():
        return render_template_string(DASHBOARD_HTML)
        
    def gen_frames():
        while True:
            if state["current_frame"] is not None:
                ret, buffer = cv2.imencode('.jpg', state["current_frame"])
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            time.sleep(0.04) # limit to ~25fps stream
            
    @app.route('/video_feed')
    def video_feed():
        return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')
        
    @app.route('/api/status')
    def api_status():
        return jsonify({
            "system_mode": state["system_mode"],
            "stable_class": state["stable_class"],
            "stable_confidence": state["stable_confidence"],
            "relay_states": state["relay_states"],
            "logs": state["telemetry_log"]
        })
        
    @app.route('/api/control/<cmd>', methods=['POST'])
    def api_control(cmd):
        char_map = {'0': "Black Rot", '1': "ESCA", '2': "Healthy", '3': "Leaf Blight", 'S': "STANDBY"}
        class_name = char_map.get(cmd, "STANDBY")
        send_serial_cmd(cmd, class_name, 1.0)
        
        # Add to logs
        log_detection(class_name, 1.0)
        return jsonify({"status": "success", "command": cmd, "target": class_name})

    def run_flask():
        # Running Flask dashboard at http://localhost:5000
        # Serve quietly in a background thread
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)


# ==========================================
# SYSTEM MAIN ENTRY POINT
# ==========================================

if __name__ == "__main__":
    print("\n" + "="*50)
    print("  SMART GRAPEVINE MONITORING SYSTEM IS BOOTING")
    print("="*50 + "\n")
    
    # 1. Initialize Serial Communication with hardware
    init_serial()
    
    # 2. Start Web Dashboard if Flask is installed
    if FLASK_SUPPORT:
        flask_thread = threading.Thread(target=run_flask, daemon=True)
        flask_thread.start()
        print("Web Dashboard successfully started! Access it at: http://localhost:5000")
    else:
        print("Web Dashboard could not be loaded because Flask is missing.")
        
    # 3. Speak welcoming message
    speak_alert("Welcome. Farm monitoring system is active and scanning grapevine leaves.")
    
    # 4. Start Camera Loop in the main thread
    try:
        camera_loop()
    except KeyboardInterrupt:
        print("\nShutting down AIoT system...")
        state["camera_active"] = False
        if state["serial_connection"] and state["serial_connection"].is_open:
            # Turn all relays off before exiting
            send_serial_cmd('S', "STANDBY", 0.0)
            state["serial_connection"].close()
        print("Goodbye!")
