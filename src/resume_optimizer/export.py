"""
Export utilities for Resume Optimization Platform
"""
from pathlib import Path
from typing import Dict, Any
import json
from datetime import datetime


class ResumeExporter:
    """Export optimized resumes to various formats"""
    
    def __init__(self):
        self.output_dir = Path("outputs")
        self.output_dir.mkdir(exist_ok=True)

    def export_to_text(self, optimized_resume: Dict[str, Any], filename: str = None) -> str:
        """Export optimized resume to plain text"""
        if not filename:
            role = optimized_resume.get('target_role', 'optimized').lower().replace(' ', '_')
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"optimized_resume_{role}_{timestamp}.txt"
        
        content_data = optimized_resume.get('optimized_content', '')
        content = content_data.get('text', '') if isinstance(content_data, dict) else content_data
        
        file_path = self.output_dir / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return str(file_path)

    def export_to_markdown(self, optimized_resume: Dict[str, Any], filename: str = None) -> str:
        """Export optimized resume to Markdown"""
        if not filename:
            role = optimized_resume.get('target_role', 'optimized').lower().replace(' ', '_')
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"optimized_resume_{role}_{timestamp}.md"
        
        content_data = optimized_resume.get('optimized_content', '')
        content = content_data.get('text', '') if isinstance(content_data, dict) else content_data
        
        markdown_content = self._convert_to_markdown(content)
        file_path = self.output_dir / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        return str(file_path)

    def export_to_html(self, optimized_resume: Dict[str, Any], filename: str = None) -> str:
        """Export optimized resume to HTML"""
        if not filename:
            role = optimized_resume.get('target_role', 'optimized').lower().replace(' ', '_')
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"optimized_resume_{role}_{timestamp}.html"
        
        content_data = optimized_resume.get('optimized_content', {})
        if isinstance(content_data, dict) and content_data.get('html'):
            html_content = content_data.get('html')
        else:
            content = content_data
            html_content = self._convert_to_html(content, optimized_resume.get('target_role', 'Optimized Resume'))
        
        file_path = self.output_dir / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        return str(file_path)
    
    def export_to_pdf(self, optimized_resume: Dict[str, Any], filename: str = None) -> str:
        """Export optimized resume to professional PDF format using ReportLab"""
        
        if not filename:
            role = optimized_resume.get('target_role', 'optimized').lower().replace(' ', '_')
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"optimized_resume_{role}_{timestamp}.pdf"
        
        content = optimized_resume.get('optimized_content', '')
        # Handle case where content might be nested JSON string (common with our current LLM client)
        if isinstance(content, str) and content.strip().startswith('{'):
            try:
                content_json = json.loads(content)
                # If it's the structured JSON we want, we should handle it specially
                # But for now we'll fall back to the raw content or use a specialized helper
            except:
                pass
                
        file_path = self.output_dir / filename
        
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
            from reportlab.lib.enums import TA_CENTER, TA_LEFT
            
            doc = SimpleDocTemplate(str(file_path), pagesize=letter, topMargin=50)
            styles = getSampleStyleSheet()
            story = []
            
            # Custom Styles
            title_style = ParagraphStyle(
                'ResumeTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=12,
                textColor=colors.HexColor("#2C3E50"),
                alignment=TA_CENTER
            )
            
            header_style = ParagraphStyle(
                'SectionHeader',
                parent=styles['Heading2'],
                fontSize=14,
                spaceBefore=12,
                spaceAfter=6,
                textColor=colors.HexColor("#2980B9"),
                borderPadding=2,
                borderWidth=0,
                borderTop=False,
                borderBottom=True,
                borderColor=colors.HexColor("#BDC3C7")
            )
            
            contact_style = ParagraphStyle(
                'ContactInfo',
                parent=styles['Normal'],
                fontSize=10,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#7F8C8D")
            )
            
            body_style = ParagraphStyle(
                'BodyText',
                parent=styles['Normal'],
                fontSize=11,
                leading=14,
                spaceBefore=4,
                spaceAfter=4
            )
            
            bullet_style = ParagraphStyle(
                'BulletPoint',
                parent=styles['Normal'],
                fontSize=11,
                leading=14,
                leftIndent=20,
                firstLineIndent=0,
                spaceBefore=2,
                bulletIndent=10
            )

            # Check if content is actually a JSON string from ResumeForge-X
            try:
                data = json.loads(content)
                if isinstance(data, dict) and "name" in data:
                    # Professional Layout from Structured JSON
                    story.append(Paragraph(data.get("name", "Resume").upper(), title_style))
                    
                    # Contact Line
                    contact_parts = []
                    if data.get("email"): contact_parts.append(data.get("email"))
                    if data.get("phone"): contact_parts.append(data.get("phone"))
                    if data.get("location"): contact_parts.append(data.get("location"))
                    if data.get("linkedin"): contact_parts.append(data.get("linkedin"))
                    
                    story.append(Paragraph(" | ".join(contact_parts), contact_style))
                    story.append(Spacer(1, 15))
                    
                    # Profile/Summary
                    if data.get("summary"):
                        story.append(Paragraph("SUMMARY", header_style))
                        story.append(Paragraph(data["summary"], body_style))
                        story.append(Spacer(1, 10))
                        
                    # Experience
                    if data.get("experience"):
                        story.append(Paragraph("EXPERIENCE", header_style))
                        for exp in data["experience"]:
                            exp_header = f"<b>{exp.get('title')}</b> at {exp.get('company')}"
                            if exp.get('dates'):
                                exp_header += f"<br/><font color='#7F8C8D'>{exp.get('dates')}</font>"
                            story.append(Paragraph(exp_header, body_style))
                            for bullet in exp.get("bullets", []):
                                story.append(Paragraph(f"&bull; {bullet}", bullet_style))
                            story.append(Spacer(1, 8))
                            
                    # Skills
                    skills = data.get("skills", {})
                    if skills:
                        story.append(Paragraph("SKILLS", header_style))
                        if isinstance(skills, dict):
                            for cat, items in skills.items():
                                if items:
                                    story.append(Paragraph(f"<b>{cat.capitalize()}:</b> {', '.join(items)}", body_style))
                        elif isinstance(skills, list):
                            story.append(Paragraph(", ".join(skills), body_style))
                        story.append(Spacer(1, 10))

                    # Education
                    if data.get("education"):
                        story.append(Paragraph("EDUCATION", header_style))
                        for edu in data["education"]:
                            edu_text = f"<b>{edu.get('degree')}</b>, {edu.get('school')}"
                            if edu.get('year'):
                                edu_text += f" ({edu.get('year')})"
                            story.append(Paragraph(edu_text, body_style))
                    
                    doc.build(story)
                    return str(file_path)
            except:
                # Fallback to plain text processing if not structured JSON
                lines = content.split('\n')
                for line in lines:
                    line = line.strip()
                    if not line:
                        story.append(Spacer(1, 6))
                    elif line.isupper() and len(line) < 50:
                        story.append(Paragraph(line, header_style))
                    elif line.startswith('-') or line.startswith('•'):
                        story.append(Paragraph(f"&bull; {line[1:].strip()}", bullet_style))
                    elif '|' in line and ('Email:' in line or '@' in line):
                        story.append(Paragraph(line, contact_style))
                    else:
                        story.append(Paragraph(line, body_style))
                
                doc.build(story)
                return str(file_path)
                
        except ImportError:
            print("❌ reportlab not found. PDF export skipped.")
            return ""
        except Exception as e:
            print(f"❌ Error generating PDF: {e}")
            return ""

    def export_analysis_report(self, analysis: Dict[str, Any], filename: str = None) -> str:
        """Export detailed analysis report to text file"""
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"resume_analysis_report_{timestamp}.txt"
        
        # Generate comprehensive report
        report = self._generate_analysis_report(analysis)
        
        file_path = self.output_dir / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        return str(file_path)
    
    def _convert_to_markdown(self, content: str) -> str:
        """Convert plain text or JSON to Markdown format"""
        # Check if content is JSON
        try:
            data = json.loads(content)
            if isinstance(data, dict) and "name" in data:
                md = f"# {data.get('name')}\n\n"
                contact = []
                if data.get('email'): contact.append(data['email'])
                if data.get('phone'): contact.append(data['phone'])
                if data.get('linkedin'): contact.append(data['linkedin'])
                md += " | ".join(contact) + "\n\n"
                
                if data.get('summary'):
                    md += f"## SUMMARY\n\n{data['summary']}\n\n"
                
                if data.get('experience'):
                    md += "## EXPERIENCE\n\n"
                    for exp in data['experience']:
                        md += f"### {exp.get('title')} | {exp.get('company')} | {exp.get('dates')}\n"
                        for b in exp.get('bullets', []):
                            md += f"- {b}\n"
                        md += "\n"
                
                if data.get('skills'):
                    md += "## SKILLS\n\n"
                    skills = data['skills']
                    if isinstance(skills, dict):
                        for c, items in skills.items():
                            md += f"**{c.capitalize()}:** {', '.join(items)}\n\n"
                
                return md
        except:
            pass

        lines = content.split('\n')
        markdown_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                markdown_lines.append('')
            elif line.isupper() and len(line) < 50:
                # Likely a header
                markdown_lines.append(f"## {line}")
                markdown_lines.append('')
            elif line.startswith('-'):
                # Bullet point
                markdown_lines.append(line)
            elif '|' in line and 'Email:' in line:
                # Contact info line
                markdown_lines.append(f"### {line}")
            else:
                # Regular text
                markdown_lines.append(line)
        
        return '\n'.join(markdown_lines)
    
    def _convert_to_html(self, content: str, title: str) -> str:
        """Convert content to HTML format"""
        # Check if content is JSON
        try:
            data = json.loads(content)
            if isinstance(data, dict) and "name" in data:
                # Premium HTML Template
                html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 850px; margin: 40px auto; color: #333; line-height: 1.6; }}
        header {{ text-align: center; margin-bottom: 30px; border-bottom: 3px solid #007bff; padding-bottom: 20px; }}
        h1 {{ margin: 0; color: #007bff; font-size: 32px; }}
        .contact {{ color: #666; font-size: 14px; margin-top: 10px; }}
        h2 {{ color: #007bff; border-bottom: 1px solid #ddd; padding-bottom: 5px; margin-top: 25px; }}
        .job {{ margin-bottom: 20px; }}
        .job-header {{ display: flex; justify-content: space-between; font-weight: bold; margin-bottom: 5px; }}
        ul {{ padding-left: 20px; }}
        li {{ margin-bottom: 5px; }}
        .skills-cat {{ font-weight: bold; }}
    </style>
</head>
<body>
    <header>
        <h1>{data.get('name', '').upper()}</h1>
        <div class="contact">
            {data.get('email', '')} | {data.get('phone', '')} | {data.get('location', '')}<br/>
            {data.get('linkedin', '')}
        </div>
    </header>
    
    {(f'<section><h2>SUMMARY</h2><p>{data["summary"]}</p></section>' if data.get('summary') else '')}
    
    <section>
        <h2>EXPERIENCE</h2>
        {"".join([f'<div class="job"><div class="job-header"><span>{j.get("title")} | {j.get("company")}</span><span>{j.get("dates")}</span></div><ul>' + "".join([f'<li>{b}</li>' for b in j.get('bullets', [])]) + '</ul></div>' for j in data.get('experience', [])])}
    </section>
    
    <section>
        <h2>SKILLS</h2>
        <p>{"<br/>".join([f'<span class="skills-cat">{k.capitalize()}:</span> {", ".join(v)}' for k,v in data.get("skills", {}).items() if isinstance(v, list)])}</p>
    </section>
    
    <section>
        <h2>EDUCATION</h2>
        {"".join([f'<p><strong>{e.get("degree")}</strong>, {e.get("school")} ({e.get("year")})</p>' for e in data.get('education', [])])}
    </section>
</body>
</html>"""
                return html
        except:
            pass

        lines = content.split('\n')
        html_lines = []
        
        # Start HTML document
        html_lines.append('<!DOCTYPE html>')
        html_lines.append('<html lang="en">')
        html_lines.append('<head>')
        html_lines.append('    <meta charset="UTF-8">')
        html_lines.append('    <meta name="viewport" content="width=device-width, initial-scale=1.0">')
        html_lines.append(f'    <title>{title}</title>')
        html_lines.append('    <style>')
        html_lines.append('        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }')
        html_lines.append('        h1 { color: #333; border-bottom: 2px solid #333; }')
        html_lines.append('        h2 { color: #555; border-bottom: 1px solid #555; }')
        html_lines.append('        h3 { color: #666; }')
        html_lines.append('        .contact { background: #f5f5f5; padding: 15px; border-radius: 5px; margin-bottom: 20px; }')
        html_lines.append('        .section { margin-bottom: 25px; }')
        html_lines.append('        ul { margin-left: 20px; }')
        html_lines.append('        li { margin-bottom: 5px; }')
        html_lines.append('    </style>')
        html_lines.append('</head>')
        html_lines.append('<body>')
        
        # Convert content
        current_section = None
        for line in lines:
            line = line.strip()
            if not line:
                html_lines.append('<br>')
            elif line.isupper() and len(line) < 50:
                # Header
                if current_section:
                    html_lines.append('</div>')
                html_lines.append(f'<div class="section">')
                html_lines.append(f'<h2>{line}</h2>')
                current_section = True
            elif '|' in line and 'Email:' in line:
                # Contact info
                html_lines.append('<div class="contact">')
                html_lines.append(f'<h3>{line}</h3>')
                html_lines.append('</div>')
            elif line.startswith('-'):
                # Bullet point
                html_lines.append(f'<li>{line[1:].strip()}</li>')
            else:
                # Regular text
                if line and not line.startswith('-'):
                    html_lines.append(f'<p>{line}</p>')
        
        # Close HTML document
        if current_section:
            html_lines.append('</div>')
        html_lines.append('</body>')
        html_lines.append('</html>')
        
        return '\n'.join(html_lines)
    
    def _generate_analysis_report(self, analysis: Dict[str, Any]) -> str:
        """Generate comprehensive analysis report"""
        lines = []
        
        # Header
        lines.append("=" * 60)
        lines.append("COMPREHENSIVE RESUME ANALYSIS REPORT")
        lines.append("=" * 60)
        lines.append("")
        
        # Scores
        scores = analysis.get('scores', {})
        lines.append("PERFORMANCE SCORES:")
        lines.append(f"  Overall Score: {scores.get('overall_score', 0):.1f}/100")
        lines.append(f"  ATS Score: {scores.get('ats_score', 0):.1f}/100")
        lines.append(f"  Keyword Score: {scores.get('keyword_score', 0):.1f}/100")
        lines.append(f"  Formatting Score: {scores.get('formatting_score', 0):.1f}/100")
        lines.append("")
        
        # Faults
        faults = analysis.get('faults', [])
        lines.append("IDENTIFIED ISSUES:")
        if faults:
            for fault in faults:
                severity_icon = "🔴" if fault.get('severity') == 'critical' else "🟡" if fault.get('severity') == 'high' else "🟠"
                lines.append(f"  {severity_icon} {fault.get('description', 'Unknown issue')}")
                if fault.get('suggestion'):
                    lines.append(f"     💡 {fault.get('suggestion')}")
        else:
            lines.append("  ✅ No critical issues found!")
        lines.append("")
        
        # Structured data summary
        structured = analysis.get('structured_data', {})
        lines.append("EXTRACTED DATA SUMMARY:")
        lines.append(f"  Personal Info: {'Complete' if structured.get('personal_info', {}).get('email') else 'Incomplete'}")
        lines.append(f"  Work Experience: {len(structured.get('work_experience', []))} positions")
        lines.append(f"  Education: {len(structured.get('education', []))} degrees")
        lines.append(f"  Projects: {len(structured.get('projects', []))} projects")
        lines.append(f"  Skills: {sum(len(skills) for skills in structured.get('skills', {}).values())} total skills")
        lines.append("")
        
        # Footer
        lines.append("=" * 60)
        lines.append("END OF REPORT")
        lines.append("=" * 60)
        
        return '\n'.join(lines)
    
    def export_all_formats(self, optimized_resume: Dict[str, Any], analysis: Dict[str, Any] = None) -> Dict[str, str]:
        """Export resume to all available formats"""
        
        exports = {}
        
        # Export to text
        try:
            text_file = self.export_to_text(optimized_resume)
            exports['text'] = text_file
        except Exception as e:
            print(f"Error exporting to text: {e}")
        
        # Export to Markdown
        try:
            md_file = self.export_to_markdown(optimized_resume)
            exports['markdown'] = md_file
        except Exception as e:
            print(f"Error exporting to markdown: {e}")
        
        # Export to HTML
        try:
            html_file = self.export_to_html(optimized_resume)
            exports['html'] = html_file
        except Exception as e:
            print(f"Error exporting to HTML: {e}")

        # Export to PDF
        try:
            pdf_file = self.export_to_pdf(optimized_resume)
            if pdf_file:
                exports['pdf'] = pdf_file
        except Exception as e:
            print(f"Error exporting to PDF: {e}")
        
        # Export analysis report if provided
        if analysis:
            try:
                report_file = self.export_analysis_report(analysis)
                exports['analysis_report'] = report_file
            except Exception as e:
                print(f"Error exporting analysis report: {e}")
        
        return exports
