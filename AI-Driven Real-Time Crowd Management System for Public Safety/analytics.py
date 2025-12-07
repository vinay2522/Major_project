"""
Advanced Analytics Module - Predictive analytics and historical analysis
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import numpy as np
from database import db_manager
from config import Config

logger = logging.getLogger(__name__)

class AnalyticsEngine:
    def __init__(self):
        self.prediction_window = 30  # minutes
        self.historical_cache = {}
        
    async def predict_crowd_trend(self, zone: str, minutes_ahead: int = 30) -> Dict:
        """Predict crowd count for a zone X minutes in the future using simple linear regression"""
        try:
            # Get historical data for the past 2 hours
            history = await db_manager.get_zone_history(zone, hours=2)
            
            if len(history) < 10:
                return {
                    "zone": zone,
                    "predicted_count": 0,
                    "confidence": 0,
                    "trend": "insufficient_data"
                }
            
            # Extract timestamps and counts
            timestamps = []
            counts = []
            now = datetime.utcnow()
            
            for record in history:
                try:
                    ts = datetime.fromisoformat(record['timestamp'].replace('Z', '+00:00'))
                    minutes_ago = (now - ts).total_seconds() / 60
                    timestamps.append(minutes_ago)
                    counts.append(record['count'])
                except:
                    continue
            
            if len(timestamps) < 5:
                return {
                    "zone": zone,
                    "predicted_count": counts[-1] if counts else 0,
                    "confidence": 0.3,
                    "trend": "stable"
                }
            
            # Simple linear regression
            x = np.array(timestamps)
            y = np.array(counts)
            
            # Calculate slope and intercept
            n = len(x)
            slope = (n * np.sum(x * y) - np.sum(x) * np.sum(y)) / (n * np.sum(x**2) - np.sum(x)**2)
            intercept = (np.sum(y) - slope * np.sum(x)) / n
            
            # Predict for future time (negative minutes_ago means future)
            predicted_count = int(slope * (-minutes_ahead) + intercept)
            predicted_count = max(0, predicted_count)  # Can't be negative
            
            # Calculate confidence based on data variance
            predictions = slope * x + intercept
            mse = np.mean((y - predictions) ** 2)
            confidence = max(0.3, min(0.95, 1.0 - (mse / (np.mean(y) + 1))))
            
            # Determine trend
            if abs(slope) < 0.1:
                trend = "stable"
            elif slope > 0:
                trend = "increasing"
            else:
                trend = "decreasing"
            
            capacity = Config.ZONE_CAPACITIES.get(zone, 100)
            percentage = (predicted_count / capacity) * 100
            
            return {
                "zone": zone,
                "predicted_count": predicted_count,
                "predicted_time": (datetime.utcnow() + timedelta(minutes=minutes_ahead)).isoformat(),
                "current_count": int(y[-1]) if len(y) > 0 else 0,
                "confidence": round(confidence, 2),
                "trend": trend,
                "slope": round(slope, 3),
                "predicted_percentage": round(percentage, 1),
                "capacity": capacity
            }
            
        except Exception as e:
            logger.error(f"Error predicting trend for {zone}: {e}")
            return {
                "zone": zone,
                "predicted_count": 0,
                "confidence": 0,
                "trend": "error",
                "error": str(e)
            }
    
    async def detect_anomaly(self, zone: str) -> Dict:
        """Detect unusual crowd patterns"""
        try:
            # Get last 1 hour of data
            history = await db_manager.get_zone_history(zone, hours=1)
            
            if len(history) < 20:
                return {"anomaly_detected": False, "reason": "insufficient_data"}
            
            counts = [record['count'] for record in history[-20:]]
            
            # Calculate statistics
            mean = np.mean(counts)
            std = np.std(counts)
            current = counts[-1]
            
            # Z-score based anomaly detection
            if std > 0:
                z_score = abs((current - mean) / std)
                
                if z_score > 2.5:  # More than 2.5 standard deviations
                    return {
                        "anomaly_detected": True,
                        "zone": zone,
                        "current_count": current,
                        "expected_range": f"{int(mean - 2*std)} - {int(mean + 2*std)}",
                        "severity": "high" if z_score > 3 else "medium",
                        "z_score": round(z_score, 2)
                    }
            
            return {"anomaly_detected": False, "zone": zone}
            
        except Exception as e:
            logger.error(f"Error detecting anomaly for {zone}: {e}")
            return {"anomaly_detected": False, "error": str(e)}
    
    async def get_peak_hours_analysis(self, zone: str, days: int = 7) -> Dict:
        """Analyze peak hours for a zone over the past N days"""
        try:
            history = await db_manager.get_zone_history(zone, hours=days * 24)
            
            if not history:
                return {"error": "No data available"}
            
            # Group by hour
            hourly_data = {}
            for record in history:
                try:
                    ts = datetime.fromisoformat(record['timestamp'].replace('Z', '+00:00'))
                    hour = ts.hour
                    if hour not in hourly_data:
                        hourly_data[hour] = []
                    hourly_data[hour].append(record['count'])
                except:
                    continue
            
            # Calculate average per hour
            hourly_averages = {}
            for hour, counts in hourly_data.items():
                hourly_averages[hour] = {
                    "hour": hour,
                    "avg_count": round(np.mean(counts), 1),
                    "max_count": int(np.max(counts)),
                    "min_count": int(np.min(counts))
                }
            
            # Find peak hours
            sorted_hours = sorted(hourly_averages.items(), key=lambda x: x[1]['avg_count'], reverse=True)
            peak_hours = [h[1] for h in sorted_hours[:3]]
            
            return {
                "zone": zone,
                "analysis_period_days": days,
                "peak_hours": peak_hours,
                "hourly_data": list(hourly_averages.values()),
                "busiest_hour": peak_hours[0] if peak_hours else None
            }
            
        except Exception as e:
            logger.error(f"Error analyzing peak hours for {zone}: {e}")
            return {"error": str(e)}
    
    async def get_all_zone_predictions(self, minutes_ahead: int = 30) -> Dict:
        """Get predictions for all zones"""
        predictions = {}
        for zone in Config.ZONE_CAPACITIES.keys():
            predictions[zone] = await self.predict_crowd_trend(zone, minutes_ahead)
        return predictions
    
    async def get_comprehensive_analytics(self, zone: str) -> Dict:
        """Get comprehensive analytics for a zone"""
        try:
            prediction = await self.predict_crowd_trend(zone, 30)
            anomaly = await self.detect_anomaly(zone)
            peak_hours = await self.get_peak_hours_analysis(zone, 7)
            stats = await db_manager.get_zone_statistics(zone, 24)
            
            return {
                "zone": zone,
                "prediction": prediction,
                "anomaly": anomaly,
                "peak_hours": peak_hours,
                "statistics_24h": stats,
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting comprehensive analytics: {e}")
            return {"error": str(e)}

# Global analytics engine instance
analytics_engine = AnalyticsEngine()
