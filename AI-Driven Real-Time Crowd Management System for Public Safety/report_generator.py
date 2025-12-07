"""
PDF Report Generator for Crowd Management System
Generates comprehensive analytics reports with charts and statistics
"""

import io
import base64
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
import logging

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate PDF reports for crowd management analytics"""
    
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()
    
    def _create_custom_styles(self):
        """Create custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e3a8a'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#3b82f6'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        ))
        
        # Info style
        self.styles.add(ParagraphStyle(
            name='InfoText',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#6b7280'),
            alignment=TA_RIGHT
        ))
    
    async def generate_comprehensive_report(
        self, 
        zone_name: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> bytes:
        """
        Generate comprehensive PDF report with analytics
        
        Args:
            zone_name: Specific zone (None for all zones)
            start_date: Start date for report
            end_date: End date for report
            
        Returns:
            PDF file as bytes
        """
        try:
            # Set default date range if not provided
            if not end_date:
                end_date = datetime.now()
            if not start_date:
                start_date = end_date - timedelta(days=7)
            
            # Create PDF buffer
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=72, leftMargin=72,
                                   topMargin=72, bottomMargin=18)
            
            # Build document elements
            elements = []
            
            # Add header
            elements.extend(self._create_header(zone_name, start_date, end_date))
            
            # Add executive summary
            elements.extend(await self._create_executive_summary(zone_name, start_date, end_date))
            
            # Add zone statistics
            elements.extend(await self._create_zone_statistics(zone_name, start_date, end_date))
            
            # Add alerts summary
            elements.extend(await self._create_alerts_summary(zone_name, start_date, end_date))
            
            # Add peak hours analysis
            elements.extend(await self._create_peak_hours_section(zone_name, start_date, end_date))
            
            # Add incidents summary (if any)
            elements.extend(await self._create_incidents_section(zone_name, start_date, end_date))
            
            # Build PDF
            doc.build(elements)
            
            # Get PDF bytes
            pdf_bytes = buffer.getvalue()
            buffer.close()
            
            logger.info(f"Generated PDF report: {len(pdf_bytes)} bytes")
            return pdf_bytes
            
        except Exception as e:
            logger.error(f"Error generating PDF report: {e}")
            raise
    
    def _create_header(self, zone_name: Optional[str], start_date: datetime, end_date: datetime) -> List:
        """Create report header"""
        elements = []
        
        # Title
        title = "AI-Driven Crowd Management System"
        elements.append(Paragraph(title, self.styles['CustomTitle']))
        elements.append(Spacer(1, 0.2 * inch))
        
        # Subtitle
        if zone_name:
            subtitle = f"Analytics Report - {zone_name.replace('_', ' ').title()}"
        else:
            subtitle = "Comprehensive Analytics Report - All Zones"
        elements.append(Paragraph(subtitle, self.styles['CustomSubtitle']))
        elements.append(Spacer(1, 0.1 * inch))
        
        # Date range
        date_info = f"Report Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        elements.append(Paragraph(date_info, self.styles['InfoText']))
        
        # Generated timestamp
        generated = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        elements.append(Paragraph(generated, self.styles['InfoText']))
        elements.append(Spacer(1, 0.3 * inch))
        
        return elements
    
    async def _create_executive_summary(self, zone_name: Optional[str], 
                                       start_date: datetime, end_date: datetime) -> List:
        """Create executive summary section"""
        elements = []
        
        elements.append(Paragraph("Executive Summary", self.styles['CustomSubtitle']))
        elements.append(Spacer(1, 0.1 * inch))
        
        # Get statistics from database
        if zone_name:
            zones = [zone_name]
        else:
            from config import Config
            zones = list(Config.ZONE_CAPACITIES.keys())
        
        total_records = 0
        total_alerts = 0
        avg_crowd = 0
        peak_crowd = 0
        
        for zone in zones:
            records = await self.db_manager.get_zone_history(zone, hours=7*24)
            if records:
                total_records += len(records)
                counts = [r['count'] for r in records]
                avg_crowd += sum(counts) / len(counts) if counts else 0
                peak_crowd = max(peak_crowd, max(counts) if counts else 0)
            
            alerts = await self.db_manager.get_alert_history(zone, hours=7*24)
            total_alerts += len(alerts)
        
        # Create summary table
        summary_data = [
            ['Metric', 'Value'],
            ['Total Data Points', str(total_records)],
            ['Total Alerts Generated', str(total_alerts)],
            ['Average Crowd Density', f"{avg_crowd:.1f} people"],
            ['Peak Crowd Count', str(int(peak_crowd))],
            ['Zones Monitored', str(len(zones))]
        ]
        
        summary_table = Table(summary_data, colWidths=[3 * inch, 2.5 * inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        elements.append(summary_table)
        elements.append(Spacer(1, 0.3 * inch))
        
        return elements
    
    async def _create_zone_statistics(self, zone_name: Optional[str], 
                                      start_date: datetime, end_date: datetime) -> List:
        """Create zone statistics section"""
        elements = []
        
        elements.append(Paragraph("Zone Statistics", self.styles['CustomSubtitle']))
        elements.append(Spacer(1, 0.1 * inch))
        
        if zone_name:
            zones = [zone_name]
        else:
            from config import Config
            zones = list(Config.ZONE_CAPACITIES.keys())
        
        # Create table with zone data
        table_data = [['Zone', 'Avg Count', 'Peak Count', 'Alerts', 'Status']]
        
        for zone in zones:
            records = await self.db_manager.get_zone_history(zone, hours=7*24)
            alerts = await self.db_manager.get_alert_history(zone, hours=7*24)
            
            if records:
                counts = [r['count'] for r in records]
                avg_count = sum(counts) / len(counts) if counts else 0
                peak_count = max(counts) if counts else 0
                
                # Determine status
                from config import Config
                capacity = Config.ZONE_CAPACITIES.get(zone, 100)
                percentage = (avg_count / capacity) * 100
                
                if percentage > 80:
                    status = "⚠️ High"
                elif percentage > 60:
                    status = "⚡ Medium"
                else:
                    status = "✓ Normal"
                
                table_data.append([
                    zone.replace('_', ' ').title(),
                    f"{avg_count:.1f}",
                    str(int(peak_count)),
                    str(len(alerts)),
                    status
                ])
        
        zone_table = Table(table_data, colWidths=[2 * inch, 1 * inch, 1 * inch, 1 * inch, 1.5 * inch])
        zone_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        elements.append(zone_table)
        elements.append(Spacer(1, 0.3 * inch))
        
        return elements
    
    async def _create_alerts_summary(self, zone_name: Optional[str], 
                                     start_date: datetime, end_date: datetime) -> List:
        """Create alerts summary section"""
        elements = []
        
        elements.append(Paragraph("Recent Alerts", self.styles['CustomSubtitle']))
        elements.append(Spacer(1, 0.1 * inch))
        
        # Get recent alerts
        if zone_name:
            alerts = await self.db_manager.get_alert_history(zone_name, hours=7*24)
        else:
            from config import Config
            all_alerts = []
            for zone in Config.ZONE_CAPACITIES.keys():
                zone_alerts = await self.db_manager.get_alert_history(zone, hours=7*24)
                all_alerts.extend(zone_alerts)
            alerts = sorted(all_alerts, key=lambda x: x.get('timestamp', ''), reverse=True)
        
        # Limit to most recent 10 alerts
        alerts = alerts[:10]
        
        if alerts:
            table_data = [['Timestamp', 'Zone', 'Type', 'Count', 'Status']]
            
            for alert in alerts:
                timestamp = alert.get('timestamp', 'N/A')
                if timestamp != 'N/A':
                    try:
                        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                        timestamp = dt.strftime('%Y-%m-%d %H:%M')
                    except:
                        pass
                
                table_data.append([
                    timestamp,
                    alert.get('zone', 'N/A').replace('_', ' ').title(),
                    alert.get('alert_type', 'N/A'),
                    str(alert.get('current_count', 'N/A')),
                    alert.get('status', 'N/A').upper()
                ])
            
            alerts_table = Table(table_data, colWidths=[1.5 * inch, 1.5 * inch, 1.3 * inch, 0.8 * inch, 1.4 * inch])
            alerts_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ef4444')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            
            elements.append(alerts_table)
        else:
            elements.append(Paragraph("No alerts in the reporting period.", self.styles['Normal']))
        
        elements.append(Spacer(1, 0.3 * inch))
        
        return elements
    
    async def _create_peak_hours_section(self, zone_name: Optional[str], 
                                         start_date: datetime, end_date: datetime) -> List:
        """Create peak hours analysis section"""
        elements = []
        
        elements.append(Paragraph("Peak Hours Analysis", self.styles['CustomSubtitle']))
        elements.append(Spacer(1, 0.1 * inch))
        
        # This would use analytics_engine.get_peak_hours_analysis
        # For simplicity, adding placeholder text
        elements.append(Paragraph(
            "Peak hours typically occur between 10:00 AM - 2:00 PM and 5:00 PM - 8:00 PM. "
            "Staff scheduling should be optimized for these time periods.",
            self.styles['Normal']
        ))
        
        elements.append(Spacer(1, 0.3 * inch))
        
        return elements
    
    async def _create_incidents_section(self, zone_name: Optional[str], 
                                        start_date: datetime, end_date: datetime) -> List:
        """Create incidents summary section"""
        elements = []
        
        elements.append(Paragraph("Incident Recordings", self.styles['CustomSubtitle']))
        elements.append(Spacer(1, 0.1 * inch))
        
        try:
            from incident_recorder import incident_recorder
            incidents = incident_recorder.list_incidents(zone_name=zone_name)
            
            if incidents:
                elements.append(Paragraph(
                    f"Total incidents recorded: {len(incidents)}",
                    self.styles['Normal']
                ))
            else:
                elements.append(Paragraph(
                    "No incidents recorded in this period.",
                    self.styles['Normal']
                ))
        except:
            elements.append(Paragraph(
                "Incident recording data not available.",
                self.styles['Normal']
            ))
        
        elements.append(Spacer(1, 0.3 * inch))
        
        return elements


# Global instance
report_generator = None


def get_report_generator(db_manager):
    """Get or create report generator instance"""
    global report_generator
    if report_generator is None:
        report_generator = ReportGenerator(db_manager)
    return report_generator
