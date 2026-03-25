"""
Frontend Dashboard for Resume Optimization Platform
Flask web application with two main paths:
1. Resume Optimization
2. Career Recommendation & Growth Plan
"""
from flask import Flask, render_template, request, jsonify, send_file
import sys
from pathlib import Path
import json
from datetime import datetime
import os
import copy
from typing import Dict, Any

# Load Roadmaps Data
ROADMAPS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'roadmaps.json')
try:
    with open(ROADMAPS_FILE, 'r', encoding='utf-8') as f:
        ROADMAP_DATA = json.load(f)
except Exception as e:
    print(f"Error loading roadmaps.json: {e}")
    ROADMAP_DATA = {}
from src.market_data import JOB_MARKET_DATA

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent / 'src'))

from src.resume_optimizer.integration import ResumeOptimizationIntegration
from src.resume_optimizer.export import ResumeExporter
from src.resume_optimizer.resume_templates import ResumeTemplateManager
from src.resume_parser import ResumeParser
from src.career_recommender import generate_career_guidance, detect_all_suitable_roles, generate_detailed_growth_plan
from src.resume_section_parser import parse_resume_sections

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Initialize services
integration = ResumeOptimizationIntegration()
exporter = ResumeExporter()
template_manager = ResumeTemplateManager()
parser = ResumeParser()

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('outputs', exist_ok=True)


# ---------------------------------------------------------------------------
# Shared helper: build authoritative resume dict for final template rendering
# ---------------------------------------------------------------------------

