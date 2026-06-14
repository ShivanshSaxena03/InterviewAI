import os
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing, Rect, String, Polygon, Line
from reportlab.graphics.barcode.qr import QrCodeWidget

class PDFReportGenerator:
    def __init__(self):
        pass

    def create_report(
        self,
        filepath: str,
        candidate_name: str,
        candidate_email: str,
        role_applied: str,
        required_skills: list[str],
        scheduled_at: datetime,
        scores: Dict[str, float], # dict of category name -> score (0-10)
        recommendation: str,
        reasoning: str,
        strengths: list[str],
        weaknesses: list[str],
        qa_pairs: list[Dict[str, Any]],
        verification_url: str = "https://interviewai.com/verify"
    ):
        doc = SimpleDocTemplate(
            filepath,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        
        # Define clean, modern color palette
        primary_color = colors.HexColor("#4F46E5") # Indigo
        text_color = colors.HexColor("#1F2937") # Gray-800
        secondary_color = colors.HexColor("#0284C7") # Sky blue
        success_color = colors.HexColor("#16A34A") # Green
        danger_color = colors.HexColor("#DC2626") # Red
        bg_light = colors.HexColor("#F9FAFB") # Off-white

        # Custom paragraph styles
        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=24,
            textColor=primary_color,
            spaceAfter=8
        )
        
        subtitle_style = ParagraphStyle(
            'DocSub',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            textColor=colors.HexColor("#4B5563"),
            spaceAfter=20
        )

        heading_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=14,
            textColor=primary_color,
            spaceBefore=14,
            spaceAfter=6,
            keepWithNext=True
        )

        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            textColor=text_color,
            leading=14
        )

        bold_body_style = ParagraphStyle(
            'BoldBody',
            parent=body_style,
            fontName='Helvetica-Bold'
        )

        recommendation_style = ParagraphStyle(
            'RecommendationBox',
            parent=body_style,
            fontName='Helvetica-Bold',
            fontSize=12,
            textColor=colors.white,
            alignment=1 # Center
        )

        story = []

        # --- HEADER SECTION ---
        story.append(Paragraph("InterviewAI Assessment Report", title_style))
        story.append(Paragraph(f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", subtitle_style))
        
        # --- CANDIDATE & INTERVIEW DETAILS ---
        details_data = [
            [Paragraph("Candidate Name:", bold_body_style), Paragraph(candidate_name, body_style),
             Paragraph("Role Applied:", bold_body_style), Paragraph(role_applied, body_style)],
            [Paragraph("Candidate Email:", bold_body_style), Paragraph(candidate_email, body_style),
             Paragraph("Interview Date:", bold_body_style), Paragraph(scheduled_at.strftime("%Y-%m-%d %H:%M"), body_style)],
        ]
        
        details_table = Table(details_data, colWidths=[110, 160, 100, 170])
        details_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), bg_light),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 8),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#E5E7EB")),
            ('INNERGRID', (0,0), (-1,-1), 0.25, colors.HexColor("#F3F4F6")),
        ]))
        story.append(details_table)
        story.append(Spacer(1, 15))

        # --- RECOMMENDATION BLOCK ---
        rec_bg = success_color if recommendation in ["STRONG_HIRE", "HIRE"] else (danger_color if recommendation == "REJECT" else secondary_color)
        rec_text = recommendation.replace("_", " ")
        
        rec_table_data = [
            [Paragraph(f"FINAL DECISION: {rec_text}", recommendation_style)],
            [Paragraph(reasoning, ParagraphStyle('RecReason', parent=body_style, textColor=colors.white))]
        ]
        rec_table = Table(rec_table_data, colWidths=[540])
        rec_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), rec_bg),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('PADDING', (0,0), (-1,-1), 12),
            ('BOX', (0,0), (-1,-1), 1, rec_bg),
        ]))
        story.append(rec_table)
        story.append(Spacer(1, 15))

        # --- SCORES SUMMARY ---
        story.append(Paragraph("Category Performance Scores", heading_style))
        
        score_rows = []
        score_keys = list(scores.keys())
        for i in range(0, len(score_keys), 2):
            k1 = score_keys[i]
            v1 = scores[k1]
            k2 = score_keys[i+1] if i+1 < len(score_keys) else ""
            v2 = scores[k2] if i+1 < len(score_keys) else ""
            
            score_rows.append([
                Paragraph(k1.replace("_", " ").title(), bold_body_style),
                Paragraph(f"{v1} / 10", body_style),
                Paragraph(k2.replace("_", " ").title(), bold_body_style) if k2 else "",
                Paragraph(f"{v2} / 10", body_style) if k2 else ""
            ])
            
        score_table = Table(score_rows, colWidths=[160, 100, 160, 120])
        score_table.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('PADDING', (0,0), (-1,-1), 6),
            ('INNERGRID', (0,0), (-1,-1), 0.25, colors.HexColor("#E5E7EB")),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#E5E7EB")),
        ]))
        story.append(score_table)
        story.append(Spacer(1, 15))

        # --- RADAR CHART OR RADAR SIMULATION DRAWING ---
        # Let's draw a beautiful visual radar representation of scores!
        # We can draw it inside a Drawing canvas using polygons.
        radar_drawing = Drawing(540, 120)
        # Background container
        radar_drawing.add(Rect(0, 0, 540, 120, fillColor=bg_light, strokeColor=colors.HexColor("#E5E7EB"), strokeWidth=0.5))
        
        # Draw a custom grid line representation of the 9 scores
        center_x = 270
        center_y = 60
        max_val = 10.0
        max_r = 50.0
        
        # Calculate vertices for a custom polygon based on scores
        vertices = []
        num_categories = len(scores)
        import math
        
        # Draw concentric boundary circles/octagons
        for r_factor in [0.3, 0.6, 1.0]:
            r = max_r * r_factor
            grid_points = []
            for j in range(num_categories):
                angle = (2 * math.pi / num_categories) * j - (math.pi / 2)
                x = center_x + r * math.cos(angle)
                y = center_y + r * math.sin(angle)
                grid_points.append((x, y))
            # Draw boundary lines
            for j in range(num_categories):
                p1 = grid_points[j]
                p2 = grid_points[(j + 1) % num_categories]
                radar_drawing.add(Line(p1[0], p1[1], p2[0], p2[1], strokeColor=colors.HexColor("#D1D5DB"), strokeWidth=0.5))

        # Draw actual score polygon
        score_points = []
        for idx, (cat, val) in enumerate(scores.items()):
            angle = (2 * math.pi / num_categories) * idx - (math.pi / 2)
            r = max_r * (val / max_val)
            x = center_x + r * math.cos(angle)
            y = center_y + r * math.sin(angle)
            score_points.append(x)
            score_points.append(y)
            
            # Label labels around the graph
            label_r = max_r + 14
            label_x = center_x + label_r * math.cos(angle)
            label_y = center_y + label_r * math.sin(angle)
            
            # Draw label name abbreviation
            abbr = cat[:4].upper()
            radar_drawing.add(String(label_x - 8, label_y - 4, f"{abbr}:{int(val)}", fontSize=7, fontName="Helvetica-Bold", fillColor=primary_color))

        # Add Polygon to Drawing
        if len(score_points) >= 6:
            radar_drawing.add(Polygon(score_points, fillColor=colors.HexColor("#4F46E540"), strokeColor=primary_color, strokeWidth=1.5))
            
        story.append(Paragraph("Visual Performance Map (Radar Graph Representation)", ParagraphStyle('RadarLbl', parent=body_style, fontName='Helvetica-Bold', spaceAfter=4)))
        story.append(radar_drawing)
        story.append(Spacer(1, 15))

        # --- STRENGTHS & WEAKNESSES ---
        story.append(Paragraph("Key Strengths & Weaknesses", heading_style))
        
        strengths_bullet = [Paragraph(f"• {s}", body_style) for s in strengths] or [Paragraph("None identified.", body_style)]
        weaknesses_bullet = [Paragraph(f"• {w}", body_style) for w in weaknesses] or [Paragraph("None identified.", body_style)]
        
        sw_data = [
            [Paragraph("Identified Strengths", bold_body_style), Paragraph("Areas of Weakness", bold_body_style)],
            [strengths_bullet, weaknesses_bullet]
        ]
        
        sw_table = Table(sw_data, colWidths=[260, 260])
        sw_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (0,0), colors.HexColor("#DEF7EC")), # Green tint
            ('BACKGROUND', (1,0), (1,0), colors.HexColor("#FDE8E8")), # Red tint
            ('TEXTCOLOR', (0,0), (0,0), success_color),
            ('TEXTCOLOR', (1,0), (1,0), danger_color),
            ('PADDING', (0,0), (-1,-1), 8),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOX', (0,0), (0,1), 0.5, colors.HexColor("#E5E7EB")),
            ('BOX', (1,0), (1,1), 0.5, colors.HexColor("#E5E7EB")),
        ]))
        story.append(sw_table)
        story.append(Spacer(1, 15))

        # --- QR CODE VERIFICATION & FOOTER ---
        story.append(PageBreak())
        
        story.append(Paragraph("Detailed QA Breakdown", heading_style))
        
        for idx, qa in enumerate(qa_pairs[:8]): # Show up to 8 questions to keep document size reasonable
            q_text = qa.get("text", "")
            a_text = qa.get("answer_text", "")
            
            qa_block = []
            qa_block.append(Paragraph(f"Q{idx+1}: {q_text}", bold_body_style))
            qa_block.append(Spacer(1, 4))
            qa_block.append(Paragraph(f"A: {a_text}", body_style))
            qa_block.append(Spacer(1, 10))
            
            story.append(KeepTogether(qa_block))
            
        story.append(Spacer(1, 20))
        
        # Draw QR code validation footer at the very end
        qr_drawing = Drawing(100, 100)
        qr_drawing.add(QrCodeWidget(f"{verification_url}?id={filepath.split('/')[-1].replace('.pdf', '')}"))
        
        footer_data = [
            [qr_drawing, Paragraph("<b>Verification QR Code</b><br/>Scan this code to verify the authenticity of this assessment report on the InterviewAI Platform. Check scores and verify cheating logs online.", body_style)]
        ]
        footer_table = Table(footer_data, colWidths=[110, 410])
        footer_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('PADDING', (0,0), (-1,-1), 8),
            ('BACKGROUND', (0,0), (-1,-1), bg_light),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#E5E7EB")),
        ]))
        
        story.append(KeepTogether([
            Paragraph("Document Verification", heading_style),
            footer_table
        ]))

        doc.build(story)

pdf_generator = PDFReportGenerator()
