"""
Verification & Test Suite for AI Career Coach & Mock Interviewer
"""
import io
import json
import os
import pymupdf as fitz
from app import app
import database

def create_sample_resume_pdf(filepath):
    """Generates a realistic test PDF resume using PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page()
    
    resume_content = """
    Alex Morgan
    Email: alex.morgan@example.com | Phone: (555) 234-5678 | GitHub: alexmorgan-dev
    LinkedIn: linkedin.com/in/alexmorgan-engineer | San Francisco, CA

    SUMMARY
    Full Stack Software Engineer with 4 years of experience building distributed systems,
    RESTful microservices, and modern web applications using Python, React, and PostgreSQL.

    SKILLS
    Languages: Python, JavaScript, TypeScript, Go, SQL, HTML, CSS, Bash
    Frameworks & Tools: React, Flask, FastAPI, Node.js, Express, Tailwind CSS, Docker, Kubernetes
    Databases & Cloud: PostgreSQL, Redis, MongoDB, AWS, Git, CI/CD, Linux
    Architecture: Microservices, System Design, REST API, Unit Testing, Agile

    WORK EXPERIENCE
    Software Engineer - CloudScale Systems (2022 - Present)
    - Architected and deployed asynchronous task processing pipelines using Python, FastAPI, and Redis.
    - Improved database query performance by 40% across 10M+ rows in PostgreSQL using indexing strategies.
    - Designed scalable RESTful APIs serving 2M daily requests with JWT authentication and rate limiting.

    Junior Developer - WebInnovate Lab (2020 - 2022)
    - Developed responsive frontend user interfaces using React, Redux, and TypeScript.
    - Integrated third-party payment gateways (Stripe) and webhook notification systems.
    - Built comprehensive unit and integration test suites achieving 85% test coverage.

    PROJECTS
    Distributed Task Queue (Python, Redis, Docker)
    - Implemented a lightweight distributed message queue with worker pools, priority scheduling, and exponential backoff retry logic.

    Real-Time Analytics Dashboard (React, Node.js, WebSockets, PostgreSQL)
    - Built a real-time event streaming visualization dashboard monitoring high-throughput infrastructure metrics.

    EDUCATION
    Bachelor of Science in Computer Science (2016 - 2020)
    University of California, Berkeley
    """
    
    # Write text into PDF
    rect = fitz.Rect(50, 50, 550, 800)
    page.insert_textbox(rect, resume_content, fontsize=10, fontname="helv", align=0)
    doc.save(filepath)
    doc.close()
    print(f"[OK] Created sample test resume at: {filepath}")

def run_tests():
    print("=" * 60)
    print("RUNNING AI CAREER COACH VERIFICATION SUITE")
    print("=" * 60)
    
    test_resume_path = os.path.join("uploads", "test_alex_morgan_resume.pdf")
    create_sample_resume_pdf(test_resume_path)
    
    client = app.test_client()
    
    # Test 1: System Status
    print("\n[Test 1] Checking /api/system-status...")
    res = client.get("/api/system-status")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    status_data = res.get_json()
    print(f"[OK] System status response: {status_data}")
    
    # Test 2: Upload and Parse Resume
    print("\n[Test 2] Testing PDF Resume Upload and Extraction...")
    with open(test_resume_path, "rb") as f:
        res = client.post(
            "/api/upload-resume",
            data={"resume": (f, "test_alex_morgan_resume.pdf")},
            content_type="multipart/form-data"
        )
    assert res.status_code == 200, f"Upload failed: {res.data}"
    upload_data = res.get_json()["data"]
    print(f"[OK] Extracted Name: {upload_data.get('candidate_name')}")
    print(f"[OK] Extracted Skills ({len(upload_data.get('skills', []))}): {upload_data.get('skills')[:8]}...")
    print(f"[OK] Extracted Education: {upload_data.get('education')}")
    print(f"[OK] Extracted Projects: {[p.get('title') for p in upload_data.get('projects', [])]}")
    assert len(upload_data.get("skills", [])) > 0, "No skills extracted!"
    
    # Test 3: Start Interview Session
    print("\n[Test 3] Testing /api/start-interview...")
    start_payload = {
        "candidate_name": upload_data.get("candidate_name", "Alex Morgan"),
        "target_role": "Full Stack Engineer",
        "difficulty": "Mid-Level",
        "question_count": 3,
        "resume_filename": upload_data.get("saved_filename"),
        "resume_data": upload_data,
        "github_username": "octocat",
        "github_data": {
            "top_languages": [{"language": "Python", "percentage": 70}, {"language": "TypeScript", "percentage": 30}],
            "highlighted_repos": [{"name": "Distributed Task Queue", "description": "High performance task pipeline", "language": "Python", "stars": 120}]
        }
    }
    res = client.post("/api/start-interview", json=start_payload)
    assert res.status_code == 201, f"Start interview failed: {res.data}"
    interview_meta = res.get_json()["data"]
    interview_id = interview_meta["interview_id"]
    questions = interview_meta["questions"]
    print(f"[OK] Interview session #{interview_id} created with {len(questions)} questions.")
    for idx, q in enumerate(questions, 1):
        print(f"   Q{idx} [{q.get('category')}]: {q.get('question_text')[:80]}...")
    
    # Test 4: Submit Answers to All Questions
    print("\n[Test 4] Testing Answer Evaluation...")
    sample_answers = [
        "In the Distributed Task Queue project, we decoupled the worker nodes using Redis as the message broker. To handle a 50x spike, we used horizontal auto-scaling on Kubernetes, configured connection pooling for Redis, and implemented exponential backoff with jitter to prevent stampedes.",
        "In Python, the Global Interpreter Lock (GIL) allows only one thread to execute Python bytecode at a time in CPython. For I/O-bound tasks, threading or asyncio is great because the GIL is released during socket/disk waits. For CPU-bound tasks, we use multiprocessing to spawn separate processes with their own memory and interpreter.",
        "To optimize the PostgreSQL database with 10 million rows, I first run EXPLAIN ANALYZE to check the query execution plan. I look for sequential scans and create composite B-Tree indexes matching the query WHERE and ORDER BY clauses, eliminate SELECT *, and add a Redis cache layer for frequent read queries."
    ]
    
    for idx, q in enumerate(questions):
        q_id = q["id"]
        ans = sample_answers[idx]
        print(f"\nSubmitting answer for Question {idx + 1} (ID: {q_id})...")
        res = client.post(f"/api/interview/{interview_id}/submit-answer", json={
            "question_id": q_id,
            "user_answer": ans
        })
        assert res.status_code == 200, f"Submit answer failed: {res.data}"
        eval_data = res.get_json()["data"]
        scores = eval_data["evaluation"]
        print(f"[OK] Scores -> Overall: {scores['overall_score']}%, Correctness: {scores['correctness_score']}%, Technical: {scores['technical_score']}%, Clarity: {scores['clarity_score']}%")
        print(f"   Feedback: {scores['feedback']}")
        print(f"   Completed Status: {eval_data['is_completed']}")
    
    # Test 5: Verify Final Report
    print("\n[Test 5] Fetching Final Assessment Report...")
    res = client.get(f"/api/interview/{interview_id}/report")
    assert res.status_code == 200, f"Report fetch failed: {res.data}"
    report_data = res.get_json()["data"]
    print(f"[OK] Overall Score: {report_data.get('overall_score')}%")
    print(f"[OK] Strengths: {report_data.get('strengths')}")
    print(f"[OK] Recommended Study Topics: {report_data.get('study_topics')}")
    assert report_data.get("overall_score") > 0, "Report overall score is 0"
    
    # Test 6: Verify History List
    print("\n[Test 6] Fetching /api/history...")
    res = client.get("/api/history")
    assert res.status_code == 200, f"History fetch failed: {res.data}"
    history_data = res.get_json()["data"]
    print(f"[OK] Total records in history: {len(history_data)}")
    assert len(history_data) >= 1, "Interview record not in history!"
    
    # Test 7: Index Page Render
    print("\n[Test 7] Testing GET / (Main Single-Page Dashboard HTML)...")
    res = client.get("/")
    assert res.status_code == 200, f"Index failed: {res.status_code}"
    assert b"AI Career Coach" in res.data, "Title not found in HTML"
    assert b"resume-dropzone" in res.data, "Dropzone not found in HTML"
    assert b"mic-toggle-btn" in res.data, "Mic button not found in HTML"
    print("[OK] Main Dashboard HTML rendered properly with all UI components.")
    
    print("\n" + "=" * 60)
    print("ALL TESTS PASSED SUCCESSFULLY! 100% OPERATIONAL")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
