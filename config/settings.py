import os

# Base paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, 'models')

# YOLOv8 Model Configuration
MODEL_NAME = "yolov8n.pt"  # Pre-trained Nano model (preferred for speed)
MODEL_PATH = os.path.join(MODELS_DIR, MODEL_NAME)

CONFIDENCE_THRESHOLD = 0.5

# Classes to filter (COCO dataset IDs: 0 is person, 2 is car)
# Set to None to detect all classes
ALLOWED_CLASSES = [0, 2] 

# Tracker Configuration
MAX_AGE = 30
N_INIT = 3

# Visualization Configuration
DRAW_TRAILS = True
TRAIL_LENGTH = 30

# Alert System: Define a polygon region of interest (ROI)
# If the bottom-center of a bounding box enters this region, an alert is triggered.
# Reduced to the bottom 5 pixels to stop constant false-alarms.
ALERT_REGION = [(0, 475), (640, 475), (640, 480), (0, 480)]
