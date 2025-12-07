"""
VIP/Watchlist Management Module
Tracks VIP guests and security threats with facial recognition
"""

import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from collections import defaultdict
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class VIPWatchlistManager:
    """Manages VIP and watchlist detection"""
    
    def __init__(self):
        """Initialize VIP/Watchlist manager"""
        self.vip_list = {}  # id -> vip_data
        self.watchlist = {}  # id -> threat_data
        self.detection_log = defaultdict(list)  # person_id -> detections
        self.alerts_sent = defaultdict(bool)  # person_id -> alert_sent
        self.watchlist_file = Path("watchlist_db.json")
        self.load_watchlist()
        
    def add_vip(self, vip_id: str, name: str, description: str = "", 
                photo_path: str = None, priority: str = "normal") -> bool:
        """
        Add a VIP to tracking list
        
        Args:
            vip_id: Unique identifier
            name: VIP name
            description: Additional info
            photo_path: Path to facial photo
            priority: 'high', 'medium', 'normal'
        """
        try:
            self.vip_list[vip_id] = {
                "id": vip_id,
                "name": name,
                "type": "vip",
                "description": description,
                "photo_path": photo_path,
                "priority": priority,
                "added_date": datetime.now().isoformat(),
                "last_detected": None,
                "detection_count": 0
            }
            self.save_watchlist()
            logger.info(f"Added VIP: {name}")
            return True
        except Exception as e:
            logger.error(f"Error adding VIP: {e}")
            return False
    
    def add_threat(self, threat_id: str, name: str, threat_level: str = "high",
                   description: str = "", photo_path: str = None) -> bool:
        """
        Add person to watchlist/threat list
        
        Args:
            threat_id: Unique identifier
            name: Person name
            threat_level: 'critical', 'high', 'medium', 'low'
            description: Why they're on watchlist
            photo_path: Path to facial photo
        """
        try:
            self.watchlist[threat_id] = {
                "id": threat_id,
                "name": name,
                "type": "threat",
                "threat_level": threat_level,
                "description": description,
                "photo_path": photo_path,
                "added_date": datetime.now().isoformat(),
                "last_detected": None,
                "detection_count": 0,
                "locations_detected": []
            }
            self.save_watchlist()
            logger.warning(f"Added threat to watchlist: {name} (Level: {threat_level})")
            return True
        except Exception as e:
            logger.error(f"Error adding threat: {e}")
            return False
    
    def detect_person(self, person_id: str, zone: str, 
                     confidence: float, bbox: Tuple = None) -> Optional[Dict]:
        """
        Record detection of a VIP or threat
        
        Args:
            person_id: Detected person identifier
            zone: Zone where detected
            confidence: Detection confidence (0-1)
            bbox: Bounding box (x1, y1, x2, y2)
        """
        try:
            detection = {
                "timestamp": datetime.now().isoformat(),
                "zone": zone,
                "confidence": confidence,
                "bbox": bbox
            }
            
            # Check if VIP
            if person_id in self.vip_list:
                self.vip_list[person_id]["last_detected"] = datetime.now().isoformat()
                self.vip_list[person_id]["detection_count"] += 1
                self.detection_log[person_id].append(detection)
                
                logger.info(f"VIP detected: {self.vip_list[person_id]['name']} in {zone}")
                return {
                    "type": "vip",
                    "data": self.vip_list[person_id],
                    "detection": detection
                }
            
            # Check if threat
            if person_id in self.watchlist:
                self.watchlist[person_id]["last_detected"] = datetime.now().isoformat()
                self.watchlist[person_id]["detection_count"] += 1
                self.watchlist[person_id]["locations_detected"].append(zone)
                self.detection_log[person_id].append(detection)
                
                logger.warning(f"THREAT DETECTED: {self.watchlist[person_id]['name']} in {zone}")
                return {
                    "type": "threat",
                    "data": self.watchlist[person_id],
                    "detection": detection
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error detecting person: {e}")
            return None
    
    def get_vip_list(self) -> List[Dict]:
        """Get all VIPs"""
        return list(self.vip_list.values())
    
    def get_watchlist(self) -> List[Dict]:
        """Get all threats/watchlist"""
        return list(self.watchlist.values())
    
    def get_vip_status(self) -> Dict:
        """Get status of all VIPs"""
        try:
            vips_present = [v for v in self.vip_list.values() 
                          if v.get("last_detected")]
            high_priority = [v for v in self.vip_list.values() 
                           if v.get("priority") == "high"]
            
            return {
                "total_vips": len(self.vip_list),
                "vips_present": vips_present,  # Return actual VIP objects, not count
                "vips_count": len(vips_present),
                "vips_locations": {
                    v["name"]: v.get("last_detected") 
                    for v in vips_present
                },
                "high_priority_vips": high_priority,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting VIP status: {e}")
            return {"vips_present": [], "high_priority_vips": []}
    
    def get_threat_status(self) -> Dict:
        """Get status of all threats"""
        try:
            critical_threats = [t for t in self.watchlist.values() 
                              if t.get("threat_level") == "critical"]
            active_threats = [t for t in self.watchlist.values() 
                            if t.get("last_detected")]
            
            return {
                "total_threats": len(self.watchlist),
                "critical_threats": critical_threats,  # Return actual threat objects
                "critical_count": len(critical_threats),
                "active_threats": active_threats,
                "active_count": len(active_threats),
                "threat_locations": {
                    t["name"]: t.get("locations_detected", []) 
                    for t in active_threats
                },
                "critical_alert": len(critical_threats) > 0,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting threat status: {e}")
            return {"critical_threats": [], "active_threats": []}
    
    def remove_vip(self, vip_id: str) -> bool:
        """Remove VIP from list"""
        if vip_id in self.vip_list:
            del self.vip_list[vip_id]
            self.save_watchlist()
            return True
        return False
    
    def remove_threat(self, threat_id: str) -> bool:
        """Remove threat from watchlist"""
        if threat_id in self.watchlist:
            del self.watchlist[threat_id]
            self.save_watchlist()
            return True
        return False
    
    def save_watchlist(self):
        """Save watchlist to file"""
        try:
            data = {
                "vips": self.vip_list,
                "threats": self.watchlist,
                "saved_at": datetime.now().isoformat()
            }
            with open(self.watchlist_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info("Watchlist saved")
        except Exception as e:
            logger.error(f"Error saving watchlist: {e}")
    
    def load_watchlist(self):
        """Load watchlist from file"""
        try:
            if self.watchlist_file.exists():
                with open(self.watchlist_file, 'r') as f:
                    data = json.load(f)
                self.vip_list = data.get("vips", {})
                self.watchlist = data.get("threats", {})
                logger.info(f"Loaded watchlist: {len(self.vip_list)} VIPs, {len(self.watchlist)} threats")
        except Exception as e:
            logger.error(f"Error loading watchlist: {e}")
    
    def get_detection_history(self, person_id: str) -> List[Dict]:
        """Get detection history for a person"""
        return self.detection_log.get(person_id, [])


# Global instance
vip_manager = VIPWatchlistManager()
