import os
import json
from typing import Dict, Any, List

def call_llm(prompt: str) -> str:
    """Generate career guidance or optimized resume content using LLM or fallbacks"""
    
    # Priority 1: Groq (Fast & High Reliability)
    groq_key = os.environ.get("GROQ_API_KEY") 
    if groq_key:
        try:
            return _call_groq(prompt, groq_key)
        except Exception as e:
            print(f"Error calling Groq: {e}")

    # Priority 2: Hugging Face 
    hf_token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_TOKEN")
    if hf_token:
        try:
            return _call_huggingface(prompt, hf_token)
        except Exception as e:
            print(f"Error calling Hugging Face: {e}")

    # Priority 3: OpenAI / xAI 
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("XAI_API_KEY")
    if api_key:
        try:
            return _call_openai(prompt, api_key)
        except Exception as e:
            print(f"Error calling OpenAI/xAI: {e}")
    
    # Fallback to high-fidelity mocks if no API keys or all fail
    if "ResumeForge-X" in prompt:
        return _generate_resumeforge_x_response(prompt)
    elif "Optimize this resume" in prompt:
        return _generate_optimized_resume(prompt)
    else:
        # Career recommendation fallback
        return _generate_career_guidance(prompt)

def _call_groq(prompt: str, api_key: str) -> str:
    """Real Groq API integration"""
    try:
        from openai import OpenAI
        
        # Groq uses the OpenAI-compatible SDK
        client = OpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )
        
        # Using Llama 3.3 70B for high quality and speed
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"} if "JSON" in prompt else {"type": "text"}
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"❌ Groq API Error: {e}")
        raise

def _call_huggingface(prompt: str, token: str) -> str:
    """Hugging Face Inference API integration with robust fallbacks"""
    import requests
    import time
    
    # Mistral is usually more accessible for free-tier users
    model_id = "mistralai/Mistral-7B-Instruct-v0.3"
    
    # We will try both the new Router and the Dedicated Inference API
    endpoints = [
        ("https://router.huggingface.co/v1/chat/completions", True), # OpenAI format
        (f"https://api-inference.huggingface.co/models/{model_id}", False) # HF format
    ]
    
    last_error = ""
    for url, is_openai_format in endpoints:
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        
        if is_openai_format:
            payload = {
                "model": model_id,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 1024,
                "temperature": 0.7
            }
        else:
            payload = {
                "inputs": prompt,
                "parameters": {"max_new_tokens": 1024, "temperature": 0.7}
            }
            
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                if is_openai_format:
                    return result["choices"][0]["message"]["content"]
                else:
                    # Direct HF API returns a list or dict depending on task
                    if isinstance(result, list) and len(result) > 0:
                        return result[0].get("generated_text", str(result))
                    return result.get("generated_text", str(result))
            
            # Handle specific permission error
            if response.status_code == 403:
                last_error = "TOKEN_PERMISSION_ERROR: Your Hugging Face token needs 'Make calls to Inference Providers' permission."
                continue
                
            last_error = f"{url}: {response.status_code} - {response.text}"
        except Exception as e:
            last_error = str(e)
            
    # If all fail, provide a clear actionable error
    if "TOKEN_PERMISSION_ERROR" in last_error:
        print("\n" + "="*60)
        print("❌ HUGGING FACE PERMISSION ERROR")
        print("Your token lacks 'Make calls to Inference Providers' permission.")
        print("To fix:")
        print("1. Go to https://huggingface.co/settings/tokens")
        print("2. Edit your token or create a new one.")
        print("3. Check 'Make calls to Inference Providers' under 'Inference' permissions.")
        print("="*60 + "\n")
        
    raise Exception(f"Hugging Face integration failed. {last_error}")

