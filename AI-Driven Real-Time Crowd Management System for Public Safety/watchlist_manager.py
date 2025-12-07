"""
Watchlist Manager: lightweight color-histogram based watchlist matching.
Note: This is a simple, non-biometric proxy to avoid heavy face-recognition dependencies.
"""
import base64
import cv2
import numpy as np
import uuid
from typing import Dict, List, Optional

class WatchlistManager:
    def __init__(self):
        self.entries: Dict[str, Dict] = {}
        self.threshold = 0.8  # histogram correlation threshold

    def _histogram(self, image_bgr: np.ndarray) -> np.ndarray:
        hist = cv2.calcHist([image_bgr], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
        cv2.normalize(hist, hist)
        return hist

    def add_entry(self, name: str, image_base64: Optional[str] = None) -> str:
        entry_id = str(uuid.uuid4())
        hist = None
        if image_base64:
            try:
                data = base64.b64decode(image_base64.split(',')[-1])
                np_arr = np.frombuffer(data, np.uint8)
                img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                if img is not None:
                    hist = self._histogram(img)
            except Exception:
                hist = None
        self.entries[entry_id] = {
            "id": entry_id,
            "name": name,
            "hist": hist
        }
        return entry_id

    def remove_entry(self, entry_id: str) -> bool:
        if entry_id in self.entries:
            del self.entries[entry_id]
            return True
        return False

    def list_entries(self) -> List[Dict]:
        return [{"id": e["id"], "name": e["name"]} for e in self.entries.values()]

    def match(self, roi_bgr: np.ndarray) -> Optional[Dict]:
        if roi_bgr is None or roi_bgr.size == 0:
            return None
        if not self.entries:
            return None
        candidate_hist = self._histogram(roi_bgr)
        best = None
        best_score = -1.0
        for entry in self.entries.values():
            hist = entry.get("hist")
            if hist is None:
                continue
            score = cv2.compareHist(hist, candidate_hist, cv2.HISTCMP_CORREL)
            if score > best_score:
                best_score = score
                best = entry
        if best and best_score >= self.threshold:
            return {"id": best["id"], "name": best["name"], "score": float(best_score)}
        return None


watchlist_manager = WatchlistManager()
