import os
import sys
import pandas as pd
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

from src.resume_parser import ResumeParser
from src.preprocess import preprocess_text
from src.feature_extraction import FeatureExtractor
from src.resume_info_extractor import ResumeInfoExtractor
from src.keyword_classifier import KeywordClassifier
from src.career_recommender import generate_career_guidance



def load_job_roles(file_path: str) -> pd.DataFrame:
    """
    Load the job roles dataset from a CSV file.
    
    Args:
        file_path (str): Path to the job_roles.csv file
        
    Returns:
        pd.DataFrame: DataFrame containing job roles and required skills
    """
    try:
        return pd.read_csv(file_path)
    except Exception as e:
        print(f"Error loading job roles: {e}")
        return pd.DataFrame()

def process_resume(file_path: str) -> Optional[Dict[str, Any]]:
    """
    Process a resume file and extract relevant information.
    
    Args:
        file_path (str): Path to the resume file
        
    Returns:
        Optional[Dict[str, Any]]: Dictionary containing resume information, or None if processing failed
    """
    try:
        print(f"\n{'='*50}")
        print(f"Processing resume: {os.path.basename(file_path)}")
        print("-" * 50)
        
        # Step 1: Extract raw text from resume
        print("1. Extracting text from resume...")
        raw_text = ResumeParser.load_and_parse_resume(file_path)
        
        if not raw_text:
            print("Error: Failed to extract text from resume.")
            return None
            
        print(f"   Extracted {len(raw_text)} characters.")
        
        # Step 2: Preprocess the text
        print("2. Preprocessing text...")
        processed_text = preprocess_text(raw_text)
        
        if not processed_text:
            print("Error: Failed to preprocess text.")
            return None
            
        print(f"   Preprocessed text length: {len(processed_text)} characters")
        
        return {
            'filename': os.path.basename(file_path),
            'raw_text': raw_text,
            'processed_text': processed_text
        }
        
    except Exception as e:
        print(f"Error processing resume: {e}")
        return None

def main():
    """Main function to run the resume screening system."""
    print("\n" + "="*50)
    print("SMART RESUME SCREENING SYSTEM")
    print("="*50)
    
    # Define paths
    base_dir = Path(__file__).parent
    data_dir = base_dir / 'data'
    resumes_dir = data_dir / 'resumes'
    job_roles_file = data_dir / 'job_roles.csv'
    
    # Check if required directories exist
    if not resumes_dir.exists():
        print(f"Creating resumes directory: {resumes_dir}")
        resumes_dir.mkdir(parents=True, exist_ok=True)
    
    if not job_roles_file.exists():
        print(f"Error: Job roles file not found at {job_roles_file}")
        print("Please ensure the job_roles.csv file exists in the data directory.")
        return
    
    # Load job roles
    print("\nLoading job roles...")
    job_roles_df = load_job_roles(job_roles_file)
    
    if job_roles_df.empty:
        print("Error: No job roles found. Please check the job_roles.csv file.")
        return
    
    print(f"Loaded {len(job_roles_df)} job roles.")
    
    # Get list of resume files
    resume_files = list(resumes_dir.glob('*.*'))
    
    if not resume_files:
        print(f"\nNo resume files found in {resumes_dir}")
        print("Please add some resume files (PDF, DOCX, or TXT) to the resumes directory.")
        return
    
    print(f"\nFound {len(resume_files)} resume(s) to process.")
    
    # Process each resume
    processed_resumes = []
    for resume_file in resume_files:
        resume_data = process_resume(str(resume_file))
        if resume_data:
            processed_resumes.append(resume_data)
    
    if not processed_resumes:
        print("\nNo resumes were successfully processed. Exiting.")
        return
    
    # Extract processed texts for TF-IDF
    processed_texts = [resume['processed_text'] for resume in processed_resumes]
    
    # Initialize and fit the TF-IDF vectorizer
    print("\nExtracting features using TF-IDF...")
    feature_extractor = FeatureExtractor(max_features=1000, ngram_range=(1, 2), min_df=1, max_df=1.0)
    
    try:
        # Fit and transform the documents
        tfidf_matrix = feature_extractor.fit_transform(processed_texts)
        
        # Get matrix information
        matrix_info = feature_extractor.get_feature_matrix_info(tfidf_matrix)
        
        print("\nTF-IDF Feature Matrix Information:")
        print(f"- Shape: {matrix_info['shape']} (documents x features)")
        print(f"- Non-zero elements: {matrix_info['num_nonzero_elements']}")
        print(f"- Sparsity: {matrix_info['sparsity']:.2%}")
        print(f"- Avg. non-zero per document: {matrix_info['average_nonzero_per_doc']:.1f}")
        print(f"- Max TF-IDF score: {matrix_info['max_tfidf']:.4f}")
        print(f"- Min non-zero TF-IDF score: {matrix_info['min_tfidf']:.4f}")
        
        # Show top keywords for each resume
        print("\nTop Keywords for Each Resume:")
        for i, resume in enumerate(processed_resumes):
            print(f"\nResume: {resume['filename']}")
            top_keywords = feature_extractor.get_top_keywords(resume['processed_text'], top_n=10)
            for keyword, score in top_keywords:
                print(f"  - {keyword}: {score:.4f}")
        
        # NEW: Classified TF-IDF Output
        print("\n" + "="*50)
        print("CLASSIFIED TF-IDF OUTPUT")
        print("="*50)
        
        classifier = KeywordClassifier()
        
        # Use enhanced classification with training data
        for resume in processed_resumes:
            resume_name = resume['filename']
            print(f"\nResume: {resume_name}")
            
            top_keywords = feature_extractor.get_top_keywords(
                resume['processed_text'],
                top_n=20
            )
            
            keyword_list = [str(kw) for kw, _ in top_keywords]
            classified = classifier.classify_with_training(keyword_list)
            
            # Extract categories for career guidance
            skills = classified.get("SKILLS", [])
            projects = classified.get("PROJECTS", [])
            other_keywords = classified.get("OTHER", [])
            education = classified.get("EDUCATION", [])
            experience = classified.get("EXPERIENCE", [])
            
            for category, values in classified.items():
                if values:
                    print(f"\n{category}:")
                    for v in values:
                        print(f"  - {v}")
            
            print("\n" + "="*50)
            print("CAREER & RESUME GUIDANCE")
            print("="*50)
            
            resume_data = {
                "skills": skills,
                "projects": projects,
                "other": other_keywords,
                "education": education,
                "experience": experience
            }
            
            llm_output = generate_career_guidance(resume_data)
            
            print("\n===== CAREER & RESUME GUIDANCE =====\n")
            print(llm_output)
            
            os.makedirs("outputs", exist_ok=True)
            
            with open("outputs/llm_results.json", "a", encoding="utf-8") as f:
                json.dump(
                    {
                        "resume": resume_name,
                        "llm_response": llm_output
                    },
                    f,
                    indent=4
                )
        
    except Exception as e:
        print(f"Error during feature extraction: {e}")
        return
    
    print("\n" + "="*50)
    print("RESUME PROCESSING COMPLETE")
    print("="*50)
    print(f"Successfully processed {len(processed_resumes)} resume(s).")

if __name__ == "__main__":
    main()