import cv2
import numpy as np

class AlertSystem:
    """
    Basic alert system that triggers if a tracked object enters a predefined Region of Interest.
    """
    def __init__(self, region_polygon):
        self.region_polygon = region_polygon
        self.path_polygon = np.array(region_polygon, np.int32)
    
    def check_alert(self, tracks):
        """
        Checks if the bottom-center of any confirmed track is within the polygon.
        """
        for track in tracks:
            if not track.is_confirmed():
                continue
            
            ltrb = track.to_ltrb()
            x1, y1, x2, y2 = map(int, ltrb)
            # Use the bottom center coordinate as the 'footprint' of the object
            bottom_center = (int((x1 + x2) / 2), y2)

            # pointPolygonTest returns positive if inside, 0 if on edge, negative if outside
            result = cv2.pointPolygonTest(self.path_polygon, bottom_center, False)
            if result >= 0:
                return True
        return False
