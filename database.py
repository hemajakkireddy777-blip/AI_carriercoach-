import sqlite3
import json
from datetime import datetime
from config import Config

def get_db_connection():
    """Returns a SQLite connection with row factory enabled."""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Initializes the database schema if tables do not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS interviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_name TEXT,
        target_role TEXT NOT NULL,
        difficulty TEXT NOT NULL DEFAULT 'Mid-Level',
        github_username TEXT,
        resume_filename TEXT,
        skills_summary TEXT,
        resume_data TEXT,
        github_data TEXT,
        status TEXT NOT NULL DEFAULT 'setup',
        overall_score REAL DEFAULT 0.0,
        correctness_avg REAL DEFAULT 0.0,
        technical_avg REAL DEFAULT 0.0,
        clarity_avg REAL DEFAULT 0.0,
        completeness_avg REAL DEFAULT 0.0,
        strengths TEXT,
        weaknesses TEXT,
        improvements TEXT,
        study_topics TEXT,
        summary_notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS interview_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        interview_id INTEGER NOT NULL,
        question_index INTEGER NOT NULL,
        question_text TEXT NOT NULL,
        category TEXT,
        difficulty TEXT,
        context_source TEXT,
        ideal_key_points TEXT,
        user_answer TEXT,
        is_answered INTEGER DEFAULT 0,
        correctness_score REAL DEFAULT 0.0,
        technical_score REAL DEFAULT 0.0,
        clarity_score REAL DEFAULT 0.0,
        completeness_score REAL DEFAULT 0.0,
        overall_score REAL DEFAULT 0.0,
        feedback_text TEXT,
        strengths TEXT,
        improvements TEXT,
        model_answer TEXT,
        evaluated_at TIMESTAMP,
        FOREIGN KEY (interview_id) REFERENCES interviews(id) ON DELETE CASCADE
    );
    """)
    
    conn.commit()
    conn.close()

def create_interview(candidate_name, target_role, difficulty, github_username, resume_filename, resume_data, github_data):
    """Creates a new interview record in the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    skills = resume_data.get("skills", [])
    skills_summary = ", ".join(skills[:15]) if isinstance(skills, list) else str(skills)
    
    cursor.execute("""
        INSERT INTO interviews (
            candidate_name, target_role, difficulty, github_username, resume_filename,
            skills_summary, resume_data, github_data, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'in_progress')
    """, (
        candidate_name or "Candidate",
        target_role or "Software Engineer",
        difficulty or "Mid-Level",
        github_username or "",
        resume_filename or "",
        skills_summary,
        json.dumps(resume_data or {}),
        json.dumps(github_data or {}),
    ))
    
    interview_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return interview_id

def save_interview_questions(interview_id, questions):
    """Saves generated questions for an interview."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    for idx, q in enumerate(questions, start=1):
        cursor.execute("""
            INSERT INTO interview_questions (
                interview_id, question_index, question_text, category,
                difficulty, context_source, ideal_key_points
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            interview_id,
            idx,
            q.get("question_text", ""),
            q.get("category", "General Technical"),
            q.get("difficulty", "Medium"),
            q.get("context_source", "General Profile"),
            json.dumps(q.get("ideal_key_points", []))
        ))
        
    conn.commit()
    conn.close()

def get_interview(interview_id):
    """Retrieves full interview record by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM interviews WHERE id = ?", (interview_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
        
    data = dict(row)
    # Parse JSON fields
    for field in ["resume_data", "github_data", "strengths", "weaknesses", "improvements", "study_topics"]:
        if data.get(field):
            try:
                data[field] = json.loads(data[field])
            except Exception:
                pass
    return data

def get_interview_questions(interview_id):
    """Retrieves all questions for an interview, ordered by index."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM interview_questions 
        WHERE interview_id = ? 
        ORDER BY question_index ASC
    """, (interview_id,))
    rows = cursor.fetchall()
    conn.close()
    
    questions = []
    for row in rows:
        q = dict(row)
        for field in ["ideal_key_points", "strengths", "improvements"]:
            if q.get(field):
                try:
                    q[field] = json.loads(q[field])
                except Exception:
                    pass
        questions.append(q)
    return questions

def get_question_by_id(question_id):
    """Retrieves a single question by its primary ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM interview_questions WHERE id = ?", (question_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
    q = dict(row)
    for field in ["ideal_key_points", "strengths", "improvements"]:
        if q.get(field):
            try:
                q[field] = json.loads(q[field])
            except Exception:
                pass
    return q

def save_answer_evaluation(question_id, user_answer, evaluation):
    """Saves user answer and its evaluation metrics."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE interview_questions SET
            user_answer = ?,
            is_answered = 1,
            correctness_score = ?,
            technical_score = ?,
            clarity_score = ?,
            completeness_score = ?,
            overall_score = ?,
            feedback_text = ?,
            strengths = ?,
            improvements = ?,
            model_answer = ?,
            evaluated_at = ?
        WHERE id = ?
    """, (
        user_answer,
        evaluation.get("correctness_score", 0.0),
        evaluation.get("technical_score", 0.0),
        evaluation.get("clarity_score", 0.0),
        evaluation.get("completeness_score", 0.0),
        evaluation.get("overall_score", 0.0),
        evaluation.get("feedback", ""),
        json.dumps(evaluation.get("strengths", [])),
        json.dumps(evaluation.get("improvements", [])),
        evaluation.get("model_answer", ""),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        question_id
    ))
    
    conn.commit()
    conn.close()

def finalize_interview(interview_id, report):
    """Updates interview record with final aggregated assessment."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE interviews SET
            status = 'completed',
            overall_score = ?,
            correctness_avg = ?,
            technical_avg = ?,
            clarity_avg = ?,
            completeness_avg = ?,
            strengths = ?,
            weaknesses = ?,
            improvements = ?,
            study_topics = ?,
            summary_notes = ?
        WHERE id = ?
    """, (
        report.get("overall_score", 0.0),
        report.get("correctness_avg", 0.0),
        report.get("technical_avg", 0.0),
        report.get("clarity_avg", 0.0),
        report.get("completeness_avg", 0.0),
        json.dumps(report.get("strengths", [])),
        json.dumps(report.get("weaknesses", [])),
        json.dumps(report.get("improvements", [])),
        json.dumps(report.get("study_topics", [])),
        report.get("summary_notes", ""),
        interview_id
    ))
    
    conn.commit()
    conn.close()

def get_all_interviews():
    """Returns a list of all interviews with summary statistics."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT i.id, i.candidate_name, i.target_role, i.difficulty, i.github_username,
               i.status, i.overall_score, i.created_at, i.skills_summary,
               COUNT(q.id) as total_questions,
               SUM(CASE WHEN q.is_answered = 1 THEN 1 ELSE 0 END) as answered_questions
        FROM interviews i
        LEFT JOIN interview_questions q ON i.id = q.interview_id
        GROUP BY i.id
        ORDER BY i.created_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def delete_interview(interview_id):
    """Deletes an interview and all associated questions."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM interviews WHERE id = ?", (interview_id,))
    conn.commit()
    conn.close()
    return True
