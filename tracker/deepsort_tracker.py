from deep_sort_realtime.deepsort_tracker import DeepSort

class DeepSORTTracker:
    """
    Wrapper for the DeepSORT algorithm to track detected objects across frames.
    """
    def __init__(self, max_age=30, n_init=3):
        # Initialize the DeepSORT tracker
        self.tracker = DeepSort(
            max_age=max_age,
            n_init=n_init,
            nn_budget=100,
            override_track_class=None
        )

    def update(self, detections, frame):
        """
        Updates the tracker with new frame detections.
        detections: list of tuples ( [left, top, w, h], confidence, class_id )
        Returns active tracks.
        """
        tracks = self.tracker.update_tracks(detections, frame=frame)
        return tracks
