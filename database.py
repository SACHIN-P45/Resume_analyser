"""
Database models for Resume Analyzer
"""

from datetime import datetime, timezone
import json
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Resume(db.Model):
    """Model for storing resume files."""
    __tablename__ = 'resumes'
    
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    filepath = db.Column(db.String(255), nullable=False)
    candidate_name = db.Column(db.String(255), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Permanent file storage — binary content stored directly in the DB
    file_content = db.Column(db.LargeBinary, nullable=True)   # raw bytes of the uploaded file
    mime_type    = db.Column(db.String(100), nullable=True)    # e.g. 'application/pdf'
    
    # Relationship to analysis
    analysis = db.relationship('Analysis', backref='resume', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Resume {self.filename}>'


class Analysis(db.Model):
    """Model for storing resume analysis results."""
    __tablename__ = 'analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=False)
    analyzed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Contact information
    emails = db.Column(db.Text, nullable=True)
    phones = db.Column(db.Text, nullable=True)
    urls = db.Column(db.Text, nullable=True)
    
    # Extracted data
    skills = db.Column(db.Text, nullable=True)
    education_keywords = db.Column(db.Text, nullable=True)
    
    # Sections detected
    has_experience = db.Column(db.Boolean, default=False)
    has_education = db.Column(db.Boolean, default=False)
    has_skills = db.Column(db.Boolean, default=False)
    has_summary = db.Column(db.Boolean, default=False)
    has_projects = db.Column(db.Boolean, default=False)
    has_certifications = db.Column(db.Boolean, default=False)
    
    # Scores
    total_score = db.Column(db.Integer, default=0)
    grade = db.Column(db.String(2), nullable=True)
    word_count = db.Column(db.Integer, default=0)
    
    # Score breakdown
    contact_score = db.Column(db.Integer, default=0)
    skills_score = db.Column(db.Integer, default=0)
    education_score = db.Column(db.Integer, default=0)
    sections_score = db.Column(db.Integer, default=0)
    length_score = db.Column(db.Integer, default=0)
    
    # Suggestions
    suggestions = db.Column(db.Text, nullable=True)
    
    # Full analysis JSON storage for flexibility and future features
    full_analysis = db.Column(db.Text, nullable=True)  # Stores complete analysis as JSON
    
    def set_full_analysis(self, analysis_dict):
        """Set full analysis from dictionary"""
        self.full_analysis = json.dumps(analysis_dict)
    
    def get_full_analysis(self):
        """Get full analysis as dictionary"""
        if self.full_analysis:
            return json.loads(self.full_analysis)
        return None
    
    def __repr__(self):
        return f'<Analysis for Resume {self.resume_id}>'
