# Smart Resume Screening & Career Recommendation System

A Python-based system for automated resume screening and career recommendations using NLP and machine learning.

## Project Structure

```
smart_resume_system/
│
├── data/
│   ├── resumes/          # Sample resumes (pdf/docx/txt)
│   └── job_roles.csv     # Career dataset
│
├── src/
│   ├── preprocess.py            # NLP text cleaning
│   ├── feature_extraction.py    # TF-IDF feature extraction
│   └── recommender.py           # Career recommendation logic
│
├── app.py                # Main application
├── requirements.txt      # Dependencies
└── README.md
```

## Setup

1. Create a virtual environment:
   ```
   python -m venv venv
   .\venv\Scripts\activate
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Download NLTK data:
   ```python
   import nltk
   nltk.download('punkt')
   nltk.download('stopwords')
   ```

## Usage

1. Place your resume files in the `data/resumes/` directory
2. Run the application:
   ```
   python app.py
   ```

## Features (Day 1)
- Resume text extraction from PDF, DOCX, and TXT files
- NLP text preprocessing
- TF-IDF feature extraction
- Basic console output for verification