def _build_resume_dict(resume_text: str, target_role: str,
                       user_data: Dict[str, Any],
                       llm_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Assemble the single authoritative dict that drives every HTML template.

    Priority (highest → lowest for every section):
      1. user_data  — candidate's Step 3 edits
      2. parsed     — data extracted directly from the uploaded PDF  ← PRIMARY
      3. llm_data   — LLM output (used ONLY when parser found nothing)

    → The rendered resume always reflects the real uploaded PDF content.
    """
    import re as _re

    parsed  = parse_resume_sections(resume_text)
    contact = parsed.get('contact', {})

    # ── Name: first short non-contact line ───────────────────────────────────
    candidate_name = ''
    for line in resume_text.split('\n')[:10]:
        line = line.strip()
        if (line and len(line) < 60
                and not any(c.isdigit() for c in line)
                and '@' not in line and 'http' not in line
                and '/' not in line and ':' not in line):
            candidate_name = line
            break
    if not candidate_name:
        candidate_name = llm_data.get('name', '')

    # ── LinkedIn ─────────────────────────────────────────────────────────────
    lk_m = _re.search(r'linkedin\.com/in/[\w\-]+', resume_text, _re.IGNORECASE)
    linkedin = lk_m.group() if lk_m else llm_data.get('linkedin', '')

    # ── Summary: LLM improves it for target role; fall back to parsed ─────────
    final_summary = (
        llm_data.get('summary') or
        llm_data.get('professional_summary') or
        parsed.get('summary', '')
    )

    # ── Skills ───────────────────────────────────────────────────────────────
    ud_skills     = user_data.get('skills', [])
    parsed_skills = parsed.get('skills', [])
    if isinstance(parsed_skills, str):
        parsed_skills = [s.strip() for s in parsed_skills.split(',') if s.strip()]

    raw_llm_skills = llm_data.get('skills', {})
    if isinstance(raw_llm_skills, dict):
        llm_skills = [s for v in raw_llm_skills.values() if isinstance(v, list) for s in v]
    elif isinstance(raw_llm_skills, list):
        llm_skills = raw_llm_skills
    else:
        llm_skills = []

    final_skills = ud_skills or parsed_skills or llm_skills

    # ── Experience ───────────────────────────────────────────────────────────
    ud_experience = user_data.get('experience', [])
    final_experience = []

    if ud_experience:
        # Step 3 edits win unconditionally
        for ud_exp in ud_experience:
            bullets = ud_exp.get('bullets', ud_exp.get('achievements', []))
            if isinstance(bullets, str):
                bullets = [b.strip() for b in bullets.split('\n') if b.strip()]
            final_experience.append({
                'title':   ud_exp.get('title', ''),
                'company': ud_exp.get('company', ''),
                'dates':   ud_exp.get('duration', ud_exp.get('dates', '')),
                'bullets': [b for b in bullets if b],
            })
    else:
        # Use parsed PDF experience as primary source
        for exp in parsed.get('experience', []):
            # parser stores bullet points in key 'achievements'
            bullets = exp.get('achievements', exp.get('bullets', []))
            if isinstance(bullets, str):
                bullets = [b.strip() for b in bullets.split('\n') if b.strip()]
            final_experience.append({
                'title':   exp.get('title', ''),
                'company': exp.get('company', ''),
                'dates':   exp.get('duration', exp.get('dates', '')),
                'bullets': [b for b in bullets if b],
            })

        # Only fall back to LLM if parser found no experience at all
        if not final_experience:
            for exp in llm_data.get('experience', []):
                bullets = (exp.get('bullets') or exp.get('points') or
                           exp.get('achievements') or [])
                if isinstance(bullets, str):
                    bullets = [b.strip() for b in bullets.split('\n') if b.strip()]
                final_experience.append({
                    'title':   exp.get('title', exp.get('position', '')),
                    'company': exp.get('company', exp.get('organization', '')),
                    'dates':   exp.get('dates', exp.get('duration', '')),
                    'bullets': [b for b in bullets if b],
                })

    # ── Projects ─────────────────────────────────────────────────────────────
    def _norm_proj(p):
        if isinstance(p, str):
            return {'name': p[:80], 'description': p}
        return {
            'name':        (p.get('name') or p.get('title') or '')[:80],
            'description': p.get('description', p.get('details', '')),
        }

    ud_projects     = user_data.get('projects', [])
    parsed_projects = parsed.get('projects', [])
    llm_projects    = llm_data.get('projects', [])

    final_projects = (
        [_norm_proj(p) for p in ud_projects]     if ud_projects else
        [_norm_proj(p) for p in parsed_projects] if parsed_projects else
        [_norm_proj(p) for p in llm_projects]
    )

    # ── Education ────────────────────────────────────────────────────────────
    parsed_edu = parsed.get('education', [])
    final_education = []
    for edu in (parsed_edu or llm_data.get('education', [])):
        if isinstance(edu, str):
            final_education.append({'degree': edu, 'school': '', 'year': ''})
        else:
            final_education.append({
                'degree': edu.get('degree', edu.get('field', '')),
                'school': edu.get('school', edu.get('institution', '')),
                'year':   edu.get('year', edu.get('end_date', '')),
            })

    return {
        'name':           candidate_name,
        'email':          contact.get('email') or llm_data.get('email', ''),
        'phone':          contact.get('phone') or llm_data.get('phone', ''),
        'location':       contact.get('location') or llm_data.get('location', ''),
        'linkedin':       linkedin,
        'title':          target_role.upper() if target_role else '',
        'summary':        final_summary,
        'experience':     final_experience,
        'education':      final_education,
        'skills':         final_skills,
        'projects':       final_projects,
        'certifications': parsed.get('certifications', []),
    }

@app.route('/')
def dashboard():
    """Main dashboard with two paths"""
    return render_template('dashboard.html')

@app.route('/resume-optimization')
def resume_optimization():
    """Resume optimization page"""
    return render_template('resume_optimization.html')

@app.route('/career-recommendation')
def career_recommendation():
    """Career recommendation page"""
    return render_template('career_recommendation.html')

@app.route('/career-growth-plan')
def career_growth_plan():
    """Career growth plan page"""
    return render_template('career_growth_plan.html')

@app.route('/api/upload-resume', methods=['POST'])
def upload_resume():
    """Handle resume file upload"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        # Save uploaded file
        filename = f"resume_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Get file size
        file_size = os.path.getsize(filepath)
        
        # Parse resume
        resume_text = parser.parse_resume(filepath)
        
        return jsonify({
            'success': True,
            'message': 'Resume uploaded successfully!',
            'filename': filename,
            'resume_text': resume_text,
            'file_size': file_size,
            'char_count': len(resume_text)
        })
    except Exception as e:
        return jsonify({'error': f'Error parsing resume: {str(e)}'}), 500

@app.route('/api/analyze-resume', methods=['POST'])
def analyze_resume():
    """Analyze resume text or file"""
    data = request.get_json()
    resume_text = data.get('resume_text', '')
    filename = data.get('filename', '')

    # If filename is provided but no text, load the file
    if filename and not resume_text:
        try:
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            resume_text = parser.parse_resume(filepath)
        except Exception as e:
            return jsonify({'error': f'Error loading resume file: {str(e)}'}), 400

    if not resume_text:
        return jsonify({'error': 'No resume content provided'}), 400

    try:
        # --- Structured section extraction (runs BEFORE rendering Step 3) ---
        # parse_resume_sections() classifies content into clean, non-overlapping
        # sections and strips contact / summary text from experience.
        clean_sections = parse_resume_sections(resume_text)

        # --- Legacy scoring / fault analysis (unchanged) --------------------
        full_analysis = integration.complete_resume_analysis(resume_text)

        return jsonify({
            'success': True,
            'analysis': full_analysis.get('resume_analysis', {}),
            'structured_data': full_analysis.get('extracted_data', {}),
            # clean_sections is the authoritative source for Step 3 form mapping
            'clean_sections': clean_sections,
            'career_guidance': full_analysis.get('career_guidance', ''),
            'clarification_questions': full_analysis.get('clarification_questions', [])
        })
    except Exception as e:
        return jsonify({'error': f'Error analyzing resume: {str(e)}'}), 500

@app.route('/api/optimize-resume', methods=['POST'])
def optimize_resume():
    """Optimize resume for specific role"""
    data = request.get_json()
    resume_text = data.get('resume_text', '')
    filename = data.get('filename', '')
    target_role = data.get('target_role', '')
    user_data = data.get('user_data', {})
    
    # Load content if filename provided
    if filename and not resume_text:
        try:
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            resume_text = parser.parse_resume(filepath)
        except Exception as e:
            return jsonify({'error': f'Error loading resume file: {str(e)}'}), 400
            
    if not resume_text:
        return jsonify({'error': 'No resume content provided'}), 400
    
    try:
        # If target role is provided, optimize specifically for that role
        if target_role:
            # Create requirements for the role
            requirements = integration._create_requirements_for_role(target_role)
            optimization_result = integration.optimization_api.optimize_resume(
                resume_text, target_role, requirements, user_data=user_data
            )
            
            # Format the output just like template selection does
            optimized_content_raw = optimization_result.get('optimized_content', '')
            try:
                optimized_data = json.loads(optimized_content_raw)
            except Exception:
                optimized_data = {"text": optimized_content_raw}

            # ----------------------------------------------------------------
            # Build the authoritative resume_dict passed to the template.
            # Priority (highest → lowest):
            #   1. user_data from Step 3 edits
            #   2. LLM-generated JSON (optimized_data)
            #   3. Structured parser output (parsed from raw PDF text)
            # ----------------------------------------------------------------
            parsed  = parse_resume_sections(resume_text)
            contact = parsed.get('contact', {})

            # ── Candidate name: first short non-contact line in raw text ────
            candidate_name = ''
            for line in resume_text.split('\n')[:8]:
                line = line.strip()
                if (line and len(line) < 55
                        and not any(c.isdigit() for c in line)
                        and '@' not in line and 'http' not in line
                        and '/' not in line):
                    candidate_name = line
                    break
            if not candidate_name:
                candidate_name = optimized_data.get('name', 'Candidate')

            # ── Skills (flat list) ──────────────────────────────────────────
            llm_skills = optimized_data.get('skills', {})
            if isinstance(llm_skills, dict):
                llm_skills_list = [s for v in llm_skills.values()
                                   if isinstance(v, list) for s in v]
            elif isinstance(llm_skills, list):
                llm_skills_list = llm_skills
            else:
                llm_skills_list = []
            final_skills = (user_data.get('skills')
                            or llm_skills_list
                            or parsed.get('skills', []))

            # ── Experience ──────────────────────────────────────────────────
            final_experience = []
            ud_experience = user_data.get('experience', [])
            if ud_experience:
                for ud_exp in ud_experience:
                    bullets = ud_exp.get('bullets', [])
                    if isinstance(bullets, str):
                        bullets = [b.strip() for b in bullets.split('\n') if b.strip()]
                    final_experience.append({
                        'title':   ud_exp.get('title', ''),
                        'company': ud_exp.get('company', ''),
                        'dates':   ud_exp.get('duration', ''),
                        'bullets': bullets,
                    })
            else:
                for exp in optimized_data.get('experience', []):
                    bullets = (exp.get('bullets')
                               or exp.get('points')
                               or exp.get('achievements')
                               or [])
                    if isinstance(bullets, str):
                        bullets = [b.strip() for b in bullets.split('\n') if b.strip()]
                    final_experience.append({
                        'title':   exp.get('title', exp.get('position', '')),
                        'company': exp.get('company', exp.get('organization', '')),
                        'dates':   exp.get('dates', exp.get('duration', '')),
                        'bullets': bullets,
                    })

            # ── Projects ────────────────────────────────────────────────────
            def _norm_project(p):
                if isinstance(p, str):
                    return {'name': p, 'description': p}
                return {'name': p.get('name', ''), 'description': p.get('description', '')}

            ud_projects = user_data.get('projects', [])
            final_projects = (
                [_norm_project(p) for p in ud_projects]
                or [_norm_project(p) for p in optimized_data.get('projects', [])]
                or [_norm_project(p) for p in parsed.get('projects', [])]
            )

            # ── Education ───────────────────────────────────────────────────
            final_education = []
            for edu in (optimized_data.get('education', []) or parsed.get('education', [])):
                if isinstance(edu, str):
                    final_education.append({'degree': edu, 'school': '', 'year': ''})
                else:
                    final_education.append({
                        'degree': edu.get('degree', edu.get('field', '')),
                        'school': edu.get('school', edu.get('institution', '')),
                        'year':   edu.get('year', edu.get('end_date', '')),
                    })

            # ── Summary ─────────────────────────────────────────────────────
            final_summary = (
                optimized_data.get('summary')
                or optimized_data.get('professional_summary')
                or parsed.get('summary', '')
            )

            # ── Authoritative resume dictionary ─────────────────────────────
            resume_dict = {
                'name':       candidate_name,
                'email':      contact.get('email') or optimized_data.get('email', ''),
                'phone':      contact.get('phone') or optimized_data.get('phone', ''),
                'location':   contact.get('location') or optimized_data.get('location', ''),
                'linkedin':   optimized_data.get('linkedin', ''),
                'title':      target_role.upper(),
                'summary':    final_summary,
                'experience': final_experience,
                'education':  final_education,
                'skills':     final_skills,
                'projects':   final_projects,
            }

            template = template_manager.get_best_template(resume_dict, target_role)
            formatted_output = template_manager.format_resume(resume_dict, template, target_role)
            
            optimization_result = {
                'target_role': target_role,
                'optimized_content': formatted_output,
                'raw_data': resume_dict,
                'template_used': template.name,
                'template_style': template.style.value,
                'optimization_score': optimization_result.get('optimization_score', 0),
                'generation_timestamp': datetime.now().isoformat()
            }
        else:
            # Otherwise optimize for recommended roles (batch fallback)
            optimization_result = integration.optimize_for_recommended_roles(resume_text, user_data=user_data)
        
        return jsonify({
            'success': True,
            'optimization': optimization_result
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Error optimizing resume: {str(e)}'}), 500

@app.route('/api/templates')
def get_templates():
    """Get list of available resume templates"""
    try:
        templates = template_manager.get_template_list()
        return jsonify({
            'success': True,
            'templates': templates
        })
    except Exception as e:
        return jsonify({'error': f'Error getting templates: {str(e)}'}), 500

@app.route('/api/optimize-resume-with-template', methods=['POST'])
def optimize_resume_with_template():
    """Optimize resume using specific template"""
    data = request.get_json()
    resume_text = data.get('resume_text', '')
    filename = data.get('filename', '')
    target_role = data.get('target_role', '')
    template_id = data.get('template_id', '')
    user_data = data.get('user_data', {})
    
    # Load content if filename provided
    if filename and not resume_text:
        try:
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            resume_text = parser.parse_resume(filepath)
        except Exception as e:
            return jsonify({'error': f'Error loading resume file: {str(e)}'}), 400
            
    if not resume_text:
        return jsonify({'error': 'No resume content provided'}), 400
    
    try:
        requirements = integration._create_requirements_for_role(target_role)
        optimization_result = integration.optimization_api.optimize_resume(
            resume_text, target_role, requirements, user_data=user_data
        )

        optimized_content_raw = optimization_result.get('optimized_content', '')
        try:
            optimized_data = json.loads(optimized_content_raw)
        except Exception:
            optimized_data = {"text": optimized_content_raw}

        # Normalise into authoritative resume_dict (same logic as /api/optimize-resume)
        from src.resume_section_parser import parse_resume_sections
        parsed  = parse_resume_sections(resume_text)
        contact = parsed.get('contact', {})

        candidate_name = ''
        for line in resume_text.split('\n')[:8]:
            line = line.strip()
            if (line and len(line) < 55
                    and not any(c.isdigit() for c in line)
                    and '@' not in line and 'http' not in line
                    and '/' not in line):
                candidate_name = line
                break
        if not candidate_name:
            candidate_name = optimized_data.get('name', 'Candidate')

        llm_skills = optimized_data.get('skills', {})
        if isinstance(llm_skills, dict):
            llm_skills_list = [s for v in llm_skills.values() if isinstance(v, list) for s in v]
        elif isinstance(llm_skills, list):
            llm_skills_list = llm_skills
        else:
            llm_skills_list = []
        final_skills = user_data.get('skills') or llm_skills_list or parsed.get('skills', [])

        final_experience = []
        ud_experience = user_data.get('experience', [])
        if ud_experience:
            for ud_exp in ud_experience:
                bullets = ud_exp.get('bullets', [])
                if isinstance(bullets, str):
                    bullets = [b.strip() for b in bullets.split('\n') if b.strip()]
                final_experience.append({'title': ud_exp.get('title',''), 'company': ud_exp.get('company',''),
                                         'dates': ud_exp.get('duration',''), 'bullets': bullets})
        else:
            for exp in optimized_data.get('experience', []):
                bullets = exp.get('bullets') or exp.get('points') or exp.get('achievements') or []
                if isinstance(bullets, str):
                    bullets = [b.strip() for b in bullets.split('\n') if b.strip()]
                final_experience.append({'title': exp.get('title', exp.get('position','')),
                                         'company': exp.get('company', exp.get('organization','')),
                                         'dates': exp.get('dates', exp.get('duration','')),
                                         'bullets': bullets})

        def _np(p):
            return {'name': p, 'description': p} if isinstance(p, str) else {'name': p.get('name',''), 'description': p.get('description','')}
        ud_projects = user_data.get('projects', [])
        final_projects = ([_np(p) for p in ud_projects]
                          or [_np(p) for p in optimized_data.get('projects', [])]
                          or [_np(p) for p in parsed.get('projects', [])])

        final_education = []
        for edu in (optimized_data.get('education', []) or parsed.get('education', [])):
            if isinstance(edu, str):
                final_education.append({'degree': edu, 'school': '', 'year': ''})
            else:
                final_education.append({'degree': edu.get('degree', edu.get('field','')),
                                        'school': edu.get('school', edu.get('institution','')),
                                        'year': edu.get('year', edu.get('end_date',''))})

        final_summary = (optimized_data.get('summary')
                         or optimized_data.get('professional_summary')
                         or parsed.get('summary', ''))

        resume_dict = {
            'name':       candidate_name,
            'email':      contact.get('email') or optimized_data.get('email', ''),
            'phone':      contact.get('phone') or optimized_data.get('phone', ''),
            'location':   contact.get('location') or optimized_data.get('location', ''),
            'linkedin':   optimized_data.get('linkedin', ''),
            'title':      target_role.upper(),
            'summary':    final_summary,
            'experience': final_experience,
            'education':  final_education,
            'skills':     final_skills,
            'projects':   final_projects,
        }

        if template_id and template_id in template_manager.templates:
            template = template_manager.templates[template_id]
        else:
            template = template_manager.get_best_template(resume_dict, target_role)

        formatted_output = template_manager.format_resume(resume_dict, template, target_role)

        optimized_resume = {
            'target_role': target_role,
            'optimized_content': formatted_output,
            'raw_data': resume_dict,
            'template_used': template.name,
            'template_style': template.style.value,
            'optimization_score': optimization_result.get('optimization_score', 0),
            'generation_timestamp': datetime.now().isoformat()
        }

        return jsonify({'success': True, 'optimized_resume': optimized_resume})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Error optimizing resume with template: {str(e)}'}), 500

@app.route('/api/export-resume', methods=['POST'])
def export_resume():
    """Export optimized resume to various formats"""
    data = request.get_json()
    optimized_resume = data.get('optimized_resume') or data
    format_type = data.get('format', 'text')
    
    if not optimized_resume or (isinstance(optimized_resume, dict) and not optimized_resume.get('optimized_content')):
        return jsonify({'error': 'No optimized resume data provided'}), 400
    
    try:
        if format_type == 'text':
            file_path = exporter.export_to_text(optimized_resume)
        elif format_type == 'markdown':
            file_path = exporter.export_to_markdown(optimized_resume)
        elif format_type == 'html':
            file_path = exporter.export_to_html(optimized_resume)
        elif format_type == 'pdf':
            file_path = exporter.export_to_pdf(optimized_resume)
        else:
            return jsonify({'error': 'Invalid format specified'}), 400
        
        if not file_path:
            return jsonify({'error': f'Failed to generate {format_type} export'}), 500
            
        return jsonify({
            'success': True,
            'file_path': file_path,
            'filename': os.path.basename(file_path)
        })
    except Exception as e:
        return jsonify({'error': f'Error exporting resume: {str(e)}'}), 500

@app.route('/api/download/<filename>')
def download_file(filename):
    """Download exported files"""
    try:
        file_path = os.path.join('outputs', filename)
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True)
        else:
            return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        return jsonify({'error': f'Error downloading file: {str(e)}'}), 500

@app.route('/api/test')
def test_endpoint():
    """Simple test endpoint"""
    return jsonify({
        'success': True,
        'message': 'Backend is working',
        'timestamp': str(datetime.now())
    })

@app.route("/detect_career_roles", methods=["POST"])
def detect_career_roles():
    """Step 1: Detect all possible job roles from resume text."""
    try:
        data = request.get_json()
        resume_text = data.get("resume_text", "")
        if not resume_text:
            return jsonify({"status": "error", "message": "No resume content"}), 400
            
        clean_sections = parse_resume_sections(resume_text)
        resume_data = {
            "skills": clean_sections.get("skills", []),
            "projects": clean_sections.get("projects", []),
            "experience": clean_sections.get("experience", "Fresher")
        }
        
        possible_roles, career_level, initial_analysis = detect_all_suitable_roles(resume_data, resume_text)
        
        return jsonify({
            "status": "success",
            "roles": possible_roles,
            "career_level": career_level,
            "initial_analysis": initial_analysis,
            "skills_detected": resume_data["skills"]
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/generate_detailed_plan", methods=["POST"])
def generate_detailed_plan():
    """Step 2: Generate deep intelligence for selected roles."""
    try:
        data = request.get_json()
        resume_text = data.get("resume_text", "")
        selected_roles = data.get("selected_roles", [])
        career_level = data.get("career_level", "Entry-Level")

        if not resume_text or not selected_roles:
            return jsonify({"status": "error", "message": "Missing data"}), 400

        clean_sections = parse_resume_sections(resume_text)

        # Format experience
        exp_list = clean_sections.get('experience', [])
        formatted_exp = ""
        for exp in exp_list:
            formatted_exp += f"{exp.get('title', 'Role')} at {exp.get('company', 'Company')} ({exp.get('duration', 'N/A')})\n"
            for ach in exp.get('achievements', []):
                formatted_exp += f"- {ach}\n"

        resume_data = {
            "skills": clean_sections.get("skills", []),
            "projects": clean_sections.get("projects", []),
            "education": clean_sections.get("education", []),
            "experience": formatted_exp or "Fresher",
            "other": clean_sections.get("certifications", []),
        }

        growth_plan = generate_detailed_growth_plan(resume_data, selected_roles, resume_text, career_level)

        return jsonify({
            "status": "success",
            "growth_plan": growth_plan
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"Server error: {str(e)}"}), 500

@app.route('/api/market-insights', methods=['POST'])
def get_market_insights():
    """API to fetch realistic job market insights: Local lookup first, AI fallback second"""
    try:
        data = request.json
        role = data.get('role', 'Software Engineer')
        skills = data.get('skills', [])
        
        # Priority 1: Smart Lookup from our High-Confidence Local Dataset
        # Improvement: Map specialized role names to core career tracks
        ROLE_MAPPING = {
            "mern": "Full Stack Developer", "fullstack": "Full Stack Developer", 
            "react": "Frontend Developer", "angular": "Frontend Developer",
            "vue": "Frontend Developer", "web developer": "Frontend Developer",
            "node": "Backend Developer", "python developer": "Backend Developer",
            "java developer": "Backend Developer", "spring boot": "Backend Developer",
            "flutter": "Mobile App Developer", "android": "Mobile App Developer",
            "ios": "Mobile App Developer", "react native": "Mobile App Developer",
            "ml": "AI/ML Engineer", "machine learning": "AI/ML Engineer",
            "natural language": "AI/ML Engineer", "computer vision": "AI/ML Engineer",
            "data engineer": "Data Scientist", "data analyst": "Data Scientist",
            "cloud": "DevOps Engineer", "kubernetes": "DevOps Engineer",
            "sre": "DevOps Engineer", "automation": "Quality Assurance (QA)",
            "tester": "Quality Assurance (QA)", "sdet": "Quality Assurance (QA)",
            "ux": "UI/UX Designer", "designer": "UI/UX Designer",
            "soc": "Cybersecurity Analyst", "security": "Cybersecurity Analyst"
        }
        
        # Clean the role for better matching
        clean_role = role.replace('-', ' ').strip().lower()
        
        # Check explicit mapping first
        mapped_role = None
        for key in ROLE_MAPPING:
            if key in clean_role:
                mapped_role = ROLE_MAPPING[key]
                break
        
        # If no mapping, check direct dataset keys
        market_entry = None
        target_key = mapped_role if mapped_role else None
        
        if target_key:
            market_entry = JOB_MARKET_DATA.get(target_key)
        else:
            for key in JOB_MARKET_DATA:
                if key.lower().replace('-', ' ') == clean_role:
                    market_entry = JOB_MARKET_DATA[key]
                    break
        
        if market_entry:
            # Smart Curation: Only return the MOST relevant 'Top' companies 
            # (BigTech and Lead Product firms are prioritized over Services for accuracy)
            curated_companies = (
                market_entry['companies'].get('bigtech', [])[:3] + 
                market_entry['companies'].get('product', [])[:3]
            )
            
            # If we still have space, add one lead service company as a backup
            if len(curated_companies) < 6 and market_entry['companies'].get('service'):
                curated_companies.append(market_entry['companies']['service'][0])

            return jsonify({
                "role": role,
                "demand": market_entry['demand'],
                "competition": market_entry['competition'],
                "trend": market_entry['trend'],
                "salaries": market_entry['salaries'],
                "industries": market_entry['industries'][:4], # Limit to top 4 industries
                "companies": curated_companies,
                "insight": market_entry['insight']
            })

        # Priority 2: AI Generation with Strictest Indian Market Rules
        prompt = f"""
Given the job role: {role}
And skills: {', '.join(skills)}

Use realistic Indian job market data.

STRICT RULES:
- Include IT service companies (TCS, Infosys, Wipro, HCL)
- Include product companies (Zoho, Freshworks, Flipkart)
- Include big tech (Amazon, Google, Microsoft)
- Do NOT give only startup companies
- Keep salary realistic (not extreme) - Use INR LPA format.

Return ONLY valid JSON with this exact structure:
{{
  "demand": "High/Medium/Low",
  "competition": "High/Medium/Low",
  "trend": "Rising/Stable/Declining",
  "salaries": {{ "entry": "X LPA", "mid": "X LPA", "top": "X+ LPA" }},
  "industries": ["...", "..."],
  "companies": ["...", "..."],
  "insight": "2 line insight about market context"
}}
"""
        from src.llm_client import call_llm
        import json
        import re
        raw_response = call_llm(prompt)
        
        json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
        if json_match:
            return jsonify(json.loads(json_match.group(0)))
            
        raise Exception("Invalid AI response format")

    except Exception as e:
        # Final safety fallback 
        return jsonify({
            "demand": "High", "competition": "Medium", "trend": "Rising",
            "salaries": { "entry": "4-6 LPA", "mid": "12-18 LPA", "top": "25+ LPA" },
            "industries": ["Software", "IT Services"],
            "companies": ["TCS", "Infosys", "Zoho", "Amazon"],
            "insight": "High demand for this technical role in the current Indian market."
        })

@app.route('/api/roadmap', methods=['POST'])
def get_roadmap():
    """API to fetch static career roadmap for a role from roadmaps.json with skill-gap filtering"""
    try:
        data = request.get_json() or {}
        role = str(data.get('role', '')).lower()
        user_skills = [s.lower().strip() for s in data.get('skills', [])]
        
        base_roadmap = ROADMAP_DATA.get(role)
        if not base_roadmap:
            return jsonify({"error": "No roadmap found for this role"}), 200
            
        # Create a deep copy to avoid modifying the original shared data
        roadmap = copy.deepcopy(base_roadmap)
        
        def filter_skills(skill_list):
            return [s for s in skill_list if s.lower().strip() not in user_skills]
            
        # Dynamically filter skills in each term (short, medium, long)
        if 'short_term' in roadmap:
            roadmap['short_term']['skills'] = filter_skills(roadmap['short_term'].get('skills', []))
        if 'medium_term' in roadmap:
            roadmap['medium_term']['skills'] = filter_skills(roadmap['medium_term'].get('skills', []))
        if 'long_term' in roadmap:
            roadmap['long_term']['skills'] = filter_skills(roadmap['long_term'].get('skills', []))
            
        return jsonify(roadmap)
    except Exception as e:
        return jsonify({"error": str(e)}), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
