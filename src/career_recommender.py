import json
from src.llm_client import call_llm

def load_prompt_template(filename: str):
    with open(f"prompts/{filename}", "r", encoding="utf-8") as f:
        return f.read()

def generate_career_guidance(resume_data: dict) -> str:
    prompt_template = load_prompt_template("career_resume_prompt.txt")

    prompt = prompt_template.format(
        skills=", ".join(resume_data.get("skills", [])),
        projects=", ".join(resume_data.get("projects", [])),
        other=", ".join(resume_data.get("other", [])),
        education=", ".join(resume_data.get("education", []) if isinstance(resume_data.get("education"), list) else [resume_data.get("education", "Engineering Student")]),
        experience=resume_data.get("experience", "Fresher")
    )

    return call_llm(prompt)

def generate_growth_plan(resume_data: dict) -> dict:
    """Generate a structured growth plan using LLM"""
    prompt_template = load_prompt_template("career_growth_prompt.txt")
    
    prompt = prompt_template.format(
        skills=", ".join(resume_data.get("skills", [])),
        projects=", ".join(resume_data.get("projects", [])),
        other=", ".join(resume_data.get("other", [])),
        education=", ".join(resume_data.get("education", []) if isinstance(resume_data.get("education"), list) else [resume_data.get("education", "Engineering Student")]),
        experience=resume_data.get("experience", "Fresher")
    )
    
    print("\n--- Generating Career Growth Plan via LLM ---")
    response = call_llm(prompt)
    print(f"LLM Response Length: {len(response)} chars")
    
    try:
        # Extract JSON from response (handling potential markdown formatting or prefix text)
        import re
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
        else:
            json_str = response.strip()
            
        growth_plan = json.loads(json_str)
        print("✅ Successfully parsed growth plan JSON from LLM")
        return growth_plan
        
    except Exception as e:
        print(f"❌ Error parsing growth plan JSON: {str(e)}")
        print(f"Raw response snippet: {response[:200]}...")
        
        # Return a sensible fallback if LLM fails to provide valid JSON
        return {
            "short_term": ["Identify target skills", "Build portfolio", "Network"],
            "medium_term": ["Gain experience", "Certifications", "Open source"],
            "long_term": ["Senior/Lead roles", "Specialization", "Mentoring"],
            "skill_roadmap": {
                "Professional Development": {
                    "current": "Level 1",
                    "target": "Level 2",
                    "resources": ["Industry Blogs", "Networking Events"]
                }
            },
            "certification_recommendations": ["Relevant Industry Certification"],
            "project_suggestions": ["Portfolio Project in Target Domain"]
        }
