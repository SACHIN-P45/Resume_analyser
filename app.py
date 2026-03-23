"""
Resume Analyzer - Flask Backend API
"""

import os
import io
import uuid
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Load environment variables (like GEMINI_API_KEY)
load_dotenv()

from database import db, Resume, Analysis
from resume_analyzer import ResumeAnalyzer

app = Flask(__name__, static_folder='static')
CORS(app)

# Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///resumes.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}

# Initialize database
db.init_app(app)

# Create uploads folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def run_migrations():
    """Auto-migrate DB to add any new columns to existing tables."""
    import sqlite3
    db_path = os.path.join(app.instance_path, 'resumes.db')
    if not os.path.exists(db_path):
        return  # fresh DB — db.create_all() handles it
    conn = sqlite3.connect(db_path)
    try:
        # Migrate analyses table
        cursor = conn.execute('PRAGMA table_info(analyses)')
        analyses_cols = {row[1] for row in cursor.fetchall()}
        for col_name, col_type in [('full_analysis', 'TEXT')]:
            if col_name not in analyses_cols:
                conn.execute(f'ALTER TABLE analyses ADD COLUMN {col_name} {col_type}')
                conn.commit()
                print(f'Migration: added column analyses.{col_name}')

        # Migrate resumes table (permanent file storage)
        cursor = conn.execute('PRAGMA table_info(resumes)')
        resumes_cols = {row[1] for row in cursor.fetchall()}
        for col_name, col_type in [('file_content', 'BLOB'), ('mime_type', 'TEXT')]:
            if col_name not in resumes_cols:
                conn.execute(f'ALTER TABLE resumes ADD COLUMN {col_name} {col_type}')
                conn.commit()
                print(f'Migration: added column resumes.{col_name}')
    finally:
        conn.close()

def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Serve the frontend."""
    return send_from_directory('static', 'index.html')


@app.route('/api/upload', methods=['POST'])
def upload_resume():
    """Upload and analyze a resume file."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '' or file.filename is None:
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Allowed: PDF, DOCX, TXT'}), 400
    
    try:
        # Generate unique filename
        original_filename = secure_filename(file.filename)
        if original_filename is None or original_filename == '':
            return jsonify({'error': 'Invalid filename'}), 400
        unique_id = str(uuid.uuid4())
        extension = original_filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{unique_id}.{extension}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)

        # Read file bytes BEFORE saving (for DB storage)
        file_bytes = file.read()
        mime_map = {'pdf': 'application/pdf', 'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'txt': 'text/plain'}
        mime_type = mime_map.get(extension, 'application/octet-stream')

        # Save file to disk (used for analysis)
        with open(filepath, 'wb') as f:
            f.write(file_bytes)
        
        # Analyze resume
        analyzer = ResumeAnalyzer()
        if not analyzer.load_file(filepath):
            os.remove(filepath)
            return jsonify({'error': 'Failed to parse resume file'}), 400
        
        analysis_results = analyzer.analyze()
        suggestions = analyzer.get_suggestions()
        
        # Get candidate name from form or filename, sanitize
        candidate_name = (request.form.get('name') or original_filename.rsplit('.', 1)[0]).strip()[:255]
        
        # Save to database (with permanent file content)
        resume = Resume(
            filename=original_filename,
            filepath=unique_filename,
            candidate_name=candidate_name,
            file_content=file_bytes,
            mime_type=mime_type
        )
        db.session.add(resume)
        db.session.flush()  # Get the resume ID
        
        # Save analysis (filter empty strings before joining)
        analysis = Analysis(
            resume_id=resume.id,
            emails=','.join(e for e in analysis_results['contact']['emails'] if e),
            phones=','.join(p for p in analysis_results['contact']['phones'] if p),
            urls=','.join(u for u in analysis_results['contact']['urls'] if u),
            skills=','.join(s for s in analysis_results['skills'] if s),
            education_keywords=','.join(k for k in analysis_results['education_keywords'] if k),
            has_experience=analysis_results['sections_detected'].get('experience', False),
            has_education=analysis_results['sections_detected'].get('education', False),
            has_skills=analysis_results['sections_detected'].get('skills', False),
            has_summary=analysis_results['sections_detected'].get('summary', False),
            has_projects=analysis_results['sections_detected'].get('projects', False),
            has_certifications=analysis_results['sections_detected'].get('certifications', False),
            total_score=analysis_results['score']['total'],
            grade=analysis_results['score']['grade'],
            word_count=analysis_results['score']['word_count'],
            contact_score=analysis_results['score']['breakdown']['contact_info'],
            skills_score=analysis_results['score']['breakdown']['skills'],
            education_score=analysis_results['score']['breakdown']['education'],
            sections_score=analysis_results['score']['breakdown']['sections'],
            length_score=analysis_results['score']['breakdown']['length'],
            suggestions='\n'.join(suggestions)
        )
        # Store full analysis for flexibility and future features
        analysis.set_full_analysis(analysis_results)
        db.session.add(analysis)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'resume_id': resume.id,
            'message': 'Resume uploaded and analyzed successfully',
            'analysis': format_analysis_response(resume, analysis)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/api/resumes', methods=['GET'])
def get_all_resumes():
    """Get all stored resumes with their analysis."""
    resumes = Resume.query.order_by(Resume.uploaded_at.desc()).all()
    
    result = []
    for resume in resumes:
        analysis = Analysis.query.filter_by(resume_id=resume.id).first()
        if analysis:
            result.append(format_analysis_response(resume, analysis))
    
    return jsonify({'resumes': result, 'count': len(result)})


@app.route('/api/resumes/<int:resume_id>', methods=['GET'])
def get_resume(resume_id):
    """Get a specific resume and its analysis."""
    resume = db.get_or_404(Resume, resume_id)
    analysis = Analysis.query.filter_by(resume_id=resume_id).first()
    
    if not analysis:
        return jsonify({'error': 'Analysis not found'}), 404
    
    return jsonify(format_analysis_response(resume, analysis))


@app.route('/api/resumes/<int:resume_id>', methods=['DELETE'])
def delete_resume(resume_id):
    """Delete a resume and its analysis."""
    resume = db.get_or_404(Resume, resume_id)
    
    # Delete file
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], resume.filepath)
    if os.path.exists(filepath):
        os.remove(filepath)
    
    # Delete from database
    Analysis.query.filter_by(resume_id=resume_id).delete()
    db.session.delete(resume)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Resume deleted successfully'})


