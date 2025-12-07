"""
Automated Crowd Control Recommendations Engine
Generates AI-powered suggestions for crowd management decisions
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime
from collections import defaultdict
import json

logger = logging.getLogger(__name__)


class CrowdControlRecommender:
    """Generates automated crowd control recommendations"""
    
    def __init__(self):
        """Initialize recommender"""
        self.executed_actions = []
        self.recommendation_history = defaultdict(list)
        self.zone_capacity_utilization = {}
        
    def generate_recommendations(self, zones_status: Dict, 
                                flow_data: Dict, 
                                alerts: List) -> List[Dict]:
        """
        Generate crowd control recommendations based on current state
        
        Args:
            zones_status: Current status of all zones
            flow_data: Flow analysis data
            alerts: Current alerts
        
        Returns:
            List of actionable recommendations
        """
        try:
            recommendations = []
            
            # Analyze each zone
            for zone_id, zone_data in zones_status.items():
                count = zone_data.get('count', 0)
                capacity = zone_data.get('capacity', 100)
                density = zone_data.get('density_level', 'green')
                
                utilization = (count / capacity * 100) if capacity > 0 else 0
                self.zone_capacity_utilization[zone_id] = utilization
                
                # RED zone recommendations
                if density == 'red':
                    recommendations.extend(self._get_red_zone_recommendations(
                        zone_id, count, capacity, flow_data.get(zone_id, {})
                    ))
                
                # YELLOW zone recommendations
                elif density == 'yellow':
                    recommendations.extend(self._get_yellow_zone_recommendations(
                        zone_id, count, capacity, flow_data.get(zone_id, {})
                    ))
                
                # GREEN zone with increasing trend
                elif density == 'green' and utilization > 60:
                    recommendations.extend(self._get_preventive_recommendations(
                        zone_id, utilization, flow_data.get(zone_id, {})
                    ))
            
            # Add cross-zone recommendations
            recommendations.extend(self._get_cross_zone_recommendations(
                zones_status, flow_data
            ))
            
            # Sort by priority
            recommendations.sort(key=lambda x: x['priority'], reverse=True)
            
            # Store in history
            for rec in recommendations:
                self.recommendation_history[rec['zone']].append(rec)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return []
    
    def _get_red_zone_recommendations(self, zone_id: str, count: int, 
                                     capacity: int, flow_data: Dict) -> List[Dict]:
        """Generate recommendations for overcrowded zones"""
        recommendations = []
        direction = flow_data.get('current_direction', 'unknown')
        
        recommendations.append({
            "zone": zone_id,
            "action": "RESTRICT_ENTRY",
            "priority": 100,
            "title": f"🚫 RESTRICT ENTRY - {zone_id.replace('_', ' ').title()}",
            "description": f"Zone is CRITICAL ({count}/{capacity}). Close entry gates immediately.",
            "reason": "Zone exceeds safe capacity limits",
            "action_type": "gate_control",
            "parameters": {
                "gates": self._get_entry_gates(zone_id),
                "action": "close_all"
            }
        })
        
        recommendations.append({
            "zone": zone_id,
            "action": "DEPLOY_STAFF",
            "priority": 95,
            "title": f"👥 DEPLOY STAFF - {zone_id.replace('_', ' ').title()}",
            "description": f"Deploy 3-4 security staff to manage crowd flow and prevent injuries.",
            "reason": "Overcrowding requires immediate personnel presence",
            "action_type": "personnel",
            "parameters": {
                "staff_count": 3,
                "tasks": ["crowd_management", "safety_monitoring", "exit_guidance"]
            }
        })
        
        recommendations.append({
            "zone": zone_id,
            "action": "EMERGENCY_EVACUATION",
            "priority": 90,
            "title": f"⚠️ ACTIVATE EVACUATION - {zone_id.replace('_', ' ').title()}",
            "description": f"Consider activating emergency evacuation protocol.",
            "reason": "Zone remains critical after initial interventions",
            "action_type": "emergency",
            "parameters": {
                "emergency_level": "high",
                "exit_gates": self._get_exit_gates(zone_id, direction)
            }
        })
        
        return recommendations
    
    def _get_yellow_zone_recommendations(self, zone_id: str, count: int, 
                                        capacity: int, flow_data: Dict) -> List[Dict]:
        """Generate recommendations for high-traffic zones"""
        recommendations = []
        direction = flow_data.get('current_direction', 'unknown')
        
        recommendations.append({
            "zone": zone_id,
            "action": "LIMIT_ENTRY",
            "priority": 70,
            "title": f"🚧 LIMIT ENTRY - {zone_id.replace('_', ' ').title()}",
            "description": f"Zone is approaching capacity ({int(count)}/{capacity}). Implement entry restrictions.",
            "reason": "High crowd density approaching critical threshold",
            "action_type": "gate_control",
            "parameters": {
                "gates": self._get_entry_gates(zone_id),
                "action": "reduce_capacity",
                "max_throughput": max(1, int(capacity * 0.1))  # 10% of capacity per minute
            }
        })
        
        recommendations.append({
            "zone": zone_id,
            "action": "REDIRECT_FLOW",
            "priority": 65,
            "title": f"➡️ REDIRECT FLOW - Divert to Alternate Zone",
            "description": f"Redirect new arrivals to less crowded zones.",
            "reason": "Balance crowd distribution across venue",
            "action_type": "flow_control",
            "parameters": {
                "redirect_to": self._get_least_crowded_zone(zone_id),
                "signage": "activate",
                "staff_guidance": True
            }
        })
        
        recommendations.append({
            "zone": zone_id,
            "action": "ACCELERATE_EXITS",
            "priority": 60,
            "title": f"🚪 ACCELERATE EXITS - {zone_id.replace('_', ' ').title()}",
            "description": f"Open all exit gates and direct people toward exits in {direction} direction.",
            "reason": "Speed up crowd movement to relieve congestion",
            "action_type": "exit_control",
            "parameters": {
                "exit_gates": self._get_exit_gates(zone_id, direction),
                "announcements": f"Guests in {zone_id.replace('_', ' ').title()}, please proceed to exits."
            }
        })
        
        return recommendations
    
    def _get_preventive_recommendations(self, zone_id: str, utilization: float,
                                       flow_data: Dict) -> List[Dict]:
        """Generate preventive recommendations for zones trending upward"""
        recommendations = []
        
        if utilization > 60:
            recommendations.append({
                "zone": zone_id,
                "action": "MONITOR_CLOSELY",
                "priority": 40,
                "title": f"👁️ MONITOR CLOSELY - {zone_id.replace('_', ' ').title()}",
                "description": f"Zone utilization at {utilization:.0f}%. Monitor for escalation.",
                "reason": "Proactive monitoring prevents emergencies",
                "action_type": "monitoring",
                "parameters": {
                    "alert_threshold": 75,
                    "check_frequency": "every_30_seconds"
                }
            })
        
        return recommendations
    
    def _get_cross_zone_recommendations(self, zones_status: Dict, 
                                       flow_data: Dict) -> List[Dict]:
        """Generate cross-zone coordination recommendations"""
        recommendations = []
        
        try:
            # Find overflow zones and alternative zones
            overcrowded = [z for z, d in zones_status.items() 
                         if d.get('density_level') == 'red']
            underutilized = [z for z, d in zones_status.items() 
                            if d.get('density_level') == 'green']
            
            if overcrowded and underutilized:
                recommendations.append({
                    "zone": "ALL",
                    "action": "OPTIMIZE_DISTRIBUTION",
                    "priority": 50,
                    "title": "🔄 OPTIMIZE CROWD DISTRIBUTION",
                    "description": f"Redirect crowd from {overcrowded[0]} to {underutilized[0]}",
                    "reason": "Balance venue load across all zones",
                    "action_type": "cross_zone",
                    "parameters": {
                        "from_zone": overcrowded[0],
                        "to_zone": underutilized[0],
                        "method": "signage_and_staff_guidance"
                    }
                })
        
        except Exception as e:
            logger.error(f"Error generating cross-zone recommendations: {e}")
        
        return recommendations
    
    def _get_entry_gates(self, zone_id: str) -> List[str]:
        """Get entry gate names for zone"""
        gate_map = {
            "ground_floor": ["Gate_A", "Gate_B"],
            "hall": ["Gate_C"],
            "balcony": ["Gate_D"],
            "lobby": ["Gate_E", "Gate_F"],
            "parking": ["Gate_G", "Gate_H"]
        }
        return gate_map.get(zone_id, ["Main_Gate"])
    
    def _get_exit_gates(self, zone_id: str, direction: str = "unknown") -> List[str]:
        """Get exit gate names for zone"""
        exit_map = {
            "ground_floor": ["Exit_A1", "Exit_A2"],
            "hall": ["Exit_B1"],
            "balcony": ["Exit_C1", "Exit_C2"],
            "lobby": ["Exit_D1", "Exit_D2"],
            "parking": ["Exit_E1", "Exit_E2"]
        }
        return exit_map.get(zone_id, ["Main_Exit"])
    
    def _get_least_crowded_zone(self, current_zone: str) -> str:
        """Get the least crowded zone"""
        zones = ["ground_floor", "hall", "balcony", "lobby", "parking"]
        zones.remove(current_zone)
        return zones[0] if zones else "ground_floor"
    
    def execute_recommendation(self, recommendation_id: str, rec_data: Dict) -> bool:
        """Execute a recommended action"""
        try:
            execution = {
                "recommendation_id": recommendation_id,
                "action": rec_data.get('action'),
                "zone": rec_data.get('zone'),
                "executed_at": datetime.now().isoformat(),
                "status": "executed"
            }
            
            self.executed_actions.append(execution)
            
            logger.info(f"Executed recommendation: {rec_data.get('title')}")
            
            # In real system, this would trigger actual gate controls, announcements, etc.
            self._trigger_action(rec_data)
            
            return True
        except Exception as e:
            logger.error(f"Error executing recommendation: {e}")
            return False
    
    def _trigger_action(self, rec_data: Dict):
        """Trigger the actual action (gate control, announcements, etc.)"""
        try:
            action = rec_data.get('action')
            parameters = rec_data.get('parameters', {})
            
            if action == "RESTRICT_ENTRY":
                logger.warning(f"ACTION: Close entry gates {parameters.get('gates')}")
            elif action == "DEPLOY_STAFF":
                logger.warning(f"ACTION: Deploy {parameters.get('staff_count')} staff")
            elif action == "REDIRECT_FLOW":
                logger.info(f"ACTION: Redirect to {parameters.get('redirect_to')}")
            elif action == "ACCELERATE_EXITS":
                logger.warning(f"ACTION: Activate exits {parameters.get('exit_gates')}")
            
        except Exception as e:
            logger.error(f"Error triggering action: {e}")
    
    def get_executed_actions(self, limit: int = 10) -> List[Dict]:
        """Get recently executed actions"""
        return self.executed_actions[-limit:]
    
    def get_recommendation_history(self, zone: str = None) -> Dict:
        """Get recommendation history"""
        if zone:
            return {zone: self.recommendation_history.get(zone, [])}
        return dict(self.recommendation_history)


# Global instance
recommender = CrowdControlRecommender()
