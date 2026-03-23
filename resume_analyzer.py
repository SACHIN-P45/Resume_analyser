"""
Resume Analyzer - A simple tool to analyze resumes and extract key information
"""

import re
import os
import json
from pathlib import Path

try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

class ResumeAnalyzer:
    """Main class for analyzing resumes and extracting information."""
    
    # Common skills to look for in resumes
    COMMON_SKILLS = [
        # Programming Languages
        'python', 'java', 'javascript', 'c++', 'c#', 'ruby', 'php', 'swift', 'kotlin', 'go',
        'typescript', 'rust', 'scala', 'r', 'matlab', 'perl', 'sql', 'html', 'css',
        # Frameworks & Libraries
        'react', 'angular', 'vue', 'django', 'flask', 'spring', 'node.js', 'express',
        'tensorflow', 'pytorch', 'pandas', 'numpy', 'scikit-learn', 'keras',
        # Tools & Technologies
        'git', 'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'linux', 'jenkins',
        'jira', 'agile', 'scrum', 'rest api', 'graphql', 'mongodb', 'postgresql',
        'mysql', 'redis', 'elasticsearch', 'kafka', 'spark',
        # Soft Skills
        'leadership', 'communication', 'teamwork', 'problem solving', 'analytical',
        'project management', 'time management', 'critical thinking'
    ]
    
    # Education keywords
    EDUCATION_KEYWORDS = [
        'bachelor', 'master', 'phd', 'doctorate', 'b.s.', 'b.a.', 'm.s.', 'm.a.',
        'mba', 'degree', 'university', 'college', 'institute', 'school',
        'computer science', 'engineering', 'business', 'information technology'
    ]
    
    # Section headers
    SECTION_HEADERS = {
        'experience': ['experience', 'work history', 'employment', 'professional experience', 'work experience'],
        'education': ['education', 'academic', 'qualifications', 'academic background'],
        'skills': ['skills', 'technical skills', 'core competencies', 'expertise', 'proficiencies'],
        'summary': ['summary', 'objective', 'profile', 'about me', 'professional summary'],
        'projects': ['projects', 'personal projects', 'key projects'],
        'certifications': ['certifications', 'certificates', 'credentials', 'licenses']
    }
    
    def __init__(self):
        self.text = ""
        self.analysis_results = {}
    
    def load_text(self, text: str) -> None:
        """Load resume text for analysis."""
        self.text = text.lower()
        self.analysis_results = {}
    
    def load_file(self, file_path: str) -> bool:
        """Load resume from a file (supports .txt, .pdf, .docx)."""
        path = Path(file_path)
        
        if not path.exists():
            print(f"Error: File not found: {file_path}")
            return False
        
        extension = path.suffix.lower()
        
        try:
            if extension == '.txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.text = f.read().lower()
                return True
            
            elif extension == '.pdf':
                return self._load_pdf(file_path)
            
            elif extension == '.docx':
                return self._load_docx(file_path)
            
            else:
                print(f"Error: Unsupported file format: {extension}")
                return False
                
        except Exception as e:
            print(f"Error loading file: {e}")
            return False
    
    def _load_pdf(self, file_path: str) -> bool:
        """Load text from PDF file."""
        try:
            from pdfminer.high_level import extract_text
            self.text = extract_text(file_path).lower()
            return True
        except ImportError:
            print("Error: pdfminer.six is not installed. Run: pip install pdfminer.six")
            return False
        except Exception as e:
            print(f"Error reading PDF: {e}")
            return False
    
    def _load_docx(self, file_path: str) -> bool:
        """Load text from DOCX file."""
        try:
            from docx import Document
            doc = Document(file_path)
            self.text = '\n'.join([para.text for para in doc.paragraphs]).lower()
            return True
        except ImportError:
            print("Error: python-docx is not installed. Run: pip install python-docx")
            return False
        except Exception as e:
            print(f"Error reading DOCX: {e}")
            return False
    
    def extract_email(self) -> list:
        """Extract email addresses from resume."""
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = re.findall(email_pattern, self.text)
        return list(set(emails))
    
    def extract_phone(self) -> list:
        """Extract phone numbers from resume."""
        phone_patterns = [
            r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b',  # US format
            r'\b\(\d{3}\)\s*\d{3}[-.\s]?\d{4}\b',   # (XXX) XXX-XXXX
            r'\b\+\d{1,3}[-.\s]?\d{3,4}[-.\s]?\d{3,4}[-.\s]?\d{3,4}\b'  # International
        ]
        phones = []
        for pattern in phone_patterns:
            phones.extend(re.findall(pattern, self.text))
        return list(set(phones))
    
    def extract_skills(self) -> list:
        """Extract skills mentioned in the resume."""
        found_skills = []
        for skill in self.COMMON_SKILLS:
            # Use word boundaries for more accurate matching
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, self.text):
                found_skills.append(skill.title())
        return sorted(list(set(found_skills)))
    
    def extract_education(self) -> list:
        """Extract education-related information."""
        found_education = []
        for keyword in self.EDUCATION_KEYWORDS:
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, self.text):
                found_education.append(keyword.title())
        return sorted(list(set(found_education)))
    
    def extract_urls(self) -> list:
        """Extract URLs (LinkedIn, GitHub, Portfolio, etc.)."""
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        urls = re.findall(url_pattern, self.text)
        return list(set(urls))
    
    def detect_sections(self) -> dict:
        """Detect which sections are present in the resume."""
        detected = {}
        for section, keywords in self.SECTION_HEADERS.items():
            for keyword in keywords:
                pattern = r'\b' + re.escape(keyword) + r'\b'
                if re.search(pattern, self.text):
                    detected[section] = True
                    break
            if section not in detected:
                detected[section] = False
        return detected
    
    def calculate_score(self) -> dict:
        """Calculate a resume score based on various factors."""
        scores = {
            'contact_info': 0,
            'skills': 0,
            'education': 0,
            'sections': 0,
            'length': 0
        }
        
        # Contact info score (max 20)
        if self.extract_email():
            scores['contact_info'] += 10
        if self.extract_phone():
            scores['contact_info'] += 10
        
        # Skills score (max 30)
        skills = self.extract_skills()
        scores['skills'] = min(30, len(skills) * 3)
        
        # Education score (max 20)
        education = self.extract_education()
        scores['education'] = min(20, len(education) * 5)
        
        # Sections score (max 20)
        sections = self.detect_sections()
        sections_present = sum(1 for v in sections.values() if v)
        scores['sections'] = min(20, sections_present * 4)
        
        # Length score (max 10)
        word_count = len(self.text.split())
        if 200 <= word_count <= 800:
            scores['length'] = 10
        elif 100 <= word_count < 200 or 800 < word_count <= 1200:
            scores['length'] = 5
        
        total = sum(scores.values())
        
        return {
            'breakdown': scores,
            'total': total,
            'grade': self._get_grade(total),
            'word_count': word_count
        }
    
    def _get_grade(self, score: int) -> str:
        """Convert score to letter grade."""
        if score >= 90:
            return 'A'
        elif score >= 80:
            return 'B'
        elif score >= 70:
            return 'C'
        elif score >= 60:
            return 'D'
        else:
            return 'F'
    
    def analyze(self) -> dict:
        """Perform complete resume analysis."""
        if not self.text:
            return {'error': 'No resume text loaded'}
            
        # 1. Try Gemini AI Analysis First
        api_key = os.environ.get("GEMINI_API_KEY")
        if HAS_GEMINI and api_key:
            try:
                print("Analyzing resume with Google Gemini AI...")
                genai.configure(api_key=api_key)
                
                # Setup generation config to demand JSON structure
                generation_config = {
                  "temperature": 0.2,
                  "top_p": 0.95,
                  "top_k": 40,
                  "max_output_tokens": 8192,
                  "response_mime_type": "application/json",
                }
                
                model = genai.GenerativeModel(
                    model_name="gemini-1.5-pro",
                    generation_config=generation_config
                )
                
                prompt = """
You are an expert technical recruiter and resume analyzer.
Analyze the following resume text and extract the information into a strict JSON format matching this exact schema:

{
  "contact": {
    "emails": ["list", "of", "all", "emails"],
    "phones": ["list", "of", "all", "phones"],
    "urls": ["list", "of", "linkedin/github/portfolio", "urls"]
  },
  "skills": ["list", "all", "technical and soft", "skills", "found"],
  "education_keywords": ["list", "degrees", "universities", "etc"],
  "sections_detected": {
    "experience": true/false if present,
    "education": true/false if present,
    "skills": true/false if present,
    "summary": true/false if present,
    "projects": true/false if present,
    "certifications": true/false if present
  },
  "score": {
    "total": integer 0 to 100 based on completeness and quality,
    "grade": "String A, B, C, D, or F based on total score",
    "word_count": integer approximate word count of the text,
    "breakdown": {
      "contact_info": integer max 20,
      "skills": integer max 30,
      "education": integer max 20,
      "sections": integer max 20,
      "length": integer max 10
    }
  },
  "suggestions": [
    "✅ Positive observation",
    "⚠️ Warning about missing info or structure",
    "💡 Tip for improvement"
  ]
}

RESUME TEXT TO ANALYZE:
""" + self.text

                response = model.generate_content(prompt)
                ai_results = json.loads(response.text)
                
                # Guarantee 'suggestions' exists in the top level of analysis_results
                if 'suggestions' not in ai_results:
                    ai_results['suggestions'] = []
                
                self.analysis_results = ai_results
                return self.analysis_results
            
            except Exception as e:
                print(f"Gemini AI Analytics failed ({e}). Falling back to heuristic analysis...")

        # 2. Fallback to Heuristic Analysis
        print("Running heuristic fallback analysis...")
        self.analysis_results = {
            'contact': {
                'emails': self.extract_email(),
                'phones': self.extract_phone(),
                'urls': self.extract_urls()
            },
            'skills': self.extract_skills(),
            'education_keywords': self.extract_education(),
            'sections_detected': self.detect_sections(),
            'score': self.calculate_score()
        }
        
        return self.analysis_results
    
    def get_suggestions(self) -> list:
        """Generate improvement suggestions based on analysis."""
        if not self.analysis_results:
            self.analyze()
        
        # If AI generated suggestions, use them directly
        if 'suggestions' in self.analysis_results and self.analysis_results['suggestions']:
            return self.analysis_results['suggestions']
        
        suggestions = []
        
        # Contact info suggestions
        if not self.analysis_results['contact']['emails']:
            suggestions.append("⚠️ Add an email address to your resume")
        if not self.analysis_results['contact']['phones']:
            suggestions.append("⚠️ Add a phone number to your resume")
        if not self.analysis_results['contact']['urls']:
            suggestions.append("💡 Consider adding LinkedIn or GitHub profile links")
        
        # Skills suggestions
        if len(self.analysis_results['skills']) < 5:
            suggestions.append("💡 Add more relevant technical skills to your resume")
        
        # Section suggestions
        sections = self.analysis_results['sections_detected']
        if not sections.get('summary'):
            suggestions.append("💡 Add a professional summary or objective section")
        if not sections.get('experience'):
            suggestions.append("⚠️ Add a work experience section")
        if not sections.get('education'):
            suggestions.append("⚠️ Add an education section")
        if not sections.get('skills'):
            suggestions.append("💡 Add a dedicated skills section")
        
        # Length suggestions
        word_count = self.analysis_results['score']['word_count']
        if word_count < 200:
            suggestions.append("⚠️ Your resume seems too short. Add more details about your experience")
        elif word_count > 1200:
            suggestions.append("💡 Your resume might be too long. Consider condensing to 1-2 pages")
        
        if not suggestions:
            suggestions.append("✅ Your resume looks good! Keep it updated regularly.")
        
        return suggestions
    
    def print_report(self) -> None:
        """Print a formatted analysis report."""
        if not self.analysis_results:
            self.analyze()
        
        print("\n" + "=" * 60)
        print("               RESUME ANALYSIS REPORT")
        print("=" * 60)
        
        # Contact Information
        print("\n📧 CONTACT INFORMATION")
        print("-" * 40)
        contact = self.analysis_results['contact']
        print(f"  Emails: {', '.join(contact['emails']) if contact['emails'] else 'Not found'}")
        print(f"  Phones: {', '.join(contact['phones']) if contact['phones'] else 'Not found'}")
        print(f"  URLs: {', '.join(contact['urls'][:3]) if contact['urls'] else 'Not found'}")
        
        # Skills
        print("\n🔧 SKILLS DETECTED")
        print("-" * 40)
        skills = self.analysis_results['skills']
        if skills:
            for i in range(0, len(skills), 5):
                print(f"  {', '.join(skills[i:i+5])}")
        else:
            print("  No common skills detected")
        
        # Education Keywords
        print("\n🎓 EDUCATION KEYWORDS")
        print("-" * 40)
        education = self.analysis_results['education_keywords']
        if education:
            print(f"  {', '.join(education)}")
        else:
            print("  No education keywords detected")
        
        # Sections
        print("\n📋 SECTIONS DETECTED")
        print("-" * 40)
        sections = self.analysis_results['sections_detected']
        for section, present in sections.items():
            status = "✓" if present else "✗"
            print(f"  [{status}] {section.title()}")
        
        # Score
        print("\n📊 RESUME SCORE")
        print("-" * 40)
        score = self.analysis_results['score']
        print(f"  Total Score: {score['total']}/100 (Grade: {score['grade']})")
        print(f"  Word Count: {score['word_count']}")
        print("\n  Breakdown:")
        for category, points in score['breakdown'].items():
            print(f"    - {category.replace('_', ' ').title()}: {points} pts")
        
        # Suggestions
        print("\n💡 SUGGESTIONS FOR IMPROVEMENT")
        print("-" * 40)
        for suggestion in self.get_suggestions():
            print(f"  {suggestion}")
        
        print("\n" + "=" * 60)


