/**
 * AI Career Coach & Mock Interviewer
 * Core Application Controller & UI State Management
 */

// Global Application State
const AppState = {
  currentTab: 'dashboard',
  systemStatus: null,
  resumeData: null,
  resumeFilename: '',
  githubData: null,
  currentInterview: null,
};

// DOM Content Loaded Handler
document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  initSystemStatus();
  initResumeUpload();
  initGitHubAnalyzer();
  initStartInterviewButton();
  loadDashboardData();
});

// ==============================================================================
// 1. Tab Navigation
// ==============================================================================
function initTabs() {
  const tabButtons = document.querySelectorAll('.nav-tab-btn');
  tabButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const targetTab = btn.getAttribute('data-tab');
      switchTab(targetTab);
    });
  });
}

function switchTab(tabId) {
  AppState.currentTab = tabId;

  // Update tab buttons
  document.querySelectorAll('.nav-tab-btn').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-tab') === tabId);
  });

  // Update tab views
  document.querySelectorAll('.tab-view').forEach(view => {
    view.classList.toggle('active', view.id === `view-${tabId}`);
  });

  // Context-specific actions on tab switch
  if (tabId === 'history') {
    if (window.HistoryController) {
      window.HistoryController.loadHistory();
    }
  } else if (tabId === 'dashboard') {
    loadDashboardData();
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ==============================================================================
// 2. System Status & AI Indicator
// ==============================================================================
async function initSystemStatus() {
  const statusBadge = document.getElementById('system-status-badge');
  const statusText = document.getElementById('system-status-text');
  const statusDot = document.getElementById('system-status-dot');

  try {
    const res = await fetch('/api/system-status');
    const data = await res.json();
    AppState.systemStatus = data;

    if (data.gemini_active) {
      statusText.textContent = `AI: Gemini (${data.model})`;
      statusDot.className = 'status-dot';
      statusBadge.title = 'Powered by Google Gemini 1.5/2.0 API';
    } else {
      statusText.textContent = 'AI: Smart Heuristic Engine';
      statusDot.className = 'status-dot heuristic';
      statusBadge.title = 'Running in Smart NLP mode. Set GEMINI_API_KEY in .env for Gemini AI.';
    }
  } catch (err) {
    statusText.textContent = 'Status: Offline / Error';
    statusDot.className = 'status-dot heuristic';
  }
}

// ==============================================================================
// 3. Resume Upload Handling (PDF)
// ==============================================================================
function initResumeUpload() {
  const dropzone = document.getElementById('resume-dropzone');
  const fileInput = document.getElementById('resume-file-input');

  if (!dropzone || !fileInput) return;

  dropzone.addEventListener('click', () => fileInput.click());

  ['dragenter', 'dragover'].forEach(eventName => {
    dropzone.addEventListener(eventName, e => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    });
  });

  ['dragleave', 'drop'].forEach(eventName => {
    dropzone.addEventListener(eventName, e => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
    });
  });

  dropzone.addEventListener('drop', e => {
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener('change', e => {
    if (e.target.files && e.target.files.length > 0) {
      handleFileUpload(e.target.files[0]);
    }
  });
}

async function handleFileUpload(file) {
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    showToast('Please upload a valid PDF file.', 'error');
    return;
  }

  if (file.size > 16 * 1024 * 1024) {
    showToast('File size exceeds 16MB limit.', 'error');
    return;
  }

  const formData = new FormData();
  formData.append('resume', file);

  const dropzone = document.getElementById('resume-dropzone');
  const originalDropzoneHtml = dropzone.innerHTML;
  dropzone.innerHTML = `
    <div class="dropzone-icon">⏳</div>
    <div class="dropzone-text">Analyzing resume with NLP parser...</div>
    <div class="dropzone-hint">Extracting skills, projects, and education</div>
  `;

  try {
    const res = await fetch('/api/upload-resume', {
      method: 'POST',
      body: formData,
    });
    const result = await res.json();

    if (!res.ok) {
      throw new Error(result.error || 'Failed to upload resume.');
    }

    AppState.resumeData = result.data;
    AppState.resumeFilename = result.data.saved_filename;

    displayParsedResume(result.data);
    showToast('Resume parsed successfully!', 'success');

    // Auto-fill candidate name if found
    const nameInput = document.getElementById('candidate-name-input');
    if (nameInput && result.data.candidate_name && result.data.candidate_name !== 'Candidate') {
      nameInput.value = result.data.candidate_name;
    }

    // Auto-fill github if extracted from resume
    const ghInput = document.getElementById('github-username-input');
    if (ghInput && !ghInput.value && result.data.contact_info && result.data.contact_info.github) {
      ghInput.value = result.data.contact_info.github;
      analyzeGitHubUser(result.data.contact_info.github);
    }
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    dropzone.innerHTML = originalDropzoneHtml;
  }
}

