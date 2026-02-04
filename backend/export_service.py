"""
Export Service
Generate PDF and CSV exports of financial analyses
"""
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
import csv
import io
from typing import Dict, List, Any
from datetime import datetime
import os

class ExportService:
    def __init__(self):
        """Initialize Export Service"""
        # Try to register Arabic font if available
        self.setup_arabic_font()
    
    def setup_arabic_font(self):
        """Setup Arabic font for PDF export"""
        # For now, use default fonts
        # In production, you'd need to download and register an Arabic font
        # Example: DejaVu Sans or Noto Sans Arabic
        try:
            # Check if Arabic font file exists
            arabic_font_path = os.path.join(os.path.dirname(__file__), '..', 'fonts', 'arabic.ttf')
            if os.path.exists(arabic_font_path):
                pdfmetrics.registerFont(TTFont('Arabic', arabic_font_path))
                self.arabic_font = 'Arabic'
            else:
                self.arabic_font = 'Helvetica'  # Fallback
        except:
            self.arabic_font = 'Helvetica'
    
    def export_to_pdf(self, analysis_data: Dict[str, Any], financial_summary: Dict[str, Any],
                     user_name: str = "المستخدم") -> bytes:
        """
        Export analysis to PDF
        
        Args:
            analysis_data: Analysis data dictionary
            financial_summary: Financial summary dictionary
            user_name: User name for header
            
        Returns:
            PDF file as bytes
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72,
                               topMargin=72, bottomMargin=18)
        
        # Container for PDF elements
        elements = []
        
        # Define styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName=self.arabic_font
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=18,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=12,
            spaceBefore=12,
            alignment=TA_RIGHT,
            fontName=self.arabic_font
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=12,
            alignment=TA_RIGHT,
            fontName=self.arabic_font
        )
        
        # Title
        elements.append(Paragraph("تقرير التحليل المالي", title_style))
        elements.append(Paragraph(f"تاريخ التقرير: {datetime.now().strftime('%Y-%m-%d')}", normal_style))
        elements.append(Paragraph(f"المستخدم: {user_name}", normal_style))
        elements.append(Spacer(1, 0.5*inch))
        
        # Basic Metrics
        basic_metrics = financial_summary.get('basic_metrics', {})
        elements.append(Paragraph("المؤشرات الأساسية", heading_style))
        
        metrics_data = [
            ['المؤشر', 'القيمة'],
            ['إجمالي المصاريف', f"{basic_metrics.get('total_expenses', 0):.2f} ريال"],
            ['المتوسط الشهري', f"{basic_metrics.get('monthly_average', 0):.2f} ريال"],
            ['عدد المعاملات', str(basic_metrics.get('expense_count', 0))]
        ]
        
        metrics_table = Table(metrics_data, colWidths=[3*inch, 2*inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), self.arabic_font),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(metrics_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Category Breakdown
        category_breakdown = basic_metrics.get('category_breakdown', {})
        if category_breakdown:
            elements.append(Paragraph("توزيع المصاريف حسب الفئة", heading_style))
            
            category_data = [['الفئة', 'المبلغ (ريال)']]
            for category, amount in sorted(category_breakdown.items(), key=lambda x: x[1], reverse=True):
                category_data.append([category, f"{amount:.2f}"])
            
            category_table = Table(category_data, colWidths=[3*inch, 2*inch])
            category_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), self.arabic_font),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(category_table)
            elements.append(Spacer(1, 0.3*inch))
        
        # Savings Plan
        savings_plan = financial_summary.get('savings_plan', {})
        if savings_plan:
            elements.append(Paragraph("خطة الادخار", heading_style))
            
            plan_data = [
                ['البند', 'القيمة'],
                ['الهدف المالي', savings_plan.get('financial_goal', 'غير محدد')],
                ['مبلغ الهدف', f"{savings_plan.get('goal_amount', 0):.2f} ريال"],
                ['الادخار الشهري المقترح', f"{savings_plan.get('recommended_monthly_savings', 0):.2f} ريال"],
                ['عدد الأشهر المتوقع', f"{savings_plan.get('estimated_months_to_goal', 0):.1f} شهر"]
            ]
            
            plan_table = Table(plan_data, colWidths=[3*inch, 2*inch])
            plan_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), self.arabic_font),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(plan_table)
            elements.append(Spacer(1, 0.3*inch))
        
        # Insights
        insights = financial_summary.get('insights', [])
        if insights:
            elements.append(Paragraph("الرؤى والتوصيات", heading_style))
            for insight in insights:
                elements.append(Paragraph(f"• {insight}", normal_style))
                elements.append(Spacer(1, 0.1*inch))
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        return buffer.read()
    
    def export_to_csv(self, expenses: List[Dict[str, Any]], financial_summary: Dict[str, Any]) -> str:
        """
        Export expenses and summary to CSV
        
        Args:
            expenses: List of expense dictionaries
            financial_summary: Financial summary dictionary
            
        Returns:
            CSV content as string
        """
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header in Arabic (UTF-8 BOM for Excel compatibility)
        output.write('\ufeff')  # UTF-8 BOM
        
        # Summary section
        writer.writerow(['تقرير التحليل المالي'])
        writer.writerow(['تاريخ التقرير', datetime.now().strftime('%Y-%m-%d')])
        writer.writerow([])
        
        basic_metrics = financial_summary.get('basic_metrics', {})
        writer.writerow(['المؤشرات الأساسية'])
        writer.writerow(['إجمالي المصاريف', f"{basic_metrics.get('total_expenses', 0):.2f}"])
        writer.writerow(['المتوسط الشهري', f"{basic_metrics.get('monthly_average', 0):.2f}"])
        writer.writerow(['عدد المعاملات', basic_metrics.get('expense_count', 0)])
        writer.writerow([])
        
        # Category breakdown
        category_breakdown = basic_metrics.get('category_breakdown', {})
        if category_breakdown:
            writer.writerow(['توزيع المصاريف حسب الفئة'])
            writer.writerow(['الفئة', 'المبلغ (ريال)'])
            for category, amount in sorted(category_breakdown.items(), key=lambda x: x[1], reverse=True):
                writer.writerow([category, f"{amount:.2f}"])
            writer.writerow([])
        
        # Expenses details
        writer.writerow(['تفاصيل المصاريف'])
        writer.writerow(['التاريخ', 'المبلغ', 'الفئة', 'الوصف'])
        
        for expense in expenses:
            writer.writerow([
                expense.get('date', ''),
                f"{expense.get('amount', 0):.2f}",
                expense.get('category', ''),
                expense.get('description', '')
            ])
        
        output.seek(0)
        return output.getvalue()

