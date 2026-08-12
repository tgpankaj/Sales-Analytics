"""
Report Generation Module
"""

import pandas as pd
import os
from datetime import datetime
from reportlab.lib import colors # type: ignore
from reportlab.lib.pagesizes import letter, A4 # type: ignore
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image # type: ignore
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle # type: ignore
from reportlab.lib.units import inch # type: ignore
from reportlab.lib.enums import TA_CENTER, TA_LEFT # type: ignore
import io
import base64
import json
import logging

logger = logging.getLogger(__name__)

def generate_pdf_report(df, stats, charts=None, filename=None):
    """
    Generate PDF report from data
    
    Args:
        df: DataFrame
        stats: Statistics dictionary
        charts: List of chart images (base64 strings)
        filename: Output filename
    
    Returns:
        bytes: PDF data
    """
    try:
        if filename is None:
            filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        # Create PDF buffer
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#2563EB'),
            alignment=TA_CENTER,
            spaceAfter=30
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#1E293B'),
            spaceAfter=12
        )
        
        elements = []
        
        # Title
        elements.append(Paragraph("DataInsight Report", title_style))
        elements.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 
                                 styles['Normal']))
        elements.append(Spacer(1, 0.5 * inch))
        
        # Dataset Overview
        elements.append(Paragraph("1. Dataset Overview", heading_style))
        overview_data = [
            ['Metric', 'Value'],
            ['Total Rows', str(len(df))],
            ['Total Columns', str(len(df.columns))],
            ['Numeric Columns', str(len(df.select_dtypes(include=['number']).columns))],
            ['Categorical Columns', str(len(df.select_dtypes(include=['object']).columns))],
        ]
        
        if stats and 'missing_values' in stats:
            total_missing = sum(stats['missing_values'].values())
            overview_data.append(['Missing Values', str(total_missing)])
        
        overview_table = Table(overview_data, colWidths=[3*inch, 3*inch])
        overview_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B82F6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0')),
        ]))
        elements.append(overview_table)
        elements.append(Spacer(1, 0.5 * inch))
        
        # Summary Statistics (if available)
        if stats and 'numeric' in stats:
            elements.append(Paragraph("2. Summary Statistics", heading_style))
            
            # Prepare numeric stats table
            stats_data = [['Column', 'Mean', 'Median', 'Std', 'Min', 'Max']]
            for col, stat in list(stats['numeric'].items())[:10]:  # Limit to 10 columns
                stats_data.append([
                    col,
                    f"{stat.get('mean', 0):.2f}",
                    f"{stat.get('50%', 0):.2f}",
                    f"{stat.get('std', 0):.2f}",
                    f"{stat.get('min', 0):.2f}",
                    f"{stat.get('max', 0):.2f}"
                ])
            
            stats_table = Table(stats_data, colWidths=[1.5*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.9*inch])
            stats_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B82F6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0')),
            ]))
            elements.append(stats_table)
            elements.append(Spacer(1, 0.5 * inch))
        
        # Charts
        if charts:
            elements.append(Paragraph("3. Visualizations", heading_style))
            
            for i, chart_data in enumerate(charts):
                if 'image' in chart_data:
                    # Convert base64 to image
                    img_data = base64.b64decode(chart_data['image'])
                    img = Image(io.BytesIO(img_data), width=6*inch, height=4*inch)
                    elements.append(img)
                    if 'title' in chart_data:
                        elements.append(Paragraph(chart_data['title'], styles['Normal']))
                    elements.append(Spacer(1, 0.3 * inch))
        
        # Build PDF
        doc.build(elements)
        pdf_data = buffer.getvalue()
        buffer.close()
        
        return pdf_data
    
    except Exception as e:
        logger.error(f"PDF generation error: {str(e)}")
        return None

def export_to_excel(df, filename=None):
    """
    Export DataFrame to Excel
    
    Args:
        df: DataFrame
        filename: Output filename
    
    Returns:
        bytes: Excel data
    """
    try:
        if filename is None:
            filename = f"data_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Data', index=False)
            
            # Add summary sheet
            summary = pd.DataFrame({
                'Metric': ['Total Rows', 'Total Columns', 'Export Date'],
                'Value': [len(df), len(df.columns), datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
            })
            summary.to_excel(writer, sheet_name='Summary', index=False)
        
        buffer.seek(0)
        return buffer.getvalue()
    
    except Exception as e:
        logger.error(f"Excel export error: {str(e)}")
        return None

def export_to_csv(df, filename=None):
    """
    Export DataFrame to CSV
    
    Args:
        df: DataFrame
        filename: Output filename
    
    Returns:
        bytes: CSV data
    """
    try:
        if filename is None:
            filename = f"data_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return df.to_csv(index=False).encode('utf-8')
    
    except Exception as e:
        logger.error(f"CSV export error: {str(e)}")
        return None