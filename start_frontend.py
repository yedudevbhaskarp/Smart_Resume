"""
Startup script for the Resume Optimization Platform Frontend
"""
import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / 'src'))
sys.path.insert(0, str(project_root / 'frontend'))

def main():
    """Start the Flask frontend application"""
    # Fix for Windows Unicode issues with emojis
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    print("🚀 Starting Resume Optimization Platform Frontend...")
    print("=" * 50)
    
    # Check if required directories exist
    required_dirs = ['uploads', 'outputs', 'frontend/templates']
    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        if not dir_path.exists():
            print(f"📁 Creating directory: {dir_name}")
            dir_path.mkdir(exist_ok=True)
    
    # Check if spaCy model is installed
    try:
        import spacy
        nlp = spacy.load("en_core_web_sm")
        print("✅ spaCy model loaded successfully")
    except OSError:
        print("⚠️  spaCy model not found. Please run:")
        print("   python -m spacy download en_core_web_sm")
        print("   Then restart the application")
        return
    
    # Start the Flask app
    try:
        from app import app
        print("🌐 Starting web server on http://localhost:5000")
        print("📱 Open your browser and navigate to:")
        print("   http://localhost:5000")
        print("=" * 50)
        print("🎯 Available Routes:")
        print("   • / - Main Dashboard")
        print("   • /resume-optimization - Resume Optimization")
        print("   • /career-recommendation - Career Guidance")
        print("=" * 50)
        print("🔄 Server is running. Press Ctrl+C to stop.")
        
        app.run(debug=True, host='0.0.0.0', port=5000)
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please ensure all dependencies are installed:")
        print("   pip install -r requirements.txt")
    except Exception as e:
        print(f"❌ Error starting server: {e}")

if __name__ == "__main__":
    main()
