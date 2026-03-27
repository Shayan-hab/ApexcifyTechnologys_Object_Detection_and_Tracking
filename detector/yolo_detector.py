from ultralytics import YOLO

class YOLODetector:
    """
    Wrapper for YOLOv8 object detection model.
    """
    def __init__(self, model_path, conf_thresh=0.5, allowed_classes=None):
        # Initializes model (Note: if model_path is not found, Ultralytics downloads it automatically)
        self.model = YOLO(model_path)
        self.conf_thresh = conf_thresh
        self.allowed_classes = allowed_classes

    def detect(self, frame):
        """
        Runs inference on a single frame.
        Returns detections in a format suitable for DeepSORT:
        [ ([left, top, w, h], confidence, detection_class), ... ]
        """
        results = self.model(frame, verbose=False)[0]
        
        detections = []
        for box in results.boxes:
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])
            
            # Filter by confidence and allowed classes
            if conf >= self.conf_thresh:
                if self.allowed_classes is None or cls_id in self.allowed_classes:
                    # Extract bounding box coordinates
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    
                    # Convert to [left, top, width, height] for deep-sort-realtime
                    w, h = x2 - x1, y2 - y1
                    detections.append(([x1, y1, w, h], conf, cls_id))
                    
        return detections
