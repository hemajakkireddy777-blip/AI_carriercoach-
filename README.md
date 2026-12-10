# 🚀 Personalized AI Career Coach & Mock Interviewer

A full-stack, beginner-friendly web application designed to help software engineers practice realistic, tailored technical interviews. The platform parses resumes in PDF format, analyzes public GitHub repositories, generates personalized questions matching real projects, and evaluates answers across **Correctness**, **Technical Understanding**, **Clarity**, and **Completeness** with real-time feedback, optional voice input/output, and SQLite session history.

---

## 🌟 Key Features

1. **Clean, Modern, Responsive Dashboard**
   - Sleek obsidian & glassmorphism theme (`Inter` & `Plus Jakarta Sans` typography).
   - Real-time statistics: Total Interviews, Average Score, Questions Answered, Career Readiness.
   - 5 dedicated views: Dashboard, Interview Setup, Live Mock Studio, Final Assessment, and History.

2. **Automated Resume PDF Extraction**
   - Drag & drop PDF resume upload with client/server validation (16MB max limit).
   - Extracts candidate contact info, technical skills across 5 categories, educational qualifications, professional experience, and highlighted projects.

3. **GitHub Profile & Repository Intelligence**
   - Connects to the GitHub REST API to fetch public repositories, language distribution, star counts, and topics.
   - Formulates tailored scenario questions based on your actual repositories and tech stack.

4. **Dynamic AI-Powered Question Generation**
   - Supports **Google Gemini API** (`gemini-1.5-flash` or `gemini-2.0-flash`).
   - Includes an **Intelligent Semantic Heuristic Engine** that runs offline or without an API key out-of-the-box, ensuring zero setup hurdles!
   - Covers Language Internals, Project Deep Dives, System Architecture, and Database Optimization.

5. **Interactive Mock Interview Studio**
   - Asks one question at a time with a live progress indicator.
   - **Text-to-Speech (TTS)**: Listens to the question read aloud with native browser speech synthesis.
   - **Voice Input (STT)**: Dictate answers using speech recognition with a visual pulse indicator.
   - **Conceptual Hints**: View key architectural topics if you need a prompt.

6. **Instant Multi-Metric Answer Evaluation**
   - Scores each answer on a 0–100 scale:
     - 🎯 **Correctness**
     - 🧠 **Technical Understanding**
     - 📝 **Clarity & Structure**
     - 🔍 **Completeness**
   - Highlights what you explained well, areas for improvement, and provides an exemplar model answer.

7. **Comprehensive Assessment & Study Roadmap**
   - Circular visual score gauge and category metric bars.
   - Actionable strengths and growth areas.
   - Prioritized study roadmap with specific architectural modules tailored to your target role.
   - Question-by-question audit log with print/export support.

8. **SQLite Interview History**
   - Searchable, role-filtered history table.
   - View complete scorecards and past answers anytime.
   - Deletion and management actions.

9. **Secure & Production-Ready Standards**
   - Secure file handling with `werkzeug.utils.secure_filename` and unique UUID prefixes.
   - API keys managed securely in `.env` and never exposed to the frontend.
   - Structured JSON API endpoints with comprehensive input validation.

---

## 🛠️ Technology Stack

- **Backend**: Python 3.10+, Flask, SQLite3, Werkzeug
- **PDF Extraction**: PyMuPDF (`pymupdf`) with fallback to `pypdf`
- **GitHub Integration**: GitHub REST API v3
- **AI & NLP**: Google Gemini REST API + Local Semantic Heuristic Engine
- **Frontend**: HTML5, Vanilla CSS3 (Custom Design Tokens, Responsive Grid), Vanilla JavaScript (ES6+)
- **Audio APIs**: Web Speech API (`SpeechRecognition` & `SpeechSynthesis`)

---

## 📁 Project Structure

