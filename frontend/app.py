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
from typing import Dict, Any

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent / 'src'))

from src.resume_optimizer.integration import ResumeOptimizationIntegration
from src.resume_optimizer.export import ResumeExporter
from src.resume_optimizer.resume_templates import ResumeTemplateManager
from src.resume_parser import ResumeParser
from src.career_recommender import generate_career_guidance, generate_growth_plan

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
        # Complete analysis
        full_analysis = integration.complete_resume_analysis(resume_text)
        
        # Return only the resume_analysis part for the frontend scores
        return jsonify({
            'success': True,
            'analysis': full_analysis.get('resume_analysis', {}),
            'career_guidance': full_analysis.get('career_guidance', '')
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
                resume_text, target_role, requirements
            )
        else:
            # Otherwise optimize for recommended roles
            optimization_result = integration.optimize_for_recommended_roles(resume_text)
        
        return jsonify({
            'success': True,
            'optimization': optimization_result
        })
    except Exception as e:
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
        # Perform TRUE optimization using the LLM and ResumeForge-X prompt
        requirements = integration._create_requirements_for_role(target_role)
        # Use the correct API method: optimize_resume
        optimization_result = integration.optimization_api.optimize_resume(
            resume_text, target_role, requirements
        )
        
        # Parse the LLM's structured JSON output
        # optimization_result is a dict now
        optimized_content_raw = optimization_result.get('optimized_content', '')
        try:
            # The LLM returns a raw JSON string
            optimized_data = json.loads(optimized_content_raw)
        except Exception:
            # Fallback if LLM output is not valid JSON
            optimized_data = {"text": optimized_content_raw}
        
        # Get template
        if template_id and template_id in template_manager.templates:
            template = template_manager.templates[template_id]
        else:
            # Pass the optimized data to help select the best template
            template = template_manager.get_best_template(optimized_data, target_role)
        
        # Format resume using the high-quality HTML templates
        # We pass optimized_data directly so the formatter uses the LLM's structured content
        formatted_output = template_manager.format_resume(optimized_data, template, target_role)
        
        # Create optimized resume object
        optimized_resume = {
            'target_role': target_role,
            'optimized_content': formatted_output,
            'raw_data': optimized_data,
            'template_used': template.name,
            'template_style': template.style.value,
            'optimization_score': optimization_result.get('optimization_score', 0),
            'generation_timestamp': datetime.now().isoformat()
        }
        
        return jsonify({
            'success': True,
            'optimized_resume': optimized_resume
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Error optimizing resume with template: {str(e)}'}), 500

@app.route('/api/export-resume', methods=['POST'])
def export_resume():
    """Export optimized resume to various formats"""
    data = request.get_json()
    # Resume content might be in 'optimized_resume' or 'optimized_content'
    optimized_resume = data.get('optimized_resume') or data
    format_type = data.get('format', 'text')
    
    if not optimized_resume or (isinstance(optimized_resume, dict) and not optimized_resume.get('optimized_content')):
        return jsonify({'error': 'No optimized resume data provided'}), 400
    
    try:
        # Export based on format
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

@app.route('/api/career-guidance', methods=['POST'])
def get_career_guidance():
    """Get career guidance and growth plan"""
    data = request.get_json()
    resume_text = data.get('resume_text', '')
    filename = data.get('filename', '')
    
    # Load content if filename provided
    if filename and not resume_text:
        try:
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            resume_text = parser.parse_resume(filepath)
        except Exception as e:
            return jsonify({'error': f'Error loading resume file: {str(e)}'}), 400
            
    if not resume_text or resume_text == "Sample resume text for career guidance":
        return jsonify({'error': 'No valid resume text provided'}), 400
    
    try:
        # Get basic analysis first
        analysis = integration.optimization_api.analyze_resume(resume_text)
        
        # Extract skills and projects for career guidance
        structured_data = analysis['structured_data']
        skills = structured_data['skills'].get('technical', [])
        projects = [proj['name'] for proj in structured_data.get('projects', [])]
        other_keywords = []
        
        # Add other skills to other_keywords
        for category, skill_list in structured_data['skills'].items():
            if category != 'technical':
                other_keywords.extend(skill_list)
        
        # Generate career guidance
        resume_data = {
            'skills': skills,
            'projects': projects,
            'other': other_keywords,
            'education': [edu['degree'] for edu in structured_data.get('education', [])],
            'experience': 'Fresher' if len(structured_data.get('work_experience', [])) == 0 else 'Experienced'
        }
        
        career_guidance = generate_career_guidance(resume_data)
        
        # Generate growth plan using LLM
        growth_plan = generate_growth_plan(resume_data)
        
        return jsonify({
            'success': True,
            'career_guidance': career_guidance,
            'growth_plan': growth_plan,
            'analysis': analysis
        })
    except Exception as e:
        return jsonify({'error': f'Error generating career guidance: {str(e)}'}), 500

# _generate_growth_plan removed - now using LLM in career_recommender.py

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
