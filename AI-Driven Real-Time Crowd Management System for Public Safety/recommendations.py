"""
Recommendations engine: suggests crowd control actions based on density, flow, and incidents.
"""
from typing import Dict, List
from datetime import datetime

class RecommendationEngine:
    def __init__(self):
        self.last_recommendations: List[Dict] = []

    def generate(self, zones_status: Dict[str, Dict], flows: Dict[str, Dict]) -> List[Dict]:
        recs = []
        now = datetime.utcnow().isoformat()
        for zone, data in zones_status.items():
            density = data.get("density_level", "green")
            count = data.get("count", 0)
            capacity = data.get("capacity", 1)
            perc = data.get("percentage", 0)
            flow = flows.get(zone, {})
            bottleneck = flow.get("bottleneck", False)
            dir_major = flow.get("direction_major", "stationary")
            avg_speed = flow.get("avg_speed", 0)

            if density == "red" or perc >= 90:
                recs.append({
                    "zone": zone,
                    "priority": "high",
                    "action": "Divert crowd",
                    "detail": f"{zone} at {perc:.1f}% capacity. Open alternate entry or redirect to neighboring zone.",
                    "timestamp": now
                })
            if bottleneck:
                recs.append({
                    "zone": zone,
                    "priority": "high",
                    "action": "Deploy staff",
                    "detail": f"Bottleneck detected, avg speed {avg_speed} px/s, main direction {dir_major}. Position staff to guide flow.",
                    "timestamp": now
                })
            if density == "yellow" and dir_major in ("right", "left", "up", "down"):
                recs.append({
                    "zone": zone,
                    "priority": "medium",
                    "action": "Optimize routing",
                    "detail": f"Flow trending {dir_major}; pre-open exits in that direction to relieve pressure.",
                    "timestamp": now
                })
            if density == "green" and count > 0 and avg_speed < 3:
                recs.append({
                    "zone": zone,
                    "priority": "low",
                    "action": "Monitor",
                    "detail": "Crowd present but slow-moving; monitor for potential buildup.",
                    "timestamp": now
                })
        self.last_recommendations = recs
        return recs


recommendation_engine = RecommendationEngine()
