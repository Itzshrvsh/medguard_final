
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.units import inch
import io
from typing import Dict, Any, List

def generate_pdf_report(analysis_data: Dict[str, Any]) -> bytes:
    """
    Generates a professional PDF report from the analysis data using ReportLab.
    Returns the PDF as bytes.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    story = []
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle('CustomTitle', parent=styles['Title'], fontSize=18, spaceAfter=6)
    section_style = ParagraphStyle('Section', parent=styles['Heading2'], fontSize=12, spaceBefore=12, spaceAfter=6, textColor=colors.HexColor('#1a365d'))
    subsection_style = ParagraphStyle('Subsection', parent=styles['Heading3'], fontSize=10, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor('#2c5282'))
    body_style = ParagraphStyle('Body', parent=styles['Normal'], fontSize=9, leading=12)
    bullet_style = ParagraphStyle('Bullet', parent=styles['Normal'], fontSize=9, leftIndent=12, bulletIndent=0)
    risk_high = ParagraphStyle('RiskHigh', parent=styles['Normal'], fontSize=11, textColor=colors.HexColor('#c53030'), fontName='Helvetica-Bold')
    risk_moderate = ParagraphStyle('RiskModerate', parent=styles['Normal'], fontSize=11, textColor=colors.HexColor('#dd6b20'), fontName='Helvetica-Bold')
    risk_low = ParagraphStyle('RiskLow', parent=styles['Normal'], fontSize=11, textColor=colors.HexColor('#2f855a'), fontName='Helvetica-Bold')
    disclaimer_style = ParagraphStyle('Disclaimer', parent=styles['Normal'], fontSize=7, textColor=colors.gray, leading=9)

    # --- Title ---
    story.append(Paragraph("MedGuard Safety Analysis Report", title_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#2b6cb0'), spaceAfter=10))

    # --- Patient Overview ---
    patient = analysis_data.get("patient_overview", {})
    if patient:
        story.append(Paragraph("<b>Patient Overview</b>", section_style))
        
        patient_data = [
            ["Patient ID:", patient.get("patient_id", "N/A")],
            ["Age / Sex:", patient.get("age_sex", "N/A")],
            ["Relevant Conditions:", ", ".join(patient.get("relevant_conditions", [])) or "None"],
        ]
        organ_risks = patient.get("organ_risk_factors", {})
        if organ_risks:
            patient_data.append(["Organ Risk Factors:", ""])
            patient_data.append(["  • Liver:", organ_risks.get("liver", "N/A")])
            patient_data.append(["  • Kidney:", organ_risks.get("kidney", "N/A")])
            patient_data.append(["  • Cardiovascular:", organ_risks.get("cardiovascular", "N/A")])
        
        table = Table(patient_data, colWidths=[1.8*inch, 4.5*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(table)
        story.append(Spacer(1, 8))

    # --- Summary ---
    story.append(Paragraph("<b>Summary</b>", section_style))
    story.append(Paragraph(analysis_data.get("summary", "No summary provided."), body_style))
    story.append(Spacer(1, 8))

    # --- Overall Risk Level ---
    risk_level = analysis_data.get("risk_level", "Unknown")
    risk_style = risk_high if risk_level == "High" else (risk_moderate if risk_level == "Moderate" else risk_low)
    story.append(Paragraph("<b>Overall Risk Level</b>", section_style))
    story.append(Paragraph(f"<b>{risk_level}</b>", risk_style))
    justification = analysis_data.get("risk_justification", "")
    if justification:
        story.append(Paragraph(f"<i>Justification:</i> {justification}", body_style))
    story.append(Spacer(1, 8))

    # --- Key Safety Findings ---
    key_findings = analysis_data.get("key_findings", {})
    if key_findings:
        story.append(Paragraph("<b>Key Safety Findings</b>", section_style))
        
        # Therapeutic Duplication
        td = key_findings.get("therapeutic_duplication", [])
        if td:
            story.append(Paragraph("<i>Therapeutic Duplication</i>", subsection_style))
            for item in td:
                story.append(Paragraph(f"• {item}", bullet_style))
        
        # Dosage & Cumulative Exposure
        dce = key_findings.get("dosage_cumulative_exposure", [])
        if dce:
            story.append(Paragraph("<i>Dosage & Cumulative Exposure</i>", subsection_style))
            for item in dce:
                story.append(Paragraph(f"• {item}", bullet_style))
        
        # Patient-Specific Risks
        psr = key_findings.get("patient_specific_risks", [])
        if psr:
            story.append(Paragraph("<i>Patient-Specific Risks</i>", subsection_style))
            for item in psr:
                story.append(Paragraph(f"• {item}", bullet_style))
        
        # Drug-Drug Interactions
        ddi = key_findings.get("drug_drug_interactions", [])
        if ddi:
            story.append(Paragraph("<i>Drug-Drug Interactions</i>", subsection_style))
            for item in ddi:
                story.append(Paragraph(f"• {item}", bullet_style))
        
        story.append(Spacer(1, 8))

    # --- Clinical Implications ---
    implications = analysis_data.get("clinical_implications", "")
    if implications:
        story.append(Paragraph("<b>Clinical Implications</b>", section_style))
        story.append(Paragraph(implications, body_style))
        story.append(Spacer(1, 8))

    # --- Recommendations ---
    recommendations = analysis_data.get("recommendations", [])
    if recommendations:
        story.append(Paragraph("<b>Recommendations</b>", section_style))
        for rec in recommendations:
            story.append(Paragraph(f"• {rec}", bullet_style))
        story.append(Spacer(1, 8))

    # --- Monitoring Plan ---
    monitoring = analysis_data.get("monitoring_plan", {})
    if monitoring:
        story.append(Paragraph("<b>Monitoring Plan</b>", section_style))
        if monitoring.get("liver"):
            story.append(Paragraph(f"• <b>Liver:</b> {monitoring['liver']}", bullet_style))
        if monitoring.get("kidney"):
            story.append(Paragraph(f"• <b>Kidney:</b> {monitoring['kidney']}", bullet_style))
        if monitoring.get("blood_pressure_other"):
            story.append(Paragraph(f"• <b>Blood Pressure / Other:</b> {monitoring['blood_pressure_other']}", bullet_style))
        story.append(Spacer(1, 8))

    # --- Limitations ---
    limitations = analysis_data.get("limitations", "")
    if limitations:
        story.append(Paragraph("<b>Limitations</b>", section_style))
        story.append(Paragraph(limitations, body_style))
        story.append(Spacer(1, 8))

    # --- Disclaimer ---
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey, spaceBefore=8, spaceAfter=8))
    disclaimer = analysis_data.get("disclaimer", "This report is generated by an AI-assisted clinical decision support system and is intended for informational purposes only. It does not replace professional medical judgment. Consult a qualified healthcare provider before making treatment decisions.")
    story.append(Paragraph(f"<b>DISCLAIMER:</b> {disclaimer}", disclaimer_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

