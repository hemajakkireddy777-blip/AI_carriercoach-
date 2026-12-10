import requests
from config import Config

def get_headers():
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "AI-Career-Coach-App"
    }
    if Config.GITHUB_TOKEN:
        headers["Authorization"] = f"token {Config.GITHUB_TOKEN}"
    return headers

def analyze_github_user(username):
    """
    Fetches GitHub profile and public repositories for a username.
    Returns structured analysis including top languages, key repos, and tech stack.
    """
    clean_username = username.strip().lstrip("@")
    if not clean_username:
        raise ValueError("GitHub username cannot be empty.")
        
    headers = get_headers()
    
    # 1. Fetch User Profile
    user_url = f"https://api.github.com/users/{clean_username}"
    try:
        user_resp = requests.get(user_url, headers=headers, timeout=8)
    except requests.RequestException as e:
        raise ConnectionError(f"Failed to connect to GitHub API: {str(e)}")
        
    if user_resp.status_code == 404:
        raise ValueError(f"GitHub user '{clean_username}' was not found.")
    elif user_resp.status_code == 403:
        rate_limit_reset = user_resp.headers.get("X-RateLimit-Reset", "")
        raise PermissionError("GitHub API rate limit exceeded. Please try again later or configure GITHUB_TOKEN.")
    elif user_resp.status_code != 200:
        raise RuntimeError(f"GitHub API returned error: {user_resp.status_code}")
        
    user_data = user_resp.json()
    
    # 2. Fetch Repositories
    repos_url = f"https://api.github.com/users/{clean_username}/repos?per_page=30&sort=pushed"
    try:
        repos_resp = requests.get(repos_url, headers=headers, timeout=8)
        repos_data = repos_resp.json() if repos_resp.status_code == 200 else []
    except requests.RequestException:
        repos_data = []
        
    # 3. Analyze Repositories
    languages_count = {}
    top_repos = []
    collected_topics = set()
    
    # Filter and sort repos
    original_repos = [r for r in repos_data if not r.get("fork", False)]
    candidate_repos = original_repos if original_repos else repos_data
    
    for repo in candidate_repos:
        lang = repo.get("language")
        if lang:
            languages_count[lang] = languages_count.get(lang, 0) + 1
            
        topics = repo.get("topics", [])
        for t in topics:
            collected_topics.add(t)
            
        top_repos.append({
            "name": repo.get("name"),
            "description": repo.get("description") or "No description provided.",
            "language": lang or "General",
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "topics": topics,
            "html_url": repo.get("html_url"),
            "updated_at": repo.get("updated_at")
        })
        
    # Sort repos by stars, then by update
    top_repos.sort(key=lambda x: (x["stars"], x["forks"]), reverse=True)
    
    # Calculate language percentages
    total_lang_repos = sum(languages_count.values()) or 1
    language_breakdown = [
        {
            "language": lang,
            "count": count,
            "percentage": round((count / total_lang_repos) * 100, 1)
        }
        for lang, count in sorted(languages_count.items(), key=lambda x: x[1], reverse=True)
    ]
    
    return {
        "username": clean_username,
        "name": user_data.get("name") or clean_username,
        "avatar_url": user_data.get("avatar_url"),
        "html_url": user_data.get("html_url"),
        "bio": user_data.get("bio") or "",
        "public_repos": user_data.get("public_repos", 0),
        "followers": user_data.get("followers", 0),
        "created_at": user_data.get("created_at"),
        "top_languages": language_breakdown[:6],
        "highlighted_repos": top_repos[:6],
        "topics": sorted(list(collected_topics))[:12]
    }