```
ai-career-coach/
│
├── app.py                     # Main Flask server & API routes
├── config.py                  # Environment & app configuration
├── database.py                # SQLite database models & query helpers
├── requirements.txt           # Python dependencies
├── .env.example               # Template for environment variables
├── .env                       # Local environment configuration
├── test_suite.py              # Automated verification test suite
│
├── services/
│   ├── __init__.py
│   ├── pdf_service.py         # PDF parsing, skill taxonomy & extraction
│   ├── github_service.py      # GitHub profile and repository analyzer
│   ├── ai_service.py          # Gemini API client & intelligent heuristic evaluator
│   └── interview_service.py   # Interview lifecycle and scoring coordination
│
├── static/
│   ├── css/
│   │   ├── style.css          # Design tokens, typography, badges, toasts
│   │   └── dashboard.css      # Studio, cards, score meters, dropzone layout
│   └── js/
│       ├── app.js             # Main controller, tab router, resume upload
│       ├── interview.js       # Mock studio, voice STT/TTS, answer evaluation
│       └── history.js         # Past sessions table, filters, report modal
│
├── templates/
│   └── index.html             # Single-Page Dashboard layout
│
└── uploads/                   # Secure storage for uploaded resumes
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.10 or higher installed on your computer.

### 2. Installation
Open a terminal in the project directory and install the required dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables (Optional)
The project includes a pre-configured `.env` file. You can run the application immediately out of the box using the built-in Intelligent Heuristic Engine.

To enable Google Gemini API:
1. Get a free API key at [Google AI Studio](https://aistudio.google.com/).
2. Open `.env` and add your key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-1.5-flash
   ```
3. (Optional) Add a GitHub token if you wish to exceed GitHub's unauthenticated 60 requests/hr rate limit:
   ```env
   GITHUB_TOKEN=your_github_personal_access_token
   ```

### 4. Run the Application
Start the Flask development server:

```bash
python app.py
```

The application will start at:
```
http://127.0.0.1:5000
```

Open your browser and navigate to `http://127.0.0.1:5000`.

---

## 🧪 Testing Each Feature

### 1. Automated Verification Suite
Run the included automated test suite to verify all core components:

```bash
python test_suite.py
```

This script automatically:
- Creates a sample PDF resume (`Alex Morgan`, Full Stack Engineer).
- Tests resume parsing and skill extraction.
- Tests GitHub repository analysis.
- Initiates an interview session and generates questions.
- Submits simulated answers and evaluates metrics.
- Verifies final report generation and SQLite storage.

### 2. Manual Walkthrough in the Web Browser
1. **Navigate to Dashboard**: View your practice stats and system status in the top right.
2. **Setup Your Profile**:
   - Go to **Interview Setup**.
   - Drag & drop a PDF resume (or use `uploads/test_alex_morgan_resume.pdf`).
   - Type a GitHub username (e.g. `octocat` or your personal GitHub) and click **Analyze**.
   - Choose your target role (e.g., *Full Stack Engineer*, *Backend*, *ML Engineer*), difficulty, and question count.
3. **Launch Interview**: Click **Generate Personalized Questions & Begin Interview**.
4. **Practice Answering**:
   - Click **🔊 Listen** to hear the interviewer speak the question.
   - Click **🎙️ Speak Answer** to speak into your microphone, or type your answer in the text box.
   - Click **💡 Show Conceptual Hint** if you need guidance.
   - Click **Submit Answer ➔** to see your immediate multi-metric evaluation scorecard.
5. **View Final Report**:
   - Once all questions are answered, click **View Final Assessment & Scorecard 🏆**.
   - Review your overall score, strengths, weaknesses, and tailored study roadmap.
   - Click **🖨️ Print / Save PDF** to save your results.
6. **Check History**:
   - Go to the **History** tab to see past interview records, filter by role, or revisit previous evaluations.

---

## 🔒 Security Best Practices Implemented

- **File Upload Safeguards**: Resumes are validated for `.pdf` extensions, sanitized using `secure_filename`, prefixed with unique UUIDs, and restricted to a 16MB maximum payload.
- **Environment Isolation**: API keys and secrets are loaded strictly on the backend via `python-dotenv` and never transmitted to client JavaScript.
- **Input Sanitization**: User inputs and speech transcripts are sanitized and handled securely before database persistence.

---

## 📜 License
MIT License. Built for developers preparing for high-impact technical interviews.
