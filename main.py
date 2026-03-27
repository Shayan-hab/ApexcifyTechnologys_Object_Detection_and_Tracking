import cv2
import time
import argparse
import os

from config import settings
from detector.yolo_detector import YOLODetector
from tracker.deepsort_tracker import DeepSORTTracker
from utils.visualizer import Visualizer
from utils.alert_system import AlertSystem

def main():
    parser = argparse.ArgumentParser(description="Real-Time Object Detection and Tracking System")
    parser.add_argument("--source", type=str, default="0", help="Video source: '0' for webcam, or path to MP4 file")
    args = parser.parse_args()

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

    print(f"[INFO] Initializing Video Stream (Source: {args.source})...")
    source = int(args.source) if args.source.isdigit() else args.source
    cap = cv2.VideoCapture(source)
    
    if not cap.isOpened():
        print(f"[ERROR] Could not open video source: {source}")
        return

    # Setup VideoWriter to save the tracking output
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30.0
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter('output.mp4', fourcc, fps_video, (640, 480))
    print("[INFO] Saving output to 'output.mp4'")

    prev_time = time.time()
    print("[INFO] Starting Detection and Tracking Loop. Press Ctrl+C to quit.")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[INFO] End of video stream.")
            break

        # Resize for consistent 640x480 resolution
        frame = cv2.resize(frame, (640, 480))

        # 1. Detection
        detections = detector.detect(frame)

        # 2. Tracking
        tracks = tracker.update(detections, frame)

        # 3. Alert Logic
        alert_triggered = alert_system.check_alert(tracks)

        # Calculate & display FPS
        curr_time = time.time()
        fps = 1 / (max(curr_time - prev_time, 0.001))
        prev_time = curr_time

        # 4. Visualization
        visualizer.draw_region_of_interest(frame, settings.ALERT_REGION, alert_triggered)
        object_counts, proximity_alert, new_tracks = visualizer.draw_tracking(frame, tracks, fps)
        visualizer.draw_fps(frame, fps)

        # Output to video file since headless environment does not support cv2.imshow
        out.write(frame)

        # Print progress
        print(f"[INFO] Processed frame... (FPS: {fps:.1f})")

        # In a headless environment waitKey will not work, use Ctrl+C to terminate

    # Cleanup
    cap.release()
    out.release()
    cv2.destroyAllWindows()
    print("[INFO] System Terminated. View 'output.mp4' for tracked video.")

if __name__ == "__main__":
    main()
