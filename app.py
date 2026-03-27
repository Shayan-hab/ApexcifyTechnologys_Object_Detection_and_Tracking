import os
import numpy as np
import cv2
import time
import imageio
from flask import Flask, render_template, Response, jsonify, request
from werkzeug.utils import secure_filename

from config import settings
from detector.yolo_detector import YOLODetector
from tracker.deepsort_tracker import DeepSORTTracker
from utils.visualizer import Visualizer
from utils.alert_system import AlertSystem

app = Flask(__name__)

ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mkv', 'mov'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Global state for statistics and source
global_stats = {
    "status": "Waiting for Selection...",
    "fps": 0.0,
    "counts": {},
    "alert": False
}
current_source = None

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def init_components():
    # Ensure models dir exists
    if not os.path.exists(settings.MODELS_DIR):
        os.makedirs(settings.MODELS_DIR)

    print("[INFO] Loading YOLOv8 Model...")
    detector = YOLODetector(model_path=settings.MODEL_PATH, 
                            conf_thresh=settings.CONFIDENCE_THRESHOLD, 
                            allowed_classes=settings.ALLOWED_CLASSES)
    
    print("[INFO] Initializing DeepSORT Tracker...")
    tracker = DeepSORTTracker(max_age=settings.MAX_AGE, n_init=settings.N_INIT)
    
    visualizer = Visualizer(max_trail_length=settings.TRAIL_LENGTH)
    alert_system = AlertSystem(region_polygon=settings.ALERT_REGION)
    return detector, tracker, visualizer, alert_system

detector, tracker, visualizer, alert_system = init_components()

def gen_frames():
    global global_stats, current_source
    
    if current_source is None:
        global_stats["status"] = "Waiting for source..."
        return

    global_stats["status"] = "Initializing tracking models..."
    source = current_source
    short_name = os.path.basename(source) if not source.isdigit() else source

    cap = None
    reader = None

    if source.isdigit():
        cap = cv2.VideoCapture(int(source))
        if not cap.isOpened():
            global_stats["status"] = f"Error: Cannot read webcam"
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "ERROR: Cannot read webcam.", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
            ret, buffer = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            return
    else:
        try:
            reader = imageio.get_reader(source)
        except Exception as e:
            global_stats["status"] = f"Error: Cannot read video ({short_name})"
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "ERROR: Cannot read video file.", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
            cv2.putText(frame, f"File: {short_name[:30]}...", (50, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,200,200), 2)
            ret, buffer = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            return

    global_stats["status"] = "Live Tracking"
    prev_time = time.time()

    def frame_generator():
        if cap is not None:
            while True:
                success, f = cap.read()
                if not success: break
                yield f
        elif reader is not None:
            for f in reader:
                # imageio reads as RGB, convert to BGR for OpenCV processing
                yield cv2.cvtColor(f, cv2.COLOR_RGB2BGR)

    try:
        for frame in frame_generator():
            
            # Resize for consistent resolution
            frame = cv2.resize(frame, (640, 480))

            # 1. Detection
            detections = detector.detect(frame)

            # 2. Tracking
            tracks = tracker.update(detections, frame)

            # 3. Alert Logic
            alert_triggered = alert_system.check_alert(tracks)

            # Calculate FPS to pass to tracking AI
            curr_time = time.time()
            fps = 1 / max(curr_time - prev_time, 0.001)
            prev_time = curr_time

            # 4. Visualization & AI Analytics
            visualizer.draw_region_of_interest(frame, settings.ALERT_REGION, alert_triggered)
            object_counts, proximity_alert, new_tracks = visualizer.draw_tracking(frame, tracks, fps)
            visualizer.draw_fps(frame, fps)

            # Update global stats for the API endpoint
            global_stats["fps"] = round(fps, 1)
            global_stats["counts"] = object_counts
            global_stats["alert"] = alert_triggered
            global_stats["proximity_alert"] = proximity_alert
            global_stats["new_tracks"] = new_tracks if new_tracks else []

            # Encode frame as JPEG
            ret, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    finally:
        if cap is not None:
            cap.release()
        if reader is not None:
            reader.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/set_source', methods=['POST'])
def set_source():
    global current_source
    data = request.json
    if data and data.get('source') == 'webcam':
        current_source = "0"
        return jsonify({"status": "success", "message": "Switched to Webcam"})
    return jsonify({"status": "error", "message": "Invalid source"})

@app.route('/upload_video', methods=['POST'])
def upload_video():
    global current_source, global_stats
    if 'video' not in request.files:
        return jsonify({"status": "error", "message": "No file part"})
    
    file = request.files['video']
    if file.filename == '':
        return jsonify({"status": "error", "message": "No video selected"})
        
    if not allowed_file(file.filename):
        return jsonify({"status": "error", "message": "File type not supported. Please upload .mp4, .avi, or .mkv"})
        
    if file:
        try:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            current_source = filepath
            global_stats["status"] = "Video saved! Starting processing..."
            return jsonify({"status": "success", "message": "Video processed, checking model..."})
        except Exception as e:
            global_stats["status"] = f"Error saving file: {str(e)}"
            return jsonify({"status": "error", "message": f"Server Error: {str(e)}"})

@app.route('/stats')
def stats():
    return jsonify(global_stats)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