function displayParsedResume(data) {
  const previewContainer = document.getElementById('resume-parsed-preview');
  if (!previewContainer) return;

  const skills = data.skills || [];
  const projects = data.projects || [];
  const education = data.education || [];

  previewContainer.style.display = 'block';
  previewContainer.innerHTML = `
    <div class="preview-title">
      <span>📄</span> Extracted Candidate Profile (${data.candidate_name || 'Candidate'})
    </div>
    <p style="font-size: 0.82rem; margin-bottom: 0.75rem; color: var(--text-muted);">
      Email: ${data.contact_info?.email || 'N/A'} | Phone: ${data.contact_info?.phone || 'N/A'}
    </p>

    <div style="margin-bottom: 0.75rem;">
      <strong style="font-size: 0.82rem; color: var(--text-secondary); display: block; margin-bottom: 0.35rem;">
        Identified Skills (${skills.length}):
      </strong>
      <div class="skills-cloud">
        ${skills.length > 0 ? skills.map(s => `<span class="skill-tag">${s}</span>`).join('') : '<span style="color:var(--text-muted); font-size:0.8rem;">No explicit tech skills detected.</span>'}
      </div>
    </div>

    ${projects.length > 0 ? `
      <div style="margin-bottom: 0.75rem;">
        <strong style="font-size: 0.82rem; color: var(--text-secondary); display: block; margin-bottom: 0.35rem;">
          Highlighted Projects (${projects.length}):
        </strong>
        <ul style="font-size: 0.8rem; color: var(--text-secondary); padding-left: 1.2rem;">
          ${projects.slice(0, 3).map(p => `<li><strong>${p.title}</strong></li>`).join('')}
        </ul>
      </div>
    ` : ''}

    ${education.length > 0 ? `
      <div>
        <strong style="font-size: 0.82rem; color: var(--text-secondary); display: block; margin-bottom: 0.25rem;">
          Education:
        </strong>
        <p style="font-size: 0.8rem; color: var(--text-muted);">
          ${education.map(e => e.degree + (e.year ? ` (${e.year})` : '')).join(' • ')}
        </p>
      </div>
    ` : ''}
  `;
}

// ==============================================================================
// 4. GitHub Username Analyzer
// ==============================================================================
function initGitHubAnalyzer() {
  const btn = document.getElementById('analyze-github-btn');
  const input = document.getElementById('github-username-input');

  if (!btn || !input) return;

  btn.addEventListener('click', () => {
    analyzeGitHubUser(input.value);
  });

  input.addEventListener('keypress', e => {
    if (e.key === 'Enter') {
      analyzeGitHubUser(input.value);
    }
  });
}