@app.route('/api/resumes/<int:resume_id>/download', methods=['GET'])
def download_resume(resume_id):
    """Download the stored resume file from the database."""
    resume = db.get_or_404(Resume, resume_id)

    # Prefer DB-stored content (permanent)
    if resume.file_content:
        return send_file(
            io.BytesIO(resume.file_content),
            mimetype=resume.mime_type or 'application/octet-stream',
            as_attachment=True,
            download_name=resume.filename
        )

    # Fallback: serve from disk
    disk_path = os.path.join(app.config['UPLOAD_FOLDER'], resume.filepath)
    if os.path.exists(disk_path):
        return send_from_directory(
            app.config['UPLOAD_FOLDER'],
            resume.filepath,
            as_attachment=True,
            download_name=resume.filename
        )

    return jsonify({'error': 'File not found in database or on disk'}), 404


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get overall statistics."""
    total_resumes = Resume.query.count()
    analyses = Analysis.query.all()
    
    if not analyses:
        return jsonify({
            'total_resumes': 0,
            'average_score': 0,
            'grade_distribution': {},
            'top_skills': []
        })
    
    # Calculate average score
    avg_score = sum(a.total_score for a in analyses) / len(analyses)
    
    # Grade distribution
    grades = {}
    for a in analyses:
        grades[a.grade] = grades.get(a.grade, 0) + 1
    
    # Top skills
    skill_count = {}
    for a in analyses:
        if a.skills:
            for skill in a.skills.split(','):
                skill = skill.strip()
                if skill:
                    skill_count[skill] = skill_count.get(skill, 0) + 1
    
    top_skills = sorted(skill_count.items(), key=lambda x: x[1], reverse=True)[:10]
    
    return jsonify({
        'total_resumes': total_resumes,
        'average_score': round(avg_score, 1),
        'grade_distribution': grades,
        'top_skills': [{'skill': s[0], 'count': s[1]} for s in top_skills]
    })


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'ok', 'message': 'Resume Analyzer API is running'})


@app.route('/api/analyze-text', methods=['POST'])
def analyze_text():
    """Analyze resume text directly (without saving)."""
    data = request.get_json()
    
    if not data or 'text' not in data:
        return jsonify({'error': 'No text provided'}), 400
    
    analyzer = ResumeAnalyzer()
    analyzer.load_text(data['text'])
    analysis_results = analyzer.analyze()
    suggestions = analyzer.get_suggestions()
    
    return jsonify({
        'contact': analysis_results['contact'],
        'skills': analysis_results['skills'],
        'education_keywords': analysis_results['education_keywords'],
        'sections_detected': analysis_results['sections_detected'],
        'score': analysis_results['score'],
        'suggestions': suggestions
    })


def format_analysis_response(resume, analysis):
    """Format resume and analysis for API response."""
    return {
        'id': resume.id,
        'filename': resume.filename,
        'candidate_name': resume.candidate_name,
        'uploaded_at': resume.uploaded_at.isoformat(),
        'has_file': bool(resume.file_content),   # True = file stored permanently in DB
        'mime_type': resume.mime_type,
        'contact': {
            'emails': analysis.emails.split(',') if analysis.emails else [],
            'phones': analysis.phones.split(',') if analysis.phones else [],
            'urls': analysis.urls.split(',') if analysis.urls else []
        },
        'skills': analysis.skills.split(',') if analysis.skills else [],
        'education_keywords': analysis.education_keywords.split(',') if analysis.education_keywords else [],
        'sections': {
            'experience': analysis.has_experience,
            'education': analysis.has_education,
            'skills': analysis.has_skills,
            'summary': analysis.has_summary,
            'projects': analysis.has_projects,
            'certifications': analysis.has_certifications
        },
        'score': {
            'total': analysis.total_score,
            'grade': analysis.grade,
            'word_count': analysis.word_count,
            'breakdown': {
                'contact_info': analysis.contact_score,
                'skills': analysis.skills_score,
                'education': analysis.education_score,
                'sections': analysis.sections_score,
                'length': analysis.length_score
            }
        },
        'suggestions': analysis.suggestions.split('\n') if analysis.suggestions else []
    }


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        run_migrations()
    print("\nResume Analyzer API Server")
    print("=" * 40)
    print("Server running at: http://localhost:5000")
    print("API Endpoints:")
    print("  POST /api/upload               - Upload and analyze resume")
    print("  GET  /api/resumes              - Get all resumes")
    print("  GET  /api/resumes/<id>         - Get specific resume")
    print("  GET  /api/resumes/<id>/download - Download stored resume file")
    print("  DELETE /api/resumes/<id>       - Delete resume")
    print("  GET  /api/stats                - Get statistics")
    print("  POST /api/analyze-text         - Analyze text directly")
    print("=" * 40)
    app.run(debug=True, port=5000)
