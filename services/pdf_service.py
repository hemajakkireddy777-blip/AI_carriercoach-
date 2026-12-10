import re
import os

# Try importing pymupdf or fitz or pypdf
try:
    import pymupdf as fitz
    PDF_ENGINE = "pymupdf"
except ImportError:
    try:
        import fitz
        PDF_ENGINE = "pymupdf"
    except ImportError:
        try:
            import pypdf
            PDF_ENGINE = "pypdf"
        except ImportError:
            PDF_ENGINE = "none"

# Comprehensive taxonomy of technical skills
TECH_SKILLS_TAXONOMY = {
    "Languages": [
        "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "C", "Go", "Golang", 
        "Rust", "Ruby", "PHP", "Swift", "Kotlin", "Scala", "Dart", "R", "SQL", "HTML", 
        "CSS", "HTML5", "CSS3", "Sass", "Bash", "Shell", "PowerShell"
    ],
    "Frameworks & Libraries": [
        "React", "React.js", "Next.js", "Vue", "Vue.js", "Angular", "Node.js", "Express", 
        "Express.js", "Django", "Flask", "FastAPI", "Spring", "Spring Boot", "ASP.NET", 
        ".NET Core", "Laravel", "Ruby on Rails", "Tailwind CSS", "Bootstrap", "Redux", 
        "GraphQL", "REST API", "RESTful", "gRPC", "PyTorch", "TensorFlow", "Keras", 
        "Scikit-Learn", "Pandas", "NumPy", "OpenCV", "HuggingFace", "LangChain"
    ],
    "Databases & Storage": [
        "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "DynamoDB", "Cassandra", 
        "Elasticsearch", "Firebase", "Supabase", "Oracle", "Microsoft SQL Server", "Neo4j"
    ],
    "Cloud & DevOps": [
        "AWS", "Amazon Web Services", "Azure", "GCP", "Google Cloud", "Docker", "Kubernetes", 
        "Terraform", "CI/CD", "GitHub Actions", "GitLab CI", "Jenkins", "Linux", "Ubuntu", 
        "Nginx", "Apache", "Kafka", "RabbitMQ", "Prometheus", "Grafana", "Git"
    ],
    "Core Concepts & Architecture": [
        "Microservices", "System Design", "Distributed Systems", "Object-Oriented Programming", 
        "OOP", "Design Patterns", "Data Structures", "Algorithms", "Agile", "Scrum", 
        "Unit Testing", "Test-Driven Development", "TDD", "WebSockets", "OAuth", "JWT", 
        "Clean Code", "MVC Architecture", "Serverless"
    ]
}

DEGREE_PATTERNS = [
    r"(?i)\b(bachelor(?:'s)?(?:\s+of\s+[a-z\s]+)?|b\.?s\.?|b\.?tech\.?|b\.?e\.?|undergraduate)\b",
    r"(?i)\b(master(?:'s)?(?:\s+of\s+[a-z\s]+)?|m\.?s\.?|m\.?tech\.?|m\.?e\.?|graduate|postgraduate)\b",
    r"(?i)\b(ph\.?d\.?|doctorate|doctor of philosophy)\b",
    r"(?i)\b(associate(?:'s)? degree|diploma)\b",
    r"(?i)\b(computer science|information technology|software engineering|data science|computer engineering)\b"
]