def _call_openai(prompt: str, api_key: str) -> str:
    """Real OpenAI/xAI API integration"""
    try:
        from openai import OpenAI
        
        # Determine if xAI or OpenAI
        is_xai = api_key.startswith("xai-")
        base_url = "https://api.x.ai/v1" if is_xai else None
        # Default models
        model = "grok-2" if is_xai else "gpt-4o"
        
        client = OpenAI(api_key=api_key, base_url=base_url)
        
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"} if "JSON" in prompt else {"type": "text"}
        )
        return response.choices[0].message.content
    except Exception as e:
        # Don't print quota errors to keep output clean unless it's the only option
        raise e

def _generate_resumeforge_x_response(prompt: str) -> str:
    """High-fidelity mock response for ResumeForge-X prompt"""
    
    # Extract data from prompt to make mock relevant
    job_title = "Data Analyst"
    if "Target Job Title:" in prompt:
        job_title = prompt.split("Target Job Title:")[1].split("\n")[0].strip()
        
    company_name = ""
    if "Target Company (if provided):" in prompt:
        company_name = prompt.split("Target Company (if provided):")[1].split("\n")[0].strip()

    # Create high-fidelity JSON mock
    mock_data = {
        "meta": {
            "detected_profile": "mid-level-technical",
            "career_level": "Mid-Level",
            "domain": "Data Science / Engineering",
            "years_experience": 5,
            "target_job": job_title,
            "target_company": company_name,
            "job_match_score": 82,
            "match_rationale": f"Strong Python and SQL background perfectly aligns with {job_title} requirements. Candidate demonstrates impact with quantifiable metrics in previous roles."
        },
        "name": "John Doe",
        "title": job_title,
        "email": "john.doe@email.com",
        "phone": "+1 (555) 000-0000",
        "linkedin": "linkedin.com/in/johndoe",
        "location": "San Francisco, CA",
        "summary": f"Analytical Software Engineer with 5 years of experience specializing in Python and data pipelines. Spearheaded optimization projects that improved system performance by 40% and reduced manual reporting by 80%. Eager to leverage technical expertise to drive data-driven decision making as a {job_title} at {company_name if company_name else 'your company'}.",
        "experience": [
            {
                "title": f"{job_title}",
                "company": "Tech Corp",
                "dates": "Jan 2020 – Present",
                "bullets": [
                    f"Architected data processing pipelines using Python and AWS, increasing data throughput by 40% to support {job_title} objectives.",
                    f"Optimized SQL queries and database schemas, reducing report generation time by 60% and enabling real-time analytics.",
                    "Led a cross-functional team of 5 to implement automated data validation, ensuring 99.9% data integrity across all platforms.",
                    "Developed interactive dashboards using React and D3.js, providing executive leadership with actionable insights into KPI performance."
                ]
            },
            {
                "title": "Software Developer",
                "company": "Startup Inc",
                "dates": "Jun 2018 – Dec 2019",
                "bullets": [
                    "Built and maintained RESTful APIs using Node.js and Django, serving over 10,000 daily active users.",
                    "Implemented rigorous unit testing and CI/CD pipelines, reducing production bugs by 35% and accelerating deployment cycles.",
                    "Collaborated with product teams to design and implement features focused on user engagement and data visualization."
                ]
            }
        ],
        "education": [
            {
                "degree": "Bachelor of Science in Computer Science",
                "school": "University of Technology",
                "year": "2018",
                "gpa": "3.8/4.0"
            }
        ],
        "skills": {
            "technical": ["Python", "SQL", "AWS", "Tableau", "Power BI", "Pandas", "NumPy", "Docker", "Git"],
            "soft": ["Data Storytelling", "Stakeholder Management", "Analytical Thinking", "Agile Leadership"]
        },
        "certifications": ["AWS Certified Solutions Architect", "Google Cloud Professional Data Engineer"],
        "ats_score": 94,
        "improvements": [
            {
                "category": "keywords",
                "priority": "high",
                "issue": f"Missing some specific {job_title} keywords like 'Statistical Modeling' and 'A/B Testing'.",
                "fix_example": f"Integrate terms: 'Statistical Modeling', 'Predictive Analytics', and 'A/B Testing' into your bullet points for the {job_title} role."
            },
            {
                "category": "impact",
                "priority": "high",
                "issue": "The bullet 'Collaborated with teams' is weak on impact.",
                "fix_example": f"Rewrite as: 'Collaborated with cross-functional stakeholders to define data requirements, resulting in a 20% increase in project delivery speed for {job_title} initiatives.'"
            },
            {
                "category": "structure",
                "priority": "medium",
                "issue": "Technical skills are scattered.",
                "fix_example": "Group skills into categories: 'Data Analysis', 'Programming', 'Cloud & Tools' to help ATS and recruiters scan faster."
            },
            {
                "category": "branding",
                "priority": "medium",
                "issue": "LinkedIn profile link is generic.",
                "fix_example": f"Ensure your LinkedIn headline specifically targets '{job_title}' to match your optimized resume."
            }
        ]
    }
    
    return json.dumps(mock_data, indent=2)

