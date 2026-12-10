import json
import re
import requests
from config import Config

def is_gemini_available():
    """Checks if a Gemini API key is configured."""
    return bool(Config.GEMINI_API_KEY and len(Config.GEMINI_API_KEY.strip()) > 5)

def call_gemini_api(prompt, system_instruction=None, json_mode=True):
    """
    Calls Google Gemini REST API.
    Returns text response or parsed JSON.
    """
    if not is_gemini_available():
        raise ValueError("GEMINI_API_KEY is not configured.")
        
    api_key = Config.GEMINI_API_KEY.strip()
    model = Config.GEMINI_MODEL
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    
    contents = []
    if system_instruction:
        contents.append({
            "role": "user",
            "parts": [{"text": f"SYSTEM INSTRUCTION: {system_instruction}\n\nUSER PROMPT: {prompt}"}]
        })
    else:
        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })
        
    payload = {
        "contents": contents,
        "generationConfig": {
            "temperature": 0.4,
            "topP": 0.95,
            "maxOutputTokens": 2048,
        }
    }
    
    if json_mode:
        payload["generationConfig"]["responseMimeType"] = "application/json"
        
    headers = {"Content-Type": "application/json"}
    
    response = requests.post(url, headers=headers, json=payload, timeout=25)
    
    if response.status_code != 200:
        error_msg = response.text
        try:
            err_json = response.json()
            error_msg = err_json.get("error", {}).get("message", response.text)
        except Exception:
            pass
        raise RuntimeError(f"Gemini API error ({response.status_code}): {error_msg}")
        
    data = response.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise RuntimeError("No response candidate returned from Gemini API.")
        
    content_parts = candidates[0].get("content", {}).get("parts", [])
    if not content_parts:
        raise RuntimeError("Empty response content from Gemini.")
        
    raw_text = content_parts[0].get("text", "")
    
    if json_mode:
        try:
            # Clean markdown codeblocks if returned
            clean_text = re.sub(r"^```(?:json)?\s*", "", raw_text.strip(), flags=re.MULTILINE)
            clean_text = re.sub(r"\s*```$", "", clean_text.strip(), flags=re.MULTILINE)
            return json.loads(clean_text)
        except json.JSONDecodeError:
            # Try finding the first JSON object or array
            match = re.search(r"(\{.*\}|\[.*\])", raw_text, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            raise ValueError(f"Failed to parse JSON response: {raw_text[:200]}")
            
    return raw_text

# ==============================================================================
# QUESTION GENERATION
# ==============================================================================

def generate_interview_questions(target_role, difficulty, resume_data, github_data, count=5):
    """
    Generates personalized technical interview questions based on resume and GitHub.
    Uses Gemini API if available, else uses Intelligent Heuristic Generator.
    """
    if is_gemini_available():
        try:
            return generate_questions_with_gemini(target_role, difficulty, resume_data, github_data, count)
        except Exception as e:
            print(f"[AI Service Warning] Gemini Question Generation failed ({e}). Falling back to heuristic engine.")
            return generate_questions_heuristic(target_role, difficulty, resume_data, github_data, count)
    else:
        return generate_questions_heuristic(target_role, difficulty, resume_data, github_data, count)

def generate_questions_with_gemini(target_role, difficulty, resume_data, github_data, count=5):
    """Uses Gemini API to synthesize personalized technical questions."""
    skills = resume_data.get("skills", [])
    projects = resume_data.get("projects", [])
    repos = github_data.get("highlighted_repos", [])
    languages = [l.get("language") for l in github_data.get("top_languages", []) if l.get("language")]
    
    prompt = f"""
You are an expert technical interviewer at a top technology firm conducting a personalized technical interview.
Candidate Profile:
- Target Role: {target_role}
- Experience Level: {difficulty}
- Resume Skills: {', '.join(skills[:20]) if skills else 'General Software Engineering'}
- Resume Projects: {json.dumps([p.get('title') for p in projects[:3]]) if projects else 'Standard Portfolio'}
- GitHub Top Repos: {json.dumps([{'name': r.get('name'), 'desc': r.get('description'), 'lang': r.get('language')} for r in repos[:3]]) if repos else 'None provided'}
- Primary Languages: {', '.join(languages[:5]) if languages else 'Not specified'}

Task: Generate exactly {count} distinct, challenging, highly personalized technical interview questions.
Rules:
1. At least 1 question MUST directly ask about a specific repository or project from their GitHub or Resume, asking about architectural trade-offs, scaling, or edge case handling.
2. At least 1 question MUST cover core language internals/fundamentals relevant to their top skills.
3. At least 1 question MUST address system design, API contracts, or database optimization for a {target_role}.
4. Questions should match the '{difficulty}' seniority level.

Return a JSON array containing exactly {count} objects with this format:
[
  {{
    "question_text": "Detailed technical question text...",
    "category": "System Architecture | Project Deep Dive | Language Internals | Database & Performance | Problem Solving",
    "difficulty": "{difficulty}",
    "context_source": "e.g., 'From GitHub repo: XYZ' or 'From Resume: Distributed Queue' or 'Core Competency: Python'",
    "ideal_key_points": [
      "Key concept 1 that a great candidate should mention",
      "Key concept 2...",
      "Key concept 3..."
    ]
  }}
]
"""
    result = call_gemini_api(prompt, system_instruction="You are a senior principal engineer and technical hiring manager.", json_mode=True)
    if isinstance(result, list) and len(result) > 0:
        return result[:count]
    elif isinstance(result, dict) and "questions" in result:
        return result["questions"][:count]
    return generate_questions_heuristic(target_role, difficulty, resume_data, github_data, count)

def generate_questions_heuristic(target_role, difficulty, resume_data, github_data, count=5):
    """
    Intelligent heuristic question generator when AI API key is not configured.
    Generates rich, tailored questions mapping directly to the candidate's actual stack.
    """
    skills = resume_data.get("skills", [])
    projects = resume_data.get("projects", [])
    repos = github_data.get("highlighted_repos", [])
    languages = [l.get("language") for l in github_data.get("top_languages", []) if l.get("language")]
    
    questions = []
    
    # 1. Project Deep Dive (from GitHub or Resume)
    if repos:
        top_repo = repos[0]
        repo_name = top_repo.get("name", "main project")
        repo_lang = top_repo.get("language", "primary language")
        questions.append({
            "question_text": f"Looking at your GitHub repository '{repo_name}' written in {repo_lang}: How did you design its component structure or service architecture? If this system were subjected to a 50x spike in concurrent users, what would be the first bottleneck, and how would you optimize or scale it?",
            "category": "Project Deep Dive",
            "difficulty": difficulty,
            "context_source": f"GitHub Repository: {repo_name} ({repo_lang})",
            "ideal_key_points": [
                "Architectural decoupling and modular responsibility",
                "Identification of bottlenecks (database connection pool, CPU bound operations, I/O wait)",
                "Horizontal vs vertical scaling strategies",
                "Caching layer (e.g. Redis), asynchronous background jobs, or CDN"
            ]
        })
    elif projects:
        top_proj = projects[0]
        proj_title = top_proj.get("title", "featured project")
        questions.append({
            "question_text": f"In your resume project '{proj_title}', walk me through a complex technical challenge you encountered. What design choices did you evaluate, what trade-offs did you accept, and how did you verify the solution's correctness and performance?",
            "category": "Project Deep Dive",
            "difficulty": difficulty,
            "context_source": f"Resume Project: {proj_title}",
            "ideal_key_points": [
                "Clear problem statement and constraints",
                "Comparison of alternative technical approaches and trade-offs",
                "Implementation details and handling edge cases",
                "Testing strategy, metrics, or performance benchmark results"
            ]
        })

    # 2. Language Fundamentals & Internals
    primary_lang = languages[0] if languages else (skills[0] if skills else "Python")
    lang_lower = primary_lang.lower()
    
    if "python" in lang_lower:
        questions.append({
            "question_text": "In Python, can you explain the Global Interpreter Lock (GIL), how it impacts CPU-bound vs I/O-bound concurrency, and when you would choose between `threading`, `multiprocessing`, and `asyncio`?",
            "category": "Language Internals",
            "difficulty": difficulty,
            "context_source": "Core Skill: Python",
            "ideal_key_points": [
                "GIL prevents multiple native threads from executing Python bytecodes simultaneously in CPython",
                "I/O-bound tasks release GIL during I/O wait, making threading/asyncio effective",
                "CPU-bound tasks require multiprocessing to utilize multiple CPU cores",
                "asyncio uses an event loop with non-blocking cooperative multitasking"
            ]
        })
    elif "javascript" in lang_lower or "typescript" in lang_lower:
        questions.append({
            "question_text": "In JavaScript / TypeScript, how does the event loop handle Microtasks (Promises) versus Macrotasks (setTimeout, I/O)? How would you diagnose and prevent memory leaks in a long-running Node.js or browser application?",
            "category": "Language Internals",
            "difficulty": difficulty,
            "context_source": f"Core Skill: {primary_lang}",
            "ideal_key_points": [
                "Call stack execution and call stack emptying",
                "Microtask queue priority over macrotask / callback queue",
                "Common memory leak causes: closures holding references, uncleared timers, detached DOM nodes, event listeners",
                "Profiling with Chrome DevTools or Node memory heap snapshots"
            ]
        })
    elif "java" in lang_lower:
        questions.append({
            "question_text": "Explain how the Java Virtual Machine (JVM) manages memory between the Heap and Stack. What is the difference between G1GC and ZGC, and how do you diagnose an `OutOfMemoryError` in production?",
            "category": "Language Internals",
            "difficulty": difficulty,
            "context_source": "Core Skill: Java",
            "ideal_key_points": [
                "Stack stores primitive variables and method call frames; Heap stores objects",
                "Generational garbage collection (Young/Old generations)",
                "Heap dump analysis with jmap, VisualVM or Eclipse Memory Analyzer",
                "Low latency garbage collectors (ZGC, Shenandoah) vs throughput collectors"
            ]
        })
    else:
        questions.append({
            "question_text": f"When building robust applications with {primary_lang}, how do you manage memory allocation, error propagation, and state synchronization across concurrent or asynchronous execution contexts?",
            "category": "Language Internals",
            "difficulty": difficulty,
            "context_source": f"Core Skill: {primary_lang}",
            "ideal_key_points": [
                "Memory lifecycle and garbage collection or ownership model",
                "Structured exception handling and error bubbling",
                "Concurrency safety, locks, mutexes, or immutable data patterns",
                "Clean code and defensive programming"
            ]
        })

    # 3. Database & Optimization
    has_db = any(d in skills for d in ["PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite"])
    db_name = next((d for d in ["PostgreSQL", "MySQL", "MongoDB", "Redis"] if d in skills), "relational databases")
    
    questions.append({
        "question_text": f"Suppose your application queries a {db_name} database table with 10 million rows, and an important endpoint has degraded from 50ms to 4 seconds. Walk me through your step-by-step diagnostic and optimization process.",
        "category": "Database & Optimization",
        "difficulty": difficulty,
        "context_source": f"Core Competency: {db_name}",
        "ideal_key_points": [
            "Use EXPLAIN ANALYZE to inspect execution plans and scan types (Seq Scan vs Index Scan)",
            "Index strategy (B-Tree, composite index ordering, covering index)",
            "Query restructuring (avoiding SELECT *, N+1 query problem, eliminating full table scans)",
            "Database connection pooling, read replicas, and Redis caching"
        ]
    })

    # 4. System Design & Architecture
    questions.append({
        "question_text": f"As a {target_role}, design a reliable, scalable notification system that delivers email, SMS, and in-app alerts to millions of users with rate limiting, deduplication, and retry mechanisms on third-party provider failures.",
        "category": "System Architecture",
        "difficulty": difficulty,
        "context_source": f"Role Focus: {target_role}",
        "ideal_key_points": [
            "Decoupling via message broker / queue (Kafka, RabbitMQ, SQS)",
            "Idempotency keys and Redis for deduplication and rate limiting (Token Bucket / Leaky Bucket)",
            "Dead Letter Queue (DLQ) with exponential backoff and jitter for failed deliveries",
            "Worker pools and database state tracking for audit logs and delivery status"
        ]
    })

    # 5. API Design & Security
    questions.append({
        "question_text": "What strategies do you employ to ensure a REST or GraphQL API is both secure and performant in production? Specifically, discuss authentication, authorization, CORS, input sanitization, and rate limiting.",
        "category": "API Design & Security",
        "difficulty": difficulty,
        "context_source": "Engineering Standards",
        "ideal_key_points": [
            "JWT / OAuth2 / session handling with secure HttpOnly cookies",
            "Role-Based Access Control (RBAC) or Attribute-Based Access Control (ABAC)",
            "Input validation and defense against injection (SQLi, XSS, CSRF)",
            "Rate limiting per API key or IP address and proper CORS configuration"
        ]
    })

    # 6. Fallback general scenario
    if len(questions) < count:
        questions.append({
            "question_text": "Describe a scenario where code you or your team shipped caused an unexpected regression or production outage. What was the root cause, how did you isolate it, and what systemic safeguards did you introduce to prevent it?",
            "category": "Scenario & Troubleshooting",
            "difficulty": difficulty,
            "context_source": "Professional Experience",
            "ideal_key_points": [
                "Incident response, rollback strategy, and observability (metrics/logs)",
                "Root cause analysis (RCA)",
                "Automated testing improvements (unit, integration, regression)",
                "CI/CD deployment gates, canary releases, or feature flags"
            ]
        })

    return questions[:count]

# ==============================================================================
# ANSWER EVALUATION
# ==============================================================================

def evaluate_interview_answer(question_data, user_answer, target_role="Software Engineer", difficulty="Mid-Level"):
    """
    Evaluates an answer for:
    - Correctness (0-100)
    - Technical Understanding (0-100)
    - Clarity (0-100)
    - Completeness (0-100)
    Uses Gemini API if available, else uses Semantic Heuristic Evaluator.
    """
    clean_answer = (user_answer or "").strip()
    if not clean_answer:
        return {
            "correctness_score": 0,
            "technical_score": 0,
            "clarity_score": 0,
            "completeness_score": 0,
            "overall_score": 0,
            "feedback": "No answer was provided. Try to address each aspect of the question even if you are unsure.",
            "strengths": ["Acknowledged the question"],
            "improvements": ["Provide a complete explanation", "Discuss concrete technical concepts", "Cite architectural examples"],
            "model_answer": f"A comprehensive answer should cover: {', '.join(question_data.get('ideal_key_points', []))}"
        }

    if is_gemini_available():
        try:
            return evaluate_answer_with_gemini(question_data, clean_answer, target_role, difficulty)
        except Exception as e:
            print(f"[AI Service Warning] Gemini Evaluation failed ({e}). Falling back to heuristic engine.")
            return evaluate_answer_heuristic(question_data, clean_answer, target_role, difficulty)
    else:
        return evaluate_answer_heuristic(question_data, clean_answer, target_role, difficulty)

def evaluate_answer_with_gemini(question_data, user_answer, target_role, difficulty):
    """Uses Gemini API to evaluate candidate answer with strict rubrics."""
    ideal_points = question_data.get("ideal_key_points", [])
    question_text = question_data.get("question_text", "")
    category = question_data.get("category", "Technical")

    prompt = f"""
You are a senior tech lead and hiring committee evaluator. Evaluate the candidate's answer to this technical interview question.

Role Target: {target_role} ({difficulty})
Category: {category}
Question: {question_text}
Key Points Expected: {json.dumps(ideal_points)}

Candidate's Answer:
\"\"\"{user_answer}\"\"\"

Evaluate across 4 dimensions on a 0-100 scale:
1. Correctness: Factual accuracy of technical claims.
2. Technical Understanding: Depth of understanding, terminology, trade-offs, and edge case awareness.
3. Clarity: Structure, conciseness, readability, and communication precision.
4. Completeness: Thoroughness in addressing all parts of the question.

Output a valid JSON object matching this schema:
{{
  "correctness_score": <number 0-100>,
  "technical_score": <number 0-100>,
  "clarity_score": <number 0-100>,
  "completeness_score": <number 0-100>,
  "overall_score": <number 0-100>,
  "feedback": "Constructive 2-4 sentence personalized feedback highlighting what worked and what was omitted.",
  "strengths": ["Specific strength 1", "Specific strength 2"],
  "improvements": ["Actionable improvement 1", "Actionable improvement 2"],
  "model_answer": "Concise, exemplar answer illustrating what a top 5% candidate would say."
}}
"""
    result = call_gemini_api(prompt, system_instruction="You are a fair, discerning technical interviewer.", json_mode=True)
    if isinstance(result, dict) and "overall_score" in result:
        # Sanitize score ranges
        for score_key in ["correctness_score", "technical_score", "clarity_score", "completeness_score", "overall_score"]:
            result[score_key] = max(0, min(100, round(float(result.get(score_key, 70)), 1)))
        return result
    return evaluate_answer_heuristic(question_data, user_answer, target_role, difficulty)

def evaluate_answer_heuristic(question_data, user_answer, target_role, difficulty):
    """
    Intelligent heuristic semantic evaluator.
    Evaluates concept coverage, technical depth, formatting, and completeness.
    """
    ideal_points = question_data.get("ideal_key_points", [])
    answer_text = user_answer.strip()
    words = answer_text.split()
    word_count = len(words)
    answer_lower = answer_text.lower()
    
    # 1. Concept Coverage Calculation
    matched_points = []
    unmatched_points = []
    
    for point in ideal_points:
        # Extract meaningful keywords from each ideal point
        keywords = [w.lower() for w in re.findall(r'\b[a-zA-Z]{3,}\b', point) 
                    if w.lower() not in {"this", "that", "with", "from", "have", "been", "using", "such", "what", "when"}]
        matches = [kw for kw in keywords if kw in answer_lower]
        # If at least 25% or 1 key keyword found, credit the concept
        if len(matches) >= max(1, len(keywords) // 4):
            matched_points.append(point)
        else:
            unmatched_points.append(point)
            
    coverage_ratio = len(matched_points) / max(1, len(ideal_points))
    
    # 2. Correctness Score (baseline from coverage + penalties for trivial answers)
    if word_count < 15:
        correctness = round(min(40.0, word_count * 2.5), 1)
        technical = round(min(35.0, word_count * 2.0), 1)
        clarity = 50.0
        completeness = 25.0
    else:
        # Base on coverage
        correctness = min(96.0, 50.0 + (coverage_ratio * 45.0))
        
        # Technical depth bonus
        tech_indicators = ["trade-off", "latency", "throughput", "concurrency", "cache", "index", "bottleneck",
                           "scalable", "architecture", "asynchronous", "overhead", "memory", "cpu", "failover"]
        tech_hits = sum(1 for kw in tech_indicators if kw in answer_lower)
        tech_bonus = min(20.0, tech_hits * 3.5)
        technical = min(98.0, 45.0 + (coverage_ratio * 35.0) + tech_bonus)
        
        # Clarity score (sentence structure, paragraphs, bullet points)
        has_paragraphs = "\n" in answer_text
        has_bullets = any(b in answer_text for b in ["-", "*", "1.", "2.", "•"])
        clarity = 70.0
        if 40 <= word_count <= 250:
            clarity += 15.0
        elif word_count > 400:
            clarity -= 10.0 # overly verbose
        if has_paragraphs or has_bullets:
            clarity += 10.0
        clarity = min(98.0, clarity)
        
        # Completeness score
        completeness = min(96.0, 30.0 + (coverage_ratio * 55.0) + min(15.0, word_count / 15.0))
        
    overall = round((correctness * 0.35) + (technical * 0.30) + (clarity * 0.15) + (completeness * 0.20), 1)
    
    # Generate Strengths
    strengths = []
    if matched_points:
        strengths.append(f"Successfully addressed core topics including: '{matched_points[0][:50]}'")
    if word_count >= 50:
        strengths.append("Provided a thorough, structured explanation with sufficient technical context.")
    else:
        strengths.append("Direct and concise initial response.")
    if any(kw in answer_lower for kw in ["because", "therefore", "trade-off", "instead of", "benefit"]):
        strengths.append("Clearly reasoned about engineering trade-offs and rationale.")
        
    # Generate Improvements
    improvements = []
    if unmatched_points:
        improvements.append(f"Could elaborate on: '{unmatched_points[0][:60]}...'")
    if word_count < 40:
        improvements.append("Expand on concrete architecture choices or edge-case handling to showcase senior depth.")
    if not any(kw in answer_lower for kw in ["metric", "monitor", "test", "benchmark", "log"]):
        improvements.append("Mention testing, observability (metrics/logging), and monitoring in production.")
        
    if not improvements:
        improvements.append("Solid answer. You could further strengthen it by citing real metrics from past projects.")

    # Feedback statement
    if overall >= 80:
        feedback = "Excellent response! You demonstrated strong technical depth, practical design awareness, and well-structured communication."
    elif overall >= 60:
        feedback = "Good response with valid technical concepts. Expanding on edge cases, system trade-offs, and scaling bottlenecks will elevate this to senior level."
    else:
        feedback = "Fair attempt, but the answer lacks key technical details and architectural depth. Review the model answer and key concepts below."

    # Model answer synthesis
    model_answer = f"A senior {target_role} answer begins with high-level architecture and dives into specific trade-offs: " + \
                   ". ".join(ideal_points) + "."

    return {
        "correctness_score": round(correctness, 1),
        "technical_score": round(technical, 1),
        "clarity_score": round(clarity, 1),
        "completeness_score": round(completeness, 1),
        "overall_score": overall,
        "feedback": feedback,
        "strengths": strengths[:3],
        "improvements": improvements[:3],
        "model_answer": model_answer
    }

# ==============================================================================
# FINAL COMPREHENSIVE REPORT GENERATION
# ==============================================================================

def generate_final_report(interview_data, questions):
    """
    Synthesizes overall interview performance:
    - Calculates category averages
    - Identifies top strengths & weaknesses
    - Recommends tailored study topics & resources
    """
    answered_qs = [q for q in questions if q.get("is_answered")]
    if not answered_qs:
        return {
            "overall_score": 0.0,
            "correctness_avg": 0.0,
            "technical_avg": 0.0,
            "clarity_avg": 0.0,
            "completeness_avg": 0.0,
            "strengths": ["Session initiated"],
            "weaknesses": ["No questions were answered."],
            "improvements": ["Complete all interview questions to receive a thorough evaluation."],
            "study_topics": ["General Technical Interview Preparation"],
            "summary_notes": "The interview session was concluded before answers were submitted."
        }

    correctness_avg = round(sum(q.get("correctness_score", 0.0) for q in answered_qs) / len(answered_qs), 1)
    technical_avg = round(sum(q.get("technical_score", 0.0) for q in answered_qs) / len(answered_qs), 1)
    clarity_avg = round(sum(q.get("clarity_score", 0.0) for q in answered_qs) / len(answered_qs), 1)
    completeness_avg = round(sum(q.get("completeness_score", 0.0) for q in answered_qs) / len(answered_qs), 1)
    overall_score = round(sum(q.get("overall_score", 0.0) for q in answered_qs) / len(answered_qs), 1)

    target_role = interview_data.get("target_role", "Software Engineer")
    difficulty = interview_data.get("difficulty", "Mid-Level")

    if is_gemini_available():
        try:
            return generate_final_report_gemini(target_role, difficulty, answered_qs, overall_score, correctness_avg, technical_avg, clarity_avg, completeness_avg)
        except Exception as e:
            print(f"[AI Service Warning] Gemini Final Report generation failed ({e}). Using heuristic compiler.")

    return generate_final_report_heuristic(target_role, difficulty, answered_qs, overall_score, correctness_avg, technical_avg, clarity_avg, completeness_avg)

def generate_final_report_gemini(target_role, difficulty, answered_qs, overall, corr, tech, clar, comp):
    """Uses Gemini API to synthesize high-level hiring summary and customized learning path."""
    qa_summaries = []
    for q in answered_qs:
        qa_summaries.append({
            "question": q.get("question_text", ""),
            "category": q.get("category", ""),
            "score": q.get("overall_score", 0),
            "feedback": q.get("feedback_text", "")
        })

    prompt = f"""
You are the VP of Engineering reviewing a candidate's completed mock technical interview.
Target Role: {target_role} ({difficulty})
Overall Score: {overall}/100
Metrics: Correctness: {corr}, Technical Depth: {tech}, Clarity: {clar}, Completeness: {comp}

Question Performance:
{json.dumps(qa_summaries, indent=2)}

Generate an executive assessment report in JSON format:
{{
  "overall_score": {overall},
  "correctness_avg": {corr},
  "technical_avg": {tech},
  "clarity_avg": {clar},
  "completeness_avg": {comp},
  "summary_notes": "3-5 sentence executive summary of candidate readiness for the {target_role} position.",
  "strengths": [
    "Key demonstrated strength 1",
    "Key demonstrated strength 2",
    "Key demonstrated strength 3"
  ],
  "weaknesses": [
    "Observed gap 1",
    "Observed gap 2"
  ],
  "improvements": [
    "Specific actionable recommendation 1",
    "Specific actionable recommendation 2",
    "Specific actionable recommendation 3"
  ],
  "study_topics": [
    "Recommended technical subject or design pattern 1",
    "Recommended subject 2",
    "Recommended subject 3",
    "Recommended subject 4"
  ]
}}
"""
    result = call_gemini_api(prompt, system_instruction="You are an executive engineering leader synthesizing an interview assessment.", json_mode=True)
    if isinstance(result, dict) and "strengths" in result:
        return result
    return generate_final_report_heuristic(target_role, difficulty, answered_qs, overall, corr, tech, clar, comp)

def generate_final_report_heuristic(target_role, difficulty, answered_qs, overall, corr, tech, clar, comp):
    """Heuristic compiler for final report and study roadmap."""
    strengths = []
    weaknesses = []
    improvements = []
    study_topics = []

    # Identify strong categories vs weak categories
    category_scores = {}
    for q in answered_qs:
        cat = q.get("category", "General")
        category_scores.setdefault(cat, []).append(q.get("overall_score", 0))

    sorted_cats = sorted(category_scores.items(), key=lambda x: sum(x[1])/len(x[1]), reverse=True)

    if sorted_cats:
        top_cat, top_scores = sorted_cats[0]
        avg_top = sum(top_scores)/len(top_scores)
        strengths.append(f"Strong grasp in {top_cat} (Scored {avg_top:.0f}%)")
        
        lowest_cat, low_scores = sorted_cats[-1]
        avg_low = sum(low_scores)/len(low_scores)
        if avg_low < 75:
            weaknesses.append(f"Growth opportunity in {lowest_cat} (Scored {avg_low:.0f}%)")

    if corr >= 75:
        strengths.append("High factual accuracy and solid command of core programming concepts.")
    else:
        weaknesses.append("Foundational accuracy fluctuated under complex edge-case questions.")

    if tech >= 80:
        strengths.append("Demonstrated senior-level engineering intuition and system design vocabulary.")
    else:
        improvements.append("Deepen technical discussions with specific architectural trade-offs (e.g. latency, consistency, memory complexity).")

    if clar >= 80:
        strengths.append("Clear, structured communication with organized explanations.")
    else:
        improvements.append("Use the STAR (Situation, Task, Action, Result) method or structured bullet points to organize complex technical answers.")

    if not strengths:
        strengths.append("Demonstrated willingness to tackle complex architectural problems.")
    if not weaknesses:
        weaknesses.append("Minor nuances in production scaling and disaster recovery planning.")

    # Tailored study roadmap based on target role
    role_lower = target_role.lower()
    if "frontend" in role_lower:
        study_topics = [
            "Browser Rendering Pipeline & Core Web Vitals (LCP, FID, CLS)",
            "Advanced State Management & Immutable Patterns",
            "Micro-frontends, Server-Side Rendering (SSR), and Hydration",
            "Web Security: XSS, CSRF, CSP headers, and Token Storage"
        ]
    elif "backend" in role_lower or "api" in role_lower:
        study_topics = [
            "Distributed Systems: CAP Theorem, PACELC, and Eventual Consistency",
            "Database Indexing Internals (B-Trees vs LSM Trees) & Query Profiling",
            "Asynchronous Event Brokers: Kafka partition design vs RabbitMQ exchanges",
            "Distributed Caching Strategies: Cache-Aside, Write-Through, Stampede mitigation"
        ]
    elif "full stack" in role_lower:
        study_topics = [
            "End-to-End System Design: Client state sync to Distributed Datastores",
            "API Gateway Patterns, Rate Limiting (Token Bucket), and Reverse Proxies",
            "Database Optimization: N+1 query elimination and indexing strategies",
            "Container Orchestration: Docker multi-stage builds and Kubernetes basics"
        ]
    elif "machine learning" in role_lower or "ai" in role_lower or "data" in role_lower:
        study_topics = [
            "Production MLOps: Model drift detection, latency optimization, and quantization",
            "Vector Databases & RAG Architecture (Embeddings, Chunking, Cosine similarity)",
            "Distributed Training: Data Parallelism vs Model Parallelism",
            "Data Pipeline Engineering: Stream processing (Flink/Kafka) vs Batch ETL"
        ]
    else:
        study_topics = [
            "System Design: Designing high-throughput, fault-tolerant distributed services",
            "Database Performance: Index execution plans, normalization vs denormalization",
            "Concurrency Models: Thread pools, event loops, and asynchronous I/O",
            "Automated Testing Pyramid: Unit, Integration, Contract, and Load Testing"
        ]

    # Readiness summary
    if overall >= 85:
        readiness = f"Candidate displays advanced proficiency and is well positioned for {difficulty} {target_role} roles."
    elif overall >= 70:
        readiness = f"Candidate displays solid engineering fundamentals with readiness for {difficulty} {target_role} roles, requiring polish on system scaling nuances."
    else:
        readiness = f"Candidate shows good potential but needs focused study in technical depth and concrete implementation patterns before targeting {difficulty} {target_role} interviews."

    return {
        "overall_score": overall,
        "correctness_avg": corr,
        "technical_avg": tech,
        "clarity_avg": clar,
        "completeness_avg": comp,
        "summary_notes": readiness,
        "strengths": strengths[:4],
        "weaknesses": weaknesses[:3],
        "improvements": improvements[:4],
        "study_topics": study_topics
    }
