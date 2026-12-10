import os
import uuid
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

from config import Config
import database
from services import pdf_service, github_service, interview_service, ai_service

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload directory exists
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# Initialize database schema
database.init_db()

def allowed_file(filename):
    """Checks if uploaded file has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]

# ==============================================================================
# PAGES & STATUS
# ==============================================================================

@app.route("/")
def index():
    """Renders the main Career Coach & Mock Interviewer Single-Page Dashboard."""
    return render_template("index.html")

@app.route("/api/system-status", methods=["GET"])
def system_status():
    """Returns AI model configuration, database health, and server status."""
    gemini_active = ai_service.is_gemini_available()
    return jsonify({
        "status": "online",
        "ai_provider": "Google Gemini" if gemini_active else "Intelligent Heuristic Engine",
        "gemini_active": gemini_active,
        "model": Config.GEMINI_MODEL if gemini_active else "Rule-based Semantic NLP",
        "db_status": "connected",
        "max_upload_mb": app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
    })

# ==============================================================================
# RESUME & GITHUB ANALYSIS
# ==============================================================================

@app.route("/api/upload-resume", methods=["POST"])
def upload_resume():
    """Securely uploads and parses a PDF resume."""
    if "resume" not in request.files:
        return jsonify({"error": "No resume file provided in request."}), 400
        
    file = request.files["resume"]
    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400
        
    if not allowed_file(file.filename):
        return jsonify({"error": "Only PDF files (.pdf) are allowed."}), 400

    try:
        # Secure filename with unique prefix
        safe_orig_name = secure_filename(file.filename)
        unique_name = f"{uuid.uuid4().hex[:8]}_{safe_orig_name}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
        file.save(save_path)
        
        # Parse resume content
        parsed_data = pdf_service.parse_resume(save_path)
        parsed_data["saved_filename"] = unique_name
        parsed_data["original_filename"] = safe_orig_name
        
        return jsonify({
            "message": "Resume uploaded and analyzed successfully.",
            "data": parsed_data
        })
    except Exception as e:
        return jsonify({"error": f"Failed to parse PDF resume: {str(e)}"}), 500

@app.route("/api/github-profile/<username>", methods=["GET"])
def github_profile(username):
    """Fetches public repositories and developer insights from GitHub API."""
    if not username or not username.strip():
        return jsonify({"error": "GitHub username is required."}), 400
        
    try:
        data = github_service.analyze_github_user(username)
        return jsonify({
            "message": "GitHub profile analyzed successfully.",
            "data": data
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except PermissionError as e:
        return jsonify({"error": str(e)}), 403
    except Exception as e:
        return jsonify({"error": f"GitHub analysis failed: {str(e)}"}), 500

# ==============================================================================
# INTERVIEW LIFECYCLE
# ==============================================================================

@app.route("/api/start-interview", methods=["POST"])
def start_interview():
    """Initiates a personalized mock interview session."""
    payload = request.get_json(silent=True) or {}
    
    candidate_name = payload.get("candidate_name", "").strip() or "Candidate"
    target_role = payload.get("target_role", "").strip() or "Software Engineer"
    difficulty = payload.get("difficulty", "Mid-Level")
    github_username = payload.get("github_username", "").strip()
    resume_filename = payload.get("resume_filename", "").strip()
    resume_data = payload.get("resume_data") or {}
    github_data = payload.get("github_data") or {}
    
    try:
        question_count = int(payload.get("question_count", 5))
        question_count = max(1, min(10, question_count))
    except (ValueError, TypeError):
        question_count = 5
        
    try:
        interview_meta = interview_service.initiate_interview(
            candidate_name=candidate_name,
            target_role=target_role,
            difficulty=difficulty,
            github_username=github_username,
            resume_filename=resume_filename,
            resume_data=resume_data,
            github_data=github_data,
            question_count=question_count
        )
        return jsonify({
            "message": "Mock interview session started successfully.",
            "data": interview_meta
        }), 201
    except Exception as e:
        return jsonify({"error": f"Failed to start interview: {str(e)}"}), 500

@app.route("/api/interview/<int:interview_id>", methods=["GET"])
def get_interview(interview_id):
    """Fetches complete details for an interview."""
    interview = interview_service.get_interview_details(interview_id)
    if not interview:
        return jsonify({"error": "Interview not found."}), 404
    return jsonify({"data": interview})

@app.route("/api/interview/<int:interview_id>/submit-answer", methods=["POST"])
def submit_answer(interview_id):
    """Submits and evaluates an answer for a specific question."""
    payload = request.get_json(silent=True) or {}
    question_id = payload.get("question_id")
    user_answer = payload.get("user_answer", "").strip()
    
    if not question_id:
        return jsonify({"error": "question_id is required."}), 400
        
    try:
        result = interview_service.process_answer(
            interview_id=interview_id,
            question_id=int(question_id),
            user_answer=user_answer
        )
        return jsonify({
            "message": "Answer evaluated successfully.",
            "data": result
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        return jsonify({"error": f"Failed to evaluate answer: {str(e)}"}), 500

@app.route("/api/interview/<int:interview_id>/report", methods=["GET"])
def get_report(interview_id):
    """Fetches the final report and evaluation breakdown for a completed interview."""
    interview = interview_service.get_interview_details(interview_id)
    if not interview:
        return jsonify({"error": "Interview not found."}), 404
    return jsonify({"data": interview})

# ==============================================================================
# HISTORY & ANALYTICS
# ==============================================================================

@app.route("/api/history", methods=["GET"])
def get_history():
    """Retrieves all past mock interview sessions."""
    try:
        interviews = database.get_all_interviews()
        return jsonify({"data": interviews})
    except Exception as e:
        return jsonify({"error": f"Failed to retrieve history: {str(e)}"}), 500

@app.route("/api/interview/<int:interview_id>", methods=["DELETE"])
def delete_interview(interview_id):
    """Deletes an interview session."""
    try:
        success = database.delete_interview(interview_id)
        return jsonify({"message": f"Interview {interview_id} deleted successfully."})
    except Exception as e:
        return jsonify({"error": f"Failed to delete interview: {str(e)}"}), 500

# ==============================================================================
# ERROR HANDLERS
# ==============================================================================

@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({"error": "Uploaded file is too large. Maximum size is 16MB."}), 413

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Resource not found."}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error occurred."}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"[SERVER] AI Career Coach & Mock Interviewer server running at: http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