def _generate_career_guidance(prompt: str) -> str:
    """Generate career guidance using rule-based logic (legacy)"""
    # Extract skills from the prompt (simple parsing)
    if "Skills:" in prompt:
        skills_section = prompt.split("Skills:")[1].split("Projects:")[0].strip()
        projects_section = prompt.split("Projects:")[1].split("Other Keywords:")[0].strip()
        other_section = prompt.split("Other Keywords:")[1].split("Education Level:")[0].strip()
    else:
        # Default empty values if parsing fails
        skills_section = "python, sql, ros2"
        projects_section = "autonomous vehicle"
        other_section = "automation, technology"
    
    skills = [s.strip() for s in skills_section.split(",") if s.strip()]
    projects = [p.strip() for p in projects_section.split(",") if p.strip()]
    other = [o.strip() for o in other_section.split(",") if o.strip()]
    
    # Convert to lowercase for matching
    skills_lower = [s.lower() for s in skills]
    projects_lower = [p.lower() for p in projects]
    other_lower = [o.lower() for o in other]
    
    # Generate career recommendations
    career_roles = []
    if "python" in skills_lower or "sql" in skills_lower:
        career_roles.append("Data Analyst: Strong programming and database skills")
    if "ros2" in skills_lower or "autonomous" in projects_lower:
        career_roles.append("Robotics Engineer: Experience with ROS and autonomous systems")
    if "python" in skills_lower and "software" in other_lower:
        career_roles.append("Software Developer: Programming skills and software background")
    if not career_roles:
        career_roles.append("Entry Level Engineer: Foundational technical skills")
    
    # Generate missing skills
    missing_skills = []
    if "python" in skills_lower and "machine learning" not in other_lower:
        missing_skills.append("Machine Learning: Enhances data analysis capabilities")
    if "ros2" in skills_lower and "c++" not in other_lower:
        missing_skills.append("C++: Essential for robotics development")
    if "sql" in skills_lower and "data visualization" not in other_lower:
        missing_skills.append("Data Visualization: Important for data analysis roles")
    
    # Generate resume improvements
    resume_improvements = []
    resume_improvements.append("Quantify achievements: Add metrics and numbers to projects")
    resume_improvements.append("Technical summary: Add a skills section at the top")
    resume_improvements.append("Project details: Expand on autonomous vehicle project specifics")
    
    # Generate ATS optimization
    ats_tips = []
    ats_tips.append("Keywords: Include more industry-specific terms")
    ats_tips.append("Format: Use simple formatting without tables or images")
    ats_tips.append("File type: Save as .txt or simple .docx for ATS compatibility")
    
    # Generate certifications/projects
    cert_projects = []
    if "python" in skills_lower:
        cert_projects.append("Python Certification: Validates programming expertise")
    if "ros2" in skills_lower:
        cert_projects.append("ROS Certification: Demonstrates robotics proficiency")
    cert_projects.append("Portfolio project: Build a complete automation system demo")
    
    # Format the response
    response = "CAREER ROLES:\n"
    for role in career_roles:
        response += f"- {role}\n"
    
    response += "\nMISSING SKILLS:\n"
    for skill in missing_skills:
        response += f"- {skill}\n"
    
    response += "\nRESUME IMPROVEMENTS:\n"
    for improvement in resume_improvements:
        response += f"- {improvement}\n"
    
    response += "\nATS OPTIMIZATION:\n"
    for tip in ats_tips:
        response += f"- {tip}\n"
    
    response += "\nCERTIFICATIONS/PROJECTS:\n"
    for cert in cert_projects:
        response += f"- {cert}\n"
    
    return response