def main():
    """Main function to run the resume analyzer."""
    print("\n🔍 Resume Analyzer - Simple Resume Analysis Tool")
    print("=" * 50)
    
    analyzer = ResumeAnalyzer()
    
    # Demo with sample resume text
    sample_resume = """
    John Doe
    Software Engineer
    Email: john.doe@email.com
    Phone: (555) 123-4567
    LinkedIn: https://linkedin.com/in/johndoe
    GitHub: https://github.com/johndoe
    
    PROFESSIONAL SUMMARY
    Experienced software engineer with 5+ years of experience in full-stack development.
    Strong background in Python, JavaScript, and cloud technologies.
    
    WORK EXPERIENCE
    
    Senior Software Engineer | Tech Company Inc.
    January 2020 - Present
    - Developed and maintained web applications using React and Node.js
    - Implemented RESTful APIs using Python and Django
    - Led a team of 3 developers on various projects
    - Improved application performance by 40%
    
    Software Developer | StartUp Corp
    June 2017 - December 2019
    - Built responsive web applications using HTML, CSS, and JavaScript
    - Worked with MongoDB and PostgreSQL databases
    - Participated in agile/scrum development processes
    
    EDUCATION
    
    Bachelor of Science in Computer Science
    University of Technology, 2017
    
    SKILLS
    - Programming: Python, JavaScript, TypeScript, Java, SQL
    - Frameworks: React, Django, Flask, Node.js, Express
    - Tools: Git, Docker, AWS, Linux, Jenkins
    - Soft Skills: Leadership, Communication, Problem Solving, Teamwork
    
    CERTIFICATIONS
    - AWS Certified Developer
    - Google Cloud Professional
    
    PROJECTS
    - E-commerce Platform: Built a full-stack e-commerce site using React and Django
    - Data Analytics Dashboard: Created interactive dashboards using Python and Pandas
    """
    
    print("\n📝 Analyzing sample resume...")
    analyzer.load_text(sample_resume)
    analyzer.print_report()
    
    print("\n" + "-" * 50)
    print("To analyze your own resume, you can:")
    print("1. Import ResumeAnalyzer and call analyzer.load_file('path/to/resume.pdf')")
    print("2. Or call analyzer.load_text('your resume text here')")
    print("-" * 50)


if __name__ == "__main__":
    main()