async function analyzeGitHubUser(username) {
  const cleanUsername = (username || '').trim().replace(/^@/, '');
  if (!cleanUsername) {
    showToast('Please enter a GitHub username.', 'error');
    return;
  }

  const btn = document.getElementById('analyze-github-btn');
  const originalText = btn.innerHTML;
  btn.innerHTML = 'Analyzing...';
  btn.disabled = true;

  try {
    const res = await fetch(`/api/github-profile/${encodeURIComponent(cleanUsername)}`);
    const result = await res.json();

    if (!res.ok) {
      throw new Error(result.error || 'Failed to fetch GitHub profile.');
    }

    AppState.githubData = result.data;
    displayGitHubProfile(result.data);
    showToast(`GitHub profile for @${cleanUsername} analyzed!`, 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.innerHTML = originalText;
    btn.disabled = false;
  }
}

function displayGitHubProfile(data) {
  const preview = document.getElementById('github-parsed-preview');
  if (!preview) return;

  preview.style.display = 'block';

  const langs = data.top_languages || [];
  const repos = data.highlighted_repos || [];

  preview.innerHTML = `
    <div class="gh-user-header">
      <img src="${data.avatar_url || ''}" alt="${data.name}" class="gh-avatar">
      <div>
        <div class="gh-user-name">${data.name || data.username} (@${data.username})</div>
        <div class="gh-user-bio">${data.bio || 'Public GitHub Developer'}</div>
        <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 0.2rem;">
          ${data.public_repos} Repositories • ${data.followers} Followers
        </div>
      </div>
    </div>

    ${langs.length > 0 ? `
      <div style="margin-bottom: 0.75rem;">
        <strong style="font-size: 0.8rem; color: var(--text-secondary); display: block; margin-bottom: 0.4rem;">
          Top Programming Languages:
        </strong>
        <div style="display: flex; gap: 0.4rem; flex-wrap: wrap;">
          ${langs.map(l => `<span class="badge badge-info">${l.language} (${l.percentage}%)</span>`).join('')}
        </div>
      </div>
    ` : ''}

    ${repos.length > 0 ? `
      <div>
        <strong style="font-size: 0.8rem; color: var(--text-secondary); display: block; margin-bottom: 0.4rem;">
          Top Public Repositories (Will be cited in technical questions):
        </strong>
        <div class="gh-repos-list">
          ${repos.slice(0, 4).map(r => `
            <div class="gh-repo-item">
              <div>
                <div class="gh-repo-name">${r.name}</div>
                <div style="font-size: 0.75rem; color: var(--text-muted); max-width: 320px; text-overflow: ellipsis; overflow: hidden; white-space: nowrap;">
                  ${r.description || 'No description'}
                </div>
              </div>
              <div class="gh-repo-meta">
                <span>⭐ ${r.stars}</span>
                <span>${r.language}</span>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    ` : ''}
  `;
}

// ==============================================================================
// 5. Start Interview Action
// ==============================================================================
function initStartInterviewButton() {
  const startBtn = document.getElementById('start-interview-submit-btn');
  if (!startBtn) return;

  startBtn.addEventListener('click', async () => {
    const candidateName = document.getElementById('candidate-name-input')?.value.trim() || 'Candidate';
    const targetRole = document.getElementById('target-role-select')?.value || 'Full Stack Engineer';
    const difficulty = document.getElementById('difficulty-select')?.value || 'Mid-Level';
    const questionCount = parseInt(document.getElementById('question-count-select')?.value || '5', 10);
    const githubUsername = document.getElementById('github-username-input')?.value.trim() || '';

    // If user didn't upload a resume or analyze github, confirm or proceed with default profile
    if (!AppState.resumeData && !AppState.githubData) {
      const confirmGeneral = confirm(
        'You have not uploaded a resume or GitHub username. Would you like to proceed with a standard industry interview for this role?'
      );
      if (!confirmGeneral) return;
    }

    startBtn.innerHTML = 'Generating Personalized Questions...';
    startBtn.disabled = true;

    try {
      const payload = {
        candidate_name: candidateName,
        target_role: targetRole,
        difficulty: difficulty,
        question_count: questionCount,
        github_username: githubUsername,
        resume_filename: AppState.resumeFilename,
        resume_data: AppState.resumeData || {},
        github_data: AppState.githubData || {},
      };

      const res = await fetch('/api/start-interview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      const result = await res.json();
      if (!res.ok) {
        throw new Error(result.error || 'Failed to start interview.');
      }

      AppState.currentInterview = result.data;
      showToast('Interview session initialized!', 'success');

      // Boot Interview Studio
      switchTab('interview');
      if (window.InterviewController) {
        window.InterviewController.loadSession(result.data);
      }
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      startBtn.innerHTML = '🚀 Generate Personalized Questions & Begin Interview';
      startBtn.disabled = false;
    }
  });
}

// ==============================================================================
// 6. Dashboard Data & Quick Stats
// ==============================================================================
async function loadDashboardData() {
  try {
    const res = await fetch('/api/history');
    const result = await res.json();
    if (!res.ok) return;

    const interviews = result.data || [];
    const completed = interviews.filter(i => i.status === 'completed');

    // Update Quick Stats
    const totalCountEl = document.getElementById('dash-stat-total');
    const avgScoreEl = document.getElementById('dash-stat-avg');
    const questionsAnsweredEl = document.getElementById('dash-stat-questions');
    const readinessEl = document.getElementById('dash-stat-readiness');

    if (totalCountEl) totalCountEl.textContent = completed.length;

    let avgScore = 0;
    let totalQuestions = 0;
    if (completed.length > 0) {
      const sumScores = completed.reduce((acc, curr) => acc + (curr.overall_score || 0), 0);
      avgScore = Math.round(sumScores / completed.length);
      totalQuestions = completed.reduce((acc, curr) => acc + (curr.answered_questions || 0), 0);
    }

    if (avgScoreEl) avgScoreEl.textContent = completed.length > 0 ? `${avgScore}%` : 'N/A';
    if (questionsAnsweredEl) questionsAnsweredEl.textContent = totalQuestions;

    if (readinessEl) {
      if (completed.length === 0) readinessEl.textContent = 'Not Assessed';
      else if (avgScore >= 85) readinessEl.textContent = 'Interview Ready';
      else if (avgScore >= 70) readinessEl.textContent = 'Proficient';
      else readinessEl.textContent = 'Practicing';
    }

    // Populate Recent Interviews list
    populateRecentInterviews(completed.slice(0, 4));
  } catch (e) {
    console.error('Failed to load dashboard statistics:', e);
  }
}

function populateRecentInterviews(recentList) {
  const container = document.getElementById('dashboard-recent-list');
  if (!container) return;

  if (recentList.length === 0) {
    container.innerHTML = `
      <div style="text-align: center; padding: 2.5rem 1rem; color: var(--text-muted);">
        <p style="margin-bottom: 0.5rem; font-size: 1.1rem;">No completed mock interviews yet.</p>
        <p style="font-size: 0.85rem;">Upload your resume and start your first session to track your readiness!</p>
      </div>
    `;
    return;
  }

  container.innerHTML = recentList.map(item => `
    <div class="stat-card" style="margin-bottom: 0.75rem;">
      <div class="stat-icon emerald">
        ${Math.round(item.overall_score || 0)}%
      </div>
      <div class="stat-info" style="flex: 1;">
        <h4>${item.target_role} (${item.difficulty})</h4>
        <p>Candidate: ${item.candidate_name} • Date: ${item.created_at}</p>
      </div>
      <button class="btn btn-secondary btn-sm" onclick="viewPastReport(${item.id})">
        View Report
      </button>
    </div>
  `).join('');
}

// Global Toast Notification Helper
function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span>${message}</span>
    <button style="background:none;border:none;color:var(--text-muted);cursor:pointer;font-size:1.1rem;" onclick="this.parentElement.remove()">×</button>
  `;

  container.appendChild(toast);
  setTimeout(() => {
    if (toast.parentElement) {
      toast.remove();
    }
  }, 4500);
}

// Window exports
window.switchTab = switchTab;
window.showToast = showToast;
