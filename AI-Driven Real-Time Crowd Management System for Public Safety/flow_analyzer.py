"""
Flow Analyzer: computes movement directions, speeds, and bottlenecks per zone
"""
import time
import math
from collections import deque, defaultdict
from typing import Dict, List, Tuple

class FlowAnalyzer:
    def __init__(self):
        # Store tracks: zone -> id -> (x,y,timestamp)
        self.tracks: Dict[str, Dict[int, Tuple[float, float, float]]] = defaultdict(dict)
        # Rolling window of vectors per zone
        self.vectors: Dict[str, deque] = defaultdict(lambda: deque(maxlen=200))
        # Incremental id per zone
        self.next_id: Dict[str, int] = defaultdict(int)

    def _assign_ids(self, zone: str, centers: List[Tuple[float, float]]) -> Dict[int, Tuple[float, float]]:
        """Simple nearest-neighbor assignment of centers to existing ids."""
        existing = self.tracks[zone]
        used = set()
        assigned = {}
        for cid, (px, py, pt) in existing.items():
            best_idx = -1
            best_dist = 1e9
            for i, (cx, cy) in enumerate(centers):
                if i in used:
                    continue
                dist = (cx - px) ** 2 + (cy - py) ** 2
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i
            if best_idx >= 0 and best_dist < 80**2:  # within 80px squared distance
                assigned[cid] = centers[best_idx]
                used.add(best_idx)

        # New ids for unassigned centers
        for i, (cx, cy) in enumerate(centers):
            if i in used:
                continue
            nid = self.next_id[zone]
            self.next_id[zone] += 1
            assigned[nid] = (cx, cy)
        return assigned

    def update(self, zone: str, centers: List[Tuple[float, float]], timestamp: float = None):
        if timestamp is None:
            timestamp = time.time()
        if not centers:
            return

        assigned = self._assign_ids(zone, centers)
        new_tracks = {}

        for tid, (cx, cy) in assigned.items():
            if tid in self.tracks[zone]:
                px, py, pt = self.tracks[zone][tid]
                dt = max(timestamp - pt, 1e-3)
                vx = (cx - px) / dt
                vy = (cy - py) / dt
                speed = math.sqrt(vx * vx + vy * vy)
                self.vectors[zone].append({
                    "id": tid,
                    "vx": vx,
                    "vy": vy,
                    "speed": speed,
                    "timestamp": timestamp
                })
            new_tracks[tid] = (cx, cy, timestamp)

        self.tracks[zone] = new_tracks

    def get_flow(self, zone: str, lookback_seconds: float = 30.0) -> Dict:
        now = time.time()
        vecs = [v for v in self.vectors[zone] if now - v["timestamp"] <= lookback_seconds]
        if not vecs:
            return {
                "zone": zone,
                "count": 0,
                "avg_speed": 0.0,
                "direction_major": "stationary",
                "direction_breakdown": {},
                "bottleneck": False
            }
        # Direction buckets
        dirs = {
            "left": 0,
            "right": 0,
            "up": 0,
            "down": 0
        }
        speeds = []
        for v in vecs:
            vx, vy = v["vx"], v["vy"]
            speeds.append(v["speed"])
            if abs(vx) >= abs(vy):
                dirs["right" if vx > 0 else "left"] += 1
            else:
                dirs["down" if vy > 0 else "up"] += 1
        major_dir = max(dirs, key=lambda k: dirs[k]) if any(dirs.values()) else "stationary"
        avg_speed = sum(speeds) / len(speeds) if speeds else 0.0
        bottleneck = avg_speed < 5 and len(vecs) > 10  # low speed with many vectors
        return {
            "zone": zone,
            "count": len(vecs),
            "avg_speed": round(avg_speed, 2),
            "direction_major": major_dir,
            "direction_breakdown": dirs,
            "bottleneck": bottleneck
        }

    def get_all_flows(self) -> Dict[str, Dict]:
        return {z: self.get_flow(z) for z in self.vectors.keys()}


flow_analyzer = FlowAnalyzer()