def _generate_optimized_resume(prompt: str) -> str:
    """Generate optimized resume content using legacy template system"""
    # Import here to avoid circular imports
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    
    from src.resume_optimizer.resume_templates import ResumeTemplateManager
    
    # Extract the original resume from the prompt
    if "CURRENT RESUME:" in prompt:
        original_resume = prompt.split("CURRENT RESUME:")[1].split("ANALYSIS FINDINGS:")[0].strip()
    else:
        original_resume = "Sample resume content"
    
    # Extract target role
    if "TARGET ROLE:" in prompt:
        target_role = prompt.split("TARGET ROLE:")[1].split("JOB REQUIREMENTS:")[0].strip()
    else:
        target_role = "Professional"
    
    # Create resume data structure from original text
    resume_data = {
        'original_text': original_resume,
        'structured_data': _parse_resume_text(original_resume)
    }
    
    # Get best template for this resume
    template_manager = ResumeTemplateManager()
    best_template = template_manager.get_best_template(resume_data, target_role)
    
    # Format resume using the template
    optimized_content = template_manager.format_resume(resume_data, best_template, target_role)
    
    return optimized_content

def _parse_resume_text(text: str) -> Dict[str, Any]:
    """Parse resume text into structured data (legacy)"""
    import re
    
    structured = {
        'personal_info': {},
        'work_experience': [],
        'education': [],
        'skills': {'technical': [], 'soft': [], 'tools': []},
        'projects': []
    }
    
    lines = text.split('\n')
    
    # Extract personal info
    for line in lines[:10]:
        line = line.strip()
        
        # Email
        email_match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', line)
        if email_match:
            structured['personal_info']['email'] = email_match.group()
        
        # Phone
        phone_match = re.search(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', line)
        if phone_match:
            structured['personal_info']['phone'] = phone_match.group()
        
        # LinkedIn
        linkedin_match = re.search(r'linkedin\.com/in/[\w-]+', line)
        if linkedin_match:
            structured['personal_info']['linkedin'] = linkedin_match.group()
    
    # Extract work experience
    current_exp = {}
    for line in lines:
        line = line.strip()
        
        # Look for experience patterns
        if any(keyword in line.lower() for keyword in ['engineer', 'developer', 'manager', 'analyst', 'director']):
            if current_exp:
                structured['work_experience'].append(current_exp)
            current_exp = {
                'position': line,
                'company': line,
                'description': []
            }
        elif current_exp and len(line) > 10:
            current_exp['description'].append(line)
    
    if current_exp:
        structured['work_experience'].append(current_exp)
    
    # Extract skills
    tech_skills = ['python', 'java', 'javascript', 'sql', 'aws', 'docker', 'react', 'nodejs', 'git', 'c++', 'ros', 'ros2']
    for skill in tech_skills:
        if skill.lower() in text.lower():
            structured['skills']['technical'].append(skill)
    
    # Extract projects
    project_keywords = ['project', 'developed', 'built', 'created', 'implemented']
    for line in lines:
        if any(keyword in line.lower() for keyword in project_keywords):
            if len(line) > 10 and len(line) < 100:
                structured['projects'].append({
                    'name': line,
                    'description': line
                })
    
    # Extract education
    edu_keywords = ['university', 'college', 'bachelor', 'master', 'phd', 'btech', 'mtech']
    for line in lines:
        if any(keyword in line.lower() for keyword in edu_keywords):
            structured['education'].append({
                'institution': line,
                'degree': 'Degree'
            })
    
    return structured
