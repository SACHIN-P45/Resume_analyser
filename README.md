# Resume Analyzer

A full-stack Python web application to upload, analyze, store, and view resume analysis results.

## Features

- **File Support**: Parse `.txt`, `.pdf`, and `.docx` resume files
- **Contact Extraction**: Find emails, phone numbers, and URLs (LinkedIn, GitHub)
- **Skills Detection**: Identify 50+ technical and soft skills
- **Section Detection**: Experience, Education, Skills, Summary, Projects, Certifications
- **Resume Scoring**: Get a score out of 100 with letter grade (A-F)
- **Improvement Suggestions**: Actionable tips to improve your resume
- **Data Storage**: SQLite database to store all resumes and analysis
- **Web Interface**: Modern responsive UI with drag-and-drop upload
- **Analytics Dashboard**: View statistics and trends across all resumes

## Project Structure

```
resume/
├── app.py                 # Flask backend API server
├── database.py            # SQLAlchemy database models
├── resume_analyzer.py     # Core resume analysis logic
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── uploads/              # Uploaded resume files
├── static/
│   ├── index.html        # Frontend HTML
│   ├── styles.css        # CSS styles
│   └── app.js            # Frontend JavaScript
└── instance/
    └── resumes.db        # SQLite database (auto-created)
```

## Installation

1. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Running the Application

Start the Flask server:

```bash
python app.py
```

Then open your browser to: **http://localhost:5000**

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Serve frontend |
| POST | `/api/upload` | Upload and analyze resume |
| GET | `/api/resumes` | Get all stored resumes |
| GET | `/api/resumes/<id>` | Get specific resume |
| DELETE | `/api/resumes/<id>` | Delete a resume |
| GET | `/api/stats` | Get analytics statistics |
| POST | `/api/analyze-text` | Analyze text directly |

## Usage

### Web Interface

1. Open http://localhost:5000 in your browser
2. Drag and drop a resume file (PDF, DOCX, or TXT)
3. Click "Analyze Resume" to process
4. View the analysis results with score and suggestions
5. Check the "History" tab to see all analyzed resumes
6. View the "Statistics" tab for analytics dashboard

### API Usage

```python
import requests

# Upload and analyze a resume
with open('resume.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:5000/api/upload',
        files={'file': f},
        data={'name': 'John Doe'}
    )
    print(response.json())

# Get all resumes
response = requests.get('http://localhost:5000/api/resumes')
print(response.json())

# Get statistics
response = requests.get('http://localhost:5000/api/stats')
print(response.json())
```

## Scoring Breakdown

| Category | Max Points | Criteria |
|----------|------------|----------|
| Contact Info | 20 | Email (10) + Phone (10) |
| Skills | 30 | 3 points per skill detected |
| Education | 20 | 5 points per education keyword |
| Sections | 20 | 4 points per section present |
| Length | 10 | Optimal: 200-800 words |

## Grade Scale

- **A**: 90-100 points
- **B**: 80-89 points
- **C**: 70-79 points
- **D**: 60-69 points
- **F**: Below 60 points

## License

MIT License - Feel free to use and modify as needed.
