"""
Incident Recording Module - Auto-save video clips when alerts triggered
"""
import asyncio
import logging
import cv2
import base64
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import json
from database import db_manager

logger = logging.getLogger(__name__)

class IncidentRecorder:
    def __init__(self):
        self.recordings_dir = Path("incident_recordings")
        self.recordings_dir.mkdir(exist_ok=True)
        self.active_recordings = {}
        self.frame_buffer = {}  # Store recent frames per zone
        self.buffer_size = 50  # Keep last 50 frames (about 10 seconds at 5fps)
        self.incident_metadata = []
        
    def add_frame_to_buffer(self, zone: str, frame_base64: str):
        """Add frame to circular buffer for each zone"""
        if zone not in self.frame_buffer:
            self.frame_buffer[zone] = []
        
        self.frame_buffer[zone].append({
            "frame": frame_base64,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Keep only last N frames
        if len(self.frame_buffer[zone]) > self.buffer_size:
            self.frame_buffer[zone].pop(0)

        # If an incident is actively recording for this zone, append live frame
        for incident_id, incident in list(self.active_recordings.items()):
            if incident.get("zone") == zone:
                incident.setdefault("frames", []).append({
                    "frame": frame_base64,
                    "timestamp": datetime.utcnow().isoformat()
                })
    
    async def record_incident(self, zone: str, alert_type: str, alert_id: int, 
                             duration_seconds: int = 30) -> Optional[str]:
        """
        Record incident clip (pre-alert + post-alert footage)
        Returns incident ID
        """
        try:
            incident_id = f"{zone}_{alert_type}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
            incident_path = self.recordings_dir / f"{incident_id}.json"
            
            # Get pre-alert frames from buffer
            pre_alert_frames = self.frame_buffer.get(zone, []).copy()
            
            # Create incident metadata
            incident_data = {
                "incident_id": incident_id,
                "zone": zone,
                "alert_type": alert_type,
                "alert_id": alert_id,
                "start_time": datetime.utcnow().isoformat(),
                "duration_seconds": duration_seconds,
                "frames": pre_alert_frames,
                "annotations": [],
                "status": "recording"
            }
            
            # Save initial metadata
            with open(incident_path, 'w') as f:
                json.dump(incident_data, f)
            
            self.active_recordings[incident_id] = incident_data
            self.incident_metadata.append({
                "incident_id": incident_id,
                "zone": zone,
                "alert_type": alert_type,
                "timestamp": incident_data["start_time"],
                "status": "recording"
            })
            
            logger.info(f"Started recording incident: {incident_id}")
            
            # Schedule completion
            asyncio.create_task(self._complete_recording(incident_id, duration_seconds))
            
            return incident_id
            
        except Exception as e:
            logger.error(f"Error recording incident: {e}")
            return None
    
    async def _complete_recording(self, incident_id: str, duration: int):
        """Complete incident recording after duration"""
        await asyncio.sleep(duration)
        
        if incident_id in self.active_recordings:
            incident_data = self.active_recordings[incident_id]
            incident_data["status"] = "completed"
            incident_data["end_time"] = datetime.utcnow().isoformat()

            # Capture latest buffer frames to ensure post-alert context
            recent_frames = self.frame_buffer.get(incident_data.get("zone"), [])
            incident_data.setdefault("frames", []).extend(recent_frames)
            
            # Save final version
            incident_path = self.recordings_dir / f"{incident_id}.json"
            with open(incident_path, 'w') as f:
                json.dump(incident_data, f, indent=2)
            
            # Update metadata
            for meta in self.incident_metadata:
                if meta["incident_id"] == incident_id:
                    meta["status"] = "completed"
            
            del self.active_recordings[incident_id]
            logger.info(f"Completed recording: {incident_id}")
    
    def add_annotation(self, incident_id: str, annotation: Dict):
        """Add annotation to incident (comments, markers, etc.)"""
        try:
            incident_path = self.recordings_dir / f"{incident_id}.json"
            
            if not incident_path.exists():
                return False
            
            with open(incident_path, 'r') as f:
                incident_data = json.load(f)
            
            if "annotations" not in incident_data:
                incident_data["annotations"] = []
            
            annotation["timestamp"] = datetime.utcnow().isoformat()
            incident_data["annotations"].append(annotation)
            
            with open(incident_path, 'w') as f:
                json.dump(incident_data, f, indent=2)
            
            return True
            
        except Exception as e:
            logger.error(f"Error adding annotation: {e}")
            return False
    
    def get_incident(self, incident_id: str) -> Optional[Dict]:
        """Get incident data by ID"""
        try:
            incident_path = self.recordings_dir / f"{incident_id}.json"
            
            if not incident_path.exists():
                return None
            
            with open(incident_path, 'r') as f:
                return json.load(f)
                
        except Exception as e:
            logger.error(f"Error getting incident: {e}")
            return None
    
    def list_incidents(self, zone: str = None, hours: int = 24) -> List[Dict]:
        """List all incidents, optionally filtered by zone and time"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            filtered = []
            for meta in self.incident_metadata:
                try:
                    incident_time = datetime.fromisoformat(meta["timestamp"])
                    
                    if incident_time < cutoff_time:
                        continue
                    
                    if zone and meta["zone"] != zone:
                        continue
                    
                    filtered.append(meta)
                except:
                    continue
            
            return sorted(filtered, key=lambda x: x["timestamp"], reverse=True)
            
        except Exception as e:
            logger.error(f"Error listing incidents: {e}")
            return []
    
    def delete_incident(self, incident_id: str) -> bool:
        """Delete incident recording"""
        try:
            incident_path = self.recordings_dir / f"{incident_id}.json"
            
            if incident_path.exists():
                incident_path.unlink()
            
            # Remove from metadata
            self.incident_metadata = [m for m in self.incident_metadata if m["incident_id"] != incident_id]
            
            return True
            
        except Exception as e:
            logger.error(f"Error deleting incident: {e}")
            return False
    
    def get_incident_frames(self, incident_id: str, start_index: int = 0, count: int = 10) -> List[Dict]:
        """Get frames from incident for playback"""
        try:
            incident = self.get_incident(incident_id)
            
            if not incident:
                return []
            
            frames = incident.get("frames", [])
            return frames[start_index:start_index + count]
            
        except Exception as e:
            logger.error(f"Error getting incident frames: {e}")
            return []

# Global incident recorder instance
incident_recorder = IncidentRecorder()
