# Project SENTINEL: AI Spatial Tracking Framework

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![YOLOv8](https://img.shields.io/badge/YOLO-v8-yellow.svg)
![Flask](https://img.shields.io/badge/Framework-Flask-black.svg)

**Project SENTINEL** is an advanced, real-time object detection and spatial tracking system. Built with a highly optimized computer vision processing pipeline, this project bridges a heavy Python AI backend with a fully asynchronous, cyberpunk-styled Flask web interface.

## 🚀 Key Features
- **Real-Time Object Detection**: Powered by YOLOv8 to accurately identify entities (people, cars, bicycles) at high framerates.
- **Deep Association Tracking**: Incorporates DeepSORT to assign persistent tracking IDs and historical paths across temporal frames.
- **Instant Velocity Estimation**: Mathematically calculates the Euclidean distance between tracking frames to output real-time object speed (`px/s`).
- **Spatial Collision Warnings**: Actively measures floating-point distances between all subjects. If entities breach an 80-pixel proximity radius, the system fires a geometric red warning line.
- **Intrusion Laser Grid**: A programmed Region of Interest (ROI) at the bottom of the frame that triggers a system-wide threat alert if breached.
- **Asynchronous Cyberpunk Dashboard**: A sleek, tech-styled UI that streams live telemetry data to a web terminal using JS polling, keeping the AI video pipeline completely unblocked.

## 💻 Tech Stack
- **AI Core**: `ultralytics` (YOLOv8), `deep-sort-realtime`
- **Vision Engine**: `opencv-python` (cv2), `imageio`
- **Backend Server**: `Flask` (with MJPEG streaming protocols)
- **Frontend UI**: Vanilla HTML/CSS/JavaScript (Share Tech Mono typography)

## 🛠️ Installation & Setup
1. **Clone the repository:**
   ```bash
   git clone <your-github-repo-url>
   cd Project-Sentinel
   ```
2. **Create and activate a virtual environment (Recommended):**
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   ```
3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: The `yolov8n.pt` weights will be downloaded automatically by Ultralytics the first time you run the app).*

## 🎥 Running the Application
To start the live tracking dashboard:
```bash
python app.py
```
Then, open your web browser and navigate to `http://localhost:5000`. You can test the system by initiating your webcam or uploading a `.mp4` video.

## 📊 Alternate Usage (CLI)
You can also run the tracker headlessly in the terminal:
```bash
python main.py --source 0  # For Webcam
python main.py --source uploads/my_video.mp4  # For Video files
```
This saves the processed output directly to `output.mp4`.