def extract_text_from_pdf(pdf_path):
    """Extracts raw text from a PDF file using PyMuPDF or pypdf."""
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found at: {pdf_path}")
        
    text = ""
    if PDF_ENGINE == "pymupdf":
        doc = fitz.open(pdf_path)
        for page in doc:
            text += page.get_text() + "\n"
        doc.close()
    elif PDF_ENGINE == "pypdf":
        reader = pypdf.PdfReader(pdf_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    else:
        # Fallback reading as binary/plain text
        with open(pdf_path, "rb") as f:
            raw = f.read()
            text = raw.decode("latin-1", errors="ignore")
            
    return text.strip()

def extract_contact_info(text):
    """Extracts email, phone, and links from resume text."""
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    phone_pattern = r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    github_pattern = r'(?:https?:\/\/)?(?:www\.)?github\.com\/([a-zA-Z0-9_-]+)'
    linkedin_pattern = r'(?:https?:\/\/)?(?:www\.)?linkedin\.com\/in\/([a-zA-Z0-9_-]+)'
    
    emails = re.findall(email_pattern, text)
    phones = re.findall(phone_pattern, text)
    github_matches = re.findall(github_pattern, text)
    linkedin_matches = re.findall(linkedin_pattern, text)
    
    return {
        "email": emails[0] if emails else "",
        "phone": phones[0] if phones else "",
        "github": github_matches[0] if github_matches else "",
        "linkedin": linkedin_matches[0] if linkedin_matches else ""
    }

def extract_candidate_name(text, contact_info):
    """Guesses candidate name from the top lines of the resume."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if not lines:
        return "Candidate"
        
    for line in lines[:5]:
        # Skip if line contains email, phone, or common headings
        if "@" in line or any(char.isdigit() for char in line):
            continue
        if re.search(r'(?i)\b(resume|curriculum|vitae|contact|profile|page)\b', line):
            continue
        # Words check: Names usually 2 to 4 words
        words = line.split()
        if 1 <= len(words) <= 4 and len(line) < 40:
            # Clean special characters
            name = re.sub(r'[^a-zA-Z\s]', '', line).strip()
            if name:
                return name
                
    if contact_info.get("email"):
        # Extract from email prefix
        prefix = contact_info["email"].split("@")[0]
        cleaned = re.sub(r'[^a-zA-Z]', ' ', prefix).title().strip()
        if cleaned:
            return cleaned
            
    return "Candidate"

def extract_skills(text):
    """Extracts known tech skills from resume text using regex with word boundaries."""
    found_skills = set()
    found_by_category = {}
    
    for category, skills in TECH_SKILLS_TAXONOMY.items():
        found_by_category[category] = []
        for skill in skills:
            # Special regex handling for skills with symbols like C++, C#, .NET
            if skill == "C++":
                pattern = r'(?:\bC\+\+|\bCPP\b)'
            elif skill == "C#":
                pattern = r'(?:\bC\#|\bCSharp\b)'
            elif skill == ".NET Core":
                pattern = r'(?:\.NET\s*Core|\bDotNet\b)'
            elif skill == "C":
                pattern = r'(?:\bC\b)(?!\s*[\+\#])'
            elif skill == "R":
                pattern = r'(?:\bR\b)(?!\s*[\+\#])'
            else:
                pattern = r'\b' + re.escape(skill) + r'\b'
                
            if re.search(pattern, text, re.IGNORECASE):
                found_skills.add(skill)
                found_by_category[category].append(skill)
                
    return {
        "all_skills": sorted(list(found_skills)),
        "categorized": {k: sorted(v) for k, v in found_by_category.items() if v}
    }

def extract_education(text):
    """Extracts educational background (degree, major, university, graduation year)."""
    education_entries = []
    lines = text.split("\n")
    
    in_edu_section = False
    edu_text_blocks = []
    
    section_headers = r'(?i)^(education|academic background|academics|qualifications|degrees)'
    other_headers = r'(?i)^(experience|work history|skills|projects|certifications|awards|publications)'
    
    current_block = []
    for line in lines:
        cleaned = line.strip()
        if not cleaned:
            continue
            
        if re.search(section_headers, cleaned):
            in_edu_section = True
            current_block = []
            continue
        elif in_edu_section and re.search(other_headers, cleaned):
            if current_block:
                edu_text_blocks.append("\n".join(current_block))
            in_edu_section = False
            break
            
        if in_edu_section:
            current_block.append(cleaned)
            
    if current_block:
        edu_text_blocks.append("\n".join(current_block))
        
    combined_edu_text = "\n".join(edu_text_blocks) if edu_text_blocks else text
    
    # Search for degree lines and years
    year_pattern = r'\b(19\d{2}|20\d{2})\b(?:\s*[-–—to]+\s*(19\d{2}|20\d{2}|present|expected))?'
    
    for line in combined_edu_text.split("\n"):
        line_clean = line.strip()
        for deg_pat in DEGREE_PATTERNS:
            if re.search(deg_pat, line_clean):
                years = re.findall(year_pattern, line_clean, re.IGNORECASE)
                year_str = ""
                if years:
                    y = years[0]
                    year_str = f"{y[0]} - {y[1]}" if y[1] else y[0]
                    
                education_entries.append({
                    "degree": line_clean,
                    "year": year_str
                })
                break
                
    # Deduplicate and format
    if not education_entries:
        # Fallback general match
        all_degrees = re.findall(r'(?i)(bachelor|master|phd|b\.?s\.?|b\.?tech\.?|m\.?s\.?)[^\n,]+', text)
        for deg in all_degrees[:3]:
            education_entries.append({"degree": deg.strip(), "year": ""})
            
    return education_entries[:4]

def extract_projects(text):
    """Extracts project titles and descriptions from the resume."""
    projects = []
    lines = text.split("\n")
    
    in_project_section = False
    project_lines = []
    
    section_headers = r'(?i)^(projects|personal projects|key projects|academic projects|technical projects)'
    other_headers = r'(?i)^(experience|work history|education|skills|certifications|awards|interests)'
    
    for line in lines:
        cleaned = line.strip()
        if not cleaned:
            continue
        if re.search(section_headers, cleaned):
            in_project_section = True
            continue
        elif in_project_section and re.search(other_headers, cleaned):
            in_project_section = False
            break
        if in_project_section:
            project_lines.append(cleaned)
            
    if project_lines:
        current_project = None
        for line in project_lines:
            # A line starting with bullet point or - is description
            if line.startswith(('-', '•', '*', '–', '>', '·')) or len(line.split()) > 15:
                if current_project:
                    current_project["description"] += " " + line.lstrip('-•*–>· ')
            else:
                # Potential new project title
                if current_project:
                    projects.append(current_project)
                current_project = {
                    "title": line,
                    "description": ""
                }
        if current_project:
            projects.append(current_project)
            
    # If no project section was detected, search for project-like keywords
    if not projects:
        project_keywords = ["Developed", "Built", "Designed", "Created", "Implemented", "Engineered"]
        for line in lines:
            line_clean = line.strip()
            if any(line_clean.startswith(kw) for kw in project_keywords) and len(line_clean) > 25:
                projects.append({
                    "title": line_clean[:50] + "...",
                    "description": line_clean
                })
                if len(projects) >= 4:
                    break
                    
    return projects[:5]

def extract_experience(text):
    """Extracts professional experience, companies, roles, and bullet points."""
    experience_list = []
    lines = text.split("\n")
    
    in_exp_section = False
    exp_lines = []
    
    section_headers = r'(?i)^(experience|work experience|employment history|professional experience|work history)'
    other_headers = r'(?i)^(education|projects|skills|certifications|awards|publications)'
    
    for line in lines:
        cleaned = line.strip()
        if not cleaned:
            continue
        if re.search(section_headers, cleaned):
            in_exp_section = True
            continue
        elif in_exp_section and re.search(other_headers, cleaned):
            in_exp_section = False
            break
        if in_exp_section:
            exp_lines.append(cleaned)
            
    if exp_lines:
        current_role = None
        role_keywords = r'(?i)\b(engineer|developer|intern|lead|architect|manager|consultant|analyst|associate|specialist)\b'
        
        for line in exp_lines:
            if re.search(role_keywords, line) and len(line.split()) < 10:
                if current_role:
                    experience_list.append(current_role)
                current_role = {
                    "role": line,
                    "details": []
                }
            elif current_role:
                current_role["details"].append(line.lstrip('-•*–>· '))
                
        if current_role:
            experience_list.append(current_role)
            
    return experience_list[:4]

def parse_resume(pdf_path):
    """
    Main function to parse a PDF resume into structured information:
    - Candidate Name & Contact
    - Skills (All & Categorized)
    - Education
    - Experience
    - Projects
    - Raw text preview
    """
    raw_text = extract_text_from_pdf(pdf_path)
    contact_info = extract_contact_info(raw_text)
    name = extract_candidate_name(raw_text, contact_info)
    skills_data = extract_skills(raw_text)
    education = extract_education(raw_text)
    experience = extract_experience(raw_text)
    projects = extract_projects(raw_text)
    
    return {
        "candidate_name": name,
        "contact_info": contact_info,
        "skills": skills_data["all_skills"],
        "categorized_skills": skills_data["categorized"],
        "education": education,
        "experience": experience,
        "projects": projects,
        "raw_text_length": len(raw_text),
        "text_preview": raw_text[:500]
    }
