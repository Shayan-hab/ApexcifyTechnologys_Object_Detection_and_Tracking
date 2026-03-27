import cv2
import numpy as np
import math
from collections import deque
import itertools

class Visualizer:
    """
    Handles Cyberpunk OpenCV drawing tasks: brackets, trails, AI analytics.
    """
    def __init__(self, max_trail_length=30):
        self.max_trail_length = max_trail_length
        self.trails = {}
        self.class_names = {0: 'PERSON', 1: 'BICYCLE', 2: 'CAR', 3: 'MOTORCYCLE', 5: 'BUS', 7: 'TRUCK'}

    def draw_fps(self, frame, fps):
        cv2.putText(frame, f"[SYNC: {fps:.1f} FPS]", (20, 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 240, 255), 2)

    def draw_region_of_interest(self, frame, region_polygon, alert_triggered=False):
        color = (0, 0, 255) if alert_triggered else (0, 240, 255) # Cyan normally, Red if triggered
        pts = np.array(region_polygon, np.int32)
        pts = pts.reshape((-1, 1, 2))
        
        # Draw dotted/dashed "Laser grid"
        overlay = frame.copy()
        cv2.fillPoly(overlay, [pts], color)
        alpha = 0.4 if alert_triggered else 0.1
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        
        cv2.polylines(frame, [pts], isClosed=True, color=color, thickness=2)
        
        if alert_triggered:
            cv2.putText(frame, "THREAT DETECTED IN ZONE", (region_polygon[0][0] + 10, region_polygon[0][1] - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

    def _draw_sci_fi_brackets(self, frame, x1, y1, x2, y2, color):
        # Draw corner brackets [ ]
        L = 20 # length of corner lines
        t = 2  # thickness
        
        # Top Left
        cv2.line(frame, (x1, y1), (x1+L, y1), color, t)
        cv2.line(frame, (x1, y1), (x1, y1+L), color, t)
        # Top Right
        cv2.line(frame, (x2, y1), (x2-L, y1), color, t)
        cv2.line(frame, (x2, y1), (x2, y1+L), color, t)
        # Bottom Left
        cv2.line(frame, (x1, y2), (x1+L, y2), color, t)
        cv2.line(frame, (x1, y2), (x1, y2-L), color, t)
        # Bottom Right
        cv2.line(frame, (x2, y2), (x2-L, y2), color, t)
        cv2.line(frame, (x2, y2), (x2, y2-L), color, t)
        
        # Center Crosshair
        cx, cy = (x1+x2)//2, (y1+y2)//2
        cv2.line(frame, (cx-5, cy), (cx+5, cy), color, 1)
        cv2.line(frame, (cx, cy-5), (cx, cy+5), color, 1)

    def draw_tracking(self, frame, tracks, fps=30):
        object_counts = {}
        active_track_ids = set()
        centers = {}
        new_tracks = []

        for track in tracks:
            if not track.is_confirmed():
                continue
            
            track_id = track.track_id
            active_track_ids.add(track_id)
            ltrb = track.to_ltrb()
            x1, y1, x2, y2 = map(int, ltrb)
            cls_id = track.det_class
            
            if cls_id not in object_counts:
                object_counts[cls_id] = 0
            object_counts[cls_id] += 1

            center = (int((x1 + x2) / 2), int(y1 + y2))
            centers[track_id] = center
            
            if track_id not in self.trails:
                self.trails[track_id] = deque(maxlen=self.max_trail_length)
                new_tracks.append(track_id)
            self.trails[track_id].append(center)
            
            # Speed & Direction Calculation
            speed_px_s = 0
            points = list(self.trails[track_id])
            if len(points) > 5:
                # Compare current point with 5 frames ago
                p_old = points[-5]
                p_cur = points[-1]
                dx = p_cur[0] - p_old[0]
                dy = p_cur[1] - p_old[1]
                dist = math.hypot(dx, dy)
                speed_px_s = (dist / 5.0) * fps
                
                # Direction arrow
                arrow_end = (p_cur[0] + dx*2, p_cur[1] + dy*2)
                cv2.arrowedLine(frame, p_cur, (int(arrow_end[0]), int(arrow_end[1])), (0, 240, 255), 2, tipLength=0.3)

            # Trail Drawing (Fading Cyberpunk colors)
            for i in range(1, len(points)):
                if points[i - 1] is None or points[i] is None:
                    continue
                thickness = int(np.sqrt(self.max_trail_length / float(i + 1)) * 1.5)
                # Cyber color fade: Purple to Cyan (BGR: from (255,38,176) to (255,240,0))
                # simpler:
                ratio = i / len(points)
                r = int(176 * (1-ratio)) # Purple R
                g = int(240 * ratio)    # Cyan G
                b = 255
                cv2.line(frame, points[i - 1], points[i], (b, g, r), thickness)

            # Draw Brackets
            color = (255, 38, 176) if cls_id == 0 else (255, 240, 0) # BGR colors (Purple for person, Cyan for other)
            self._draw_sci_fi_brackets(frame, x1, y1, x2, y2, color)
            
            # Labels
            cls_name = self.class_names.get(cls_id, f"OBJ_{cls_id}")
            label = f"ID[{track_id}] {cls_name} | V:{int(speed_px_s)}px/s"
            
            (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)
            cv2.rectangle(frame, (x1, y1 - 20), (x1 + w, y1), (0,0,0), -1)
            cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

        # Collision / Proximity Detection
        proximity_alert = False
        track_ids = list(centers.keys())
        for i, j in itertools.combinations(track_ids, 2):
            c1 = centers[i]
            c2 = centers[j]
            dist = math.hypot(c1[0]-c2[0], c1[1]-c2[1])
            if dist < 80: # 80 pixels threshold
                cv2.line(frame, c1, c2, (0, 0, 255), 2)
                cx, cy = (c1[0]+c2[0])//2, (c1[1]+c2[1])//2
                cv2.putText(frame, "PROX. WARN", (cx-30, cy-5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,0,255), 2)
                proximity_alert = True

        # Cleanup lost trails
        for track_id in list(self.trails.keys()):
            if track_id not in active_track_ids:
                del self.trails[track_id]

        return object_counts, proximity_alert, new_tracks
