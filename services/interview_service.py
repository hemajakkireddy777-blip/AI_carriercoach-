import database
from services import ai_service

def initiate_interview(candidate_name, target_role, difficulty, github_username, resume_filename, resume_data, github_data, question_count=5):
    """
    Initializes a new interview session:
    1. Generates personalized technical questions based on resume and GitHub.
    2. Persists interview and questions into SQLite database.
    3. Returns initial interview metadata and question list.
    """
    # Generate questions
    questions = ai_service.generate_interview_questions(
        target_role=target_role,
        difficulty=difficulty,
        resume_data=resume_data,
        github_data=github_data,
        count=question_count
    )
    
    if not questions:
        raise RuntimeError("Failed to generate interview questions.")
        
    # Create interview in DB
    interview_id = database.create_interview(
        candidate_name=candidate_name,
        target_role=target_role,
        difficulty=difficulty,
        github_username=github_username,
        resume_filename=resume_filename,
        resume_data=resume_data,
        github_data=github_data
    )
    
    # Save questions to DB
    database.save_interview_questions(interview_id, questions)
    
    # Retrieve saved questions with database IDs
    db_questions = database.get_interview_questions(interview_id)
    
    return {
        "interview_id": interview_id,
        "candidate_name": candidate_name,
        "target_role": target_role,
        "difficulty": difficulty,
        "total_questions": len(db_questions),
        "questions": db_questions
    }

def process_answer(interview_id, question_id, user_answer):
    """
    Processes candidate answer for a specific question:
    1. Evaluates answer metrics.
    2. Updates database.
    3. Checks if interview is finished and generates final report if so.
    """
    interview = database.get_interview(interview_id)
    if not interview:
        raise ValueError(f"Interview {interview_id} not found.")
        
    question = database.get_question_by_id(question_id)
    if not question:
        raise ValueError(f"Question {question_id} not found.")
        
    if question.get("interview_id") != interview_id:
        raise ValueError("Question does not belong to this interview session.")
        
    # Evaluate answer
    evaluation = ai_service.evaluate_interview_answer(
        question_data=question,
        user_answer=user_answer,
        target_role=interview.get("target_role", "Software Engineer"),
        difficulty=interview.get("difficulty", "Mid-Level")
    )
    
    # Save evaluation
    database.save_answer_evaluation(question_id, user_answer, evaluation)
    
    # Fetch all questions to check completion status
    all_questions = database.get_interview_questions(interview_id)
    unanswered = [q for q in all_questions if not q.get("is_answered")]
    
    is_completed = len(unanswered) == 0
    final_report = None
    
    if is_completed:
        # Generate final comprehensive report
        final_report = ai_service.generate_final_report(interview, all_questions)
        database.finalize_interview(interview_id, final_report)
        
    # Find next question if not completed
    next_question = unanswered[0] if unanswered else None
    
    return {
        "interview_id": interview_id,
        "question_id": question_id,
        "evaluation": evaluation,
        "is_completed": is_completed,
        "remaining_count": len(unanswered),
        "next_question": next_question,
        "final_report": final_report
    }

def get_interview_details(interview_id):
    """Retrieves full interview record, questions, and final report."""
    interview = database.get_interview(interview_id)
    if not interview:
        return None
    questions = database.get_interview_questions(interview_id)
    interview["questions"] = questions
    return interview
