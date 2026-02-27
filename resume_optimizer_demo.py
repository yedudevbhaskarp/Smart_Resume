"""
Resume Optimization Platform Demo

This demo showcases the new Resume Optimization Platform that integrates
with the existing Career Recommendation System.
"""
import os
import sys
from pathlib import Path
from typing import Dict, Any

# Add src to path
sys.path.append(str(Path(__file__).parent / 'src'))

from src.resume_optimizer.integration import ResumeOptimizationIntegration
from src.resume_optimizer.export import ResumeExporter
from src.resume_parser import ResumeParser


def demo_resume_optimization():
    """Complete demo of the Resume Optimization Platform"""
    
    print("=" * 80)
    print("🚀 RESUME OPTIMIZATION PLATFORM DEMO")
    print("=" * 80)
    print()
    
    # Initialize the integration
    integration = ResumeOptimizationIntegration()
    exporter = ResumeExporter()
    
    # Sample resume text for demo
    sample_resume = """
    John Doe
    Email: john.doe@email.com
    Phone: (555) 123-4567
    
    SUMMARY
    Experienced software developer with expertise in Python and web development.
    
    EXPERIENCE
    Software Engineer | Tech Company | 2020-2023
    - Developed web applications using Python and Django
    - Worked on database design and optimization
    - Collaborated with cross-functional teams
    
    EDUCATION
    Bachelor of Engineering in Computer Science
    University of Technology | 2016-2020
    
    SKILLS
    Python, JavaScript, SQL, Django, React, Git
    
    PROJECTS
    E-commerce Platform
    - Built full-stack web application
    - Implemented user authentication
    - Integrated payment gateway
    """
    
    print("📄 ANALYZING SAMPLE RESUME...")
    print("-" * 50)
    
    # 1. Complete Resume Analysis
    print("\n1️⃣ COMPLETE RESUME ANALYSIS")
    print("-" * 30)
    
    complete_analysis = integration.complete_resume_analysis(sample_resume)
    
    print(f"📊 Overall Score: {complete_analysis['resume_analysis']['scores']['overall_score']:.1f}/100")
    print(f"🤖 ATS Score: {complete_analysis['resume_analysis']['scores']['ats_score']:.1f}/100")
    print(f"🔤 Keyword Score: {complete_analysis['resume_analysis']['scores']['keyword_score']:.1f}/100")
    print(f"📝 Formatting Score: {complete_analysis['resume_analysis']['scores']['formatting_score']:.1f}/100")
    print(f"⚠️  Issues Found: {len(complete_analysis['resume_analysis']['faults'])}")
    
    # Show top issues
    if complete_analysis['resume_analysis']['faults']:
        print("\n🔍 TOP ISSUES IDENTIFIED:")
        for fault in complete_analysis['resume_analysis']['faults'][:3]:
            severity_icon = "🔴" if fault['severity'] == 'critical' else "🟡" if fault['severity'] == 'high' else "🟠"
            print(f"  {severity_icon} {fault['description']}")
            if fault['suggestion']:
                print(f"     💡 {fault['suggestion']}")
    
    print(f"\n🎯 CAREER GUIDANCE:")
    print(complete_analysis['career_guidance'])
    
    # 2. Structured Data Conversion
    print("\n2️⃣ STRUCTURED DATA CONVERSION")
    print("-" * 30)
    
    structured_data = integration.optimization_api.convert_to_structured(sample_resume)
    
    print("📋 EXTRACTED STRUCTURED DATA:")
    print(f"  Name: {structured_data['personal_info'].get('name', 'Not found')}")
    print(f"  Email: {structured_data['personal_info'].get('email', 'Not found')}")
    print(f"  Phone: {structured_data['personal_info'].get('phone', 'Not found')}")
    summary = structured_data.get('summary')
    if summary:
        print(f"  Summary: {summary[:50]}...")
    else:
        print("  Summary: Not found")
    print(f"  Work Experience: {len(structured_data.get('work_experience', []))} positions")
    print(f"  Education: {len(structured_data.get('education', []))} degrees")
    print(f"  Projects: {len(structured_data.get('projects', []))} projects")
    print(f"  Skills: {list(structured_data.get('skills', {}).keys())}")
    
    # 3. Resume Optimization for Recommended Roles
    print("\n3️⃣ RESUME OPTIMIZATION FOR RECOMMENDED ROLES")
    print("-" * 45)
    
    optimization_result = integration.optimize_for_recommended_roles(sample_resume)
    
    print(f"🎯 Recommended Roles: {optimization_result['recommended_roles']}")
    
    for role, optimized in optimization_result['optimized_resumes'].items():
        print(f"\n📈 OPTIMIZATION FOR {role.upper()}:")
        print(f"  Optimization Score: {optimized['optimization_score']:.1f}/100")
        print(f"  Original Score: {optimized['original_analysis']['scores']['overall_score']:.1f}/100")
        print(f"  Improvement: {optimized['optimization_score'] - optimized['original_analysis']['scores']['overall_score']:.1f} points")
        
        # Show first few lines of optimized content
        optimized_lines = optimized['optimized_content'].split('\n')[:5]
        print("  Optimized Content Preview:")
        for line in optimized_lines:
            if line.strip():
                print(f"    {line}")
        print("    ...")
    
    # 4. Fault Analysis
    print("\n4️⃣ DETAILED FAULT ANALYSIS")
    print("-" * 30)
    
    fault_analysis = integration.optimization_api.get_fault_analysis(sample_resume)
    
    print(f"📊 FAULT BREAKDOWN:")
    print(f"  Total Faults: {fault_analysis['total_faults']}")
    print(f"  Critical: {fault_analysis['critical_faults']} 🔴")
    print(f"  High: {fault_analysis['high_faults']} 🟡")
    print(f"  Medium: {fault_analysis['medium_faults']} 🟠")
    print(f"  Low: {fault_analysis['low_faults']} 🟢")
    
    if fault_analysis['faults_by_category']:
        print(f"\n📂 FAULTS BY CATEGORY:")
        for category, faults in fault_analysis['faults_by_category'].items():
            print(f"  {category.title()}: {len(faults)} issues")
            for fault in faults[:2]:  # Show top 2 per category
                print(f"    - {fault['description']}")
    
    # 5. Generate Comprehensive Report
    print("\n5️⃣ COMPREHENSIVE REPORT GENERATION")
    print("-" * 35)
    
    report = integration.generate_resume_report(sample_resume)
    print(report)
    
    # 6. Export Resume Files
    print("\n6️⃣ EXPORTING RESUME FILES")
    print("-" * 25)
    
    # Get the first optimized resume for export demo
    if optimization_result['optimized_resumes']:
        first_role = list(optimization_result['optimized_resumes'].keys())[0]
        first_optimized = optimization_result['optimized_resumes'][first_role]
        
        print(f"📤 Exporting optimized resume for {first_role}...")
        
        # Export to all formats
        exported_files = exporter.export_all_formats(first_optimized, complete_analysis['resume_analysis'])
        
        print("✅ Exported files:")
        for format_type, file_path in exported_files.items():
            print(f"  {format_type.title()}: {file_path}")
        
        # Show the text resume content
        if 'text' in exported_files:
            print(f"\n📄 TEXT RESUME PREVIEW:")
            with open(exported_files['text'], 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')[:15]  # Show first 15 lines
                for line in lines:
                    print(f"  {line}")
                if len(content.split('\n')) > 15:
                    print("  ...")
    
    # 7. Save Results
    print("\n7️⃣ SAVING ANALYSIS RESULTS")
    print("-" * 30)
    
    # Create outputs directory
    outputs_dir = Path("outputs")
    outputs_dir.mkdir(exist_ok=True)
    
    # Save complete analysis
    analysis_file = integration.optimization_api.save_analysis(
        complete_analysis, "resume_analysis.json"
    )
    print(f"💾 Analysis saved to: {analysis_file}")
    
    # Save optimized resumes
    for role, optimized in optimization_result['optimized_resumes'].items():
        role_filename = f"optimized_resume_{role.lower().replace(' ', '_')}.json"
        optimized_file = integration.optimization_api.save_analysis(
            optimized, role_filename
        )
        print(f"💾 Optimized resume for {role} saved to: {optimized_file}")
    
    # Save report
    report_file = outputs_dir / "resume_report.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"💾 Report saved to: {report_file}")
    
    print("\n" + "=" * 80)
    print("🎉 DEMO COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    print("\n📁 Check the 'outputs' directory for all saved files:")
    print("  - resume_analysis.json: Complete analysis results")
    print("  - optimized_resume_*.json: Role-specific optimized resumes")
    print("  - optimized_resume_*.txt: Formatted text resumes")
    print("  - optimized_resume_*.md: Markdown format resumes")
    print("  - optimized_resume_*.html: HTML format resumes")
    print("  - resume_report.txt: Comprehensive text report")
    print("  - resume_analysis_report_*.txt: Detailed analysis reports")
    print("\n🚀 Your Resume Optimization Platform is ready to use!")
    print("\n📄 You can now open and use the exported resume files!")


def demo_with_real_resume():
    """Demo with a real resume file"""
    
    print("=" * 80)
    print("📄 DEMO WITH REAL RESUME FILE")
    print("=" * 80)
    print()
    
    # Initialize
    integration = ResumeOptimizationIntegration()
    parser = ResumeParser()
    
    # Look for resume files
    resume_dir = Path("resumes")
    if not resume_dir.exists():
        print("❌ No 'resumes' directory found. Please add resume files to analyze.")
        return
    
    resume_files = list(resume_dir.glob("*.pdf")) + list(resume_dir.glob("*.docx")) + list(resume_dir.glob("*.txt"))
    
    if not resume_files:
        print("❌ No resume files found in 'resumes' directory.")
        return
    
    # Process first resume found
    resume_file = resume_files[0]
    print(f"📄 Processing: {resume_file.name}")
    
    try:
        # Parse resume
        resume_text = parser.parse_resume(str(resume_file))
        print(f"✅ Resume parsed successfully ({len(resume_text)} characters)")
        
        # Run complete analysis
        print("\n🔍 Running complete analysis...")
        complete_analysis = integration.complete_resume_analysis(resume_text)
        
        # Show key results
        analysis = complete_analysis['resume_analysis']
        print(f"\n📊 RESULTS:")
        print(f"  Overall Score: {analysis['scores']['overall_score']:.1f}/100")
        print(f"  ATS Score: {analysis['scores']['ats_score']:.1f}/100")
        print(f"  Issues Found: {len(analysis['faults'])}")
        
        # Show career guidance
        print(f"\n🎯 CAREER GUIDANCE:")
        print(complete_analysis['career_guidance'])
        
        # Save results
        outputs_dir = Path("outputs")
        outputs_dir.mkdir(exist_ok=True)
        
        filename = f"analysis_{resume_file.stem}.json"
        saved_file = integration.optimization_api.save_analysis(
            complete_analysis, filename
        )
        print(f"\n💾 Results saved to: {saved_file}")
        
    except Exception as e:
        print(f"❌ Error processing resume: {e}")


if __name__ == "__main__":
    print("🚀 Resume Optimization Platform Demo")
    print("Choose demo type:")
    print("1. Sample Resume Demo")
    print("2. Real Resume File Demo")
    
    choice = input("\nEnter choice (1 or 2): ").strip()
    
    if choice == "1":
        demo_resume_optimization()
    elif choice == "2":
        demo_with_real_resume()
    else:
        print("❌ Invalid choice. Running sample demo...")
        demo_resume_optimization()
