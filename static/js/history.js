/**
 * AI Career Coach & Mock Interviewer
 * History Controller: Past Interviews, Filtering, Report Inspection, and Session Deletion
 */

const HistoryController = {
  interviews: [],

  init() {
    this.bindEvents();
  },

  bindEvents() {
    const searchInput = document.getElementById('history-search-input');
    if (searchInput) {
      searchInput.addEventListener('input', () => this.filterHistory());
    }

    const roleFilter = document.getElementById('history-role-filter');
    if (roleFilter) {
      roleFilter.addEventListener('change', () => this.filterHistory());
    }
  },

  async loadHistory() {
    const tableBody = document.getElementById('history-table-body');
    if (!tableBody) return;

    tableBody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align: center; padding: 2rem; color: var(--text-muted);">
          Loading interview sessions...
        </td>
      </tr>
    `;

    try {
      const res = await fetch('/api/history');
      const result = await res.json();
      if (!res.ok) throw new Error(result.error || 'Failed to load history.');

      this.interviews = result.data || [];
      this.populateRoleFilter();
      this.renderTable(this.interviews);
    } catch (err) {
      tableBody.innerHTML = `
        <tr>
          <td colspan="7" style="text-align: center; padding: 2rem; color: var(--danger);">
            Failed to load history: ${err.message}
          </td>
        </tr>
      `;
    }
  },

  populateRoleFilter() {
    const roleFilter = document.getElementById('history-role-filter');
    if (!roleFilter) return;

    const roles = Array.from(new Set(this.interviews.map(i => i.target_role).filter(Boolean)));
    roleFilter.innerHTML = '<option value="">All Roles</option>' +
      roles.map(r => `<option value="${r}">${r}</option>`).join('');
  },

  filterHistory() {
    const query = (document.getElementById('history-search-input')?.value || '').toLowerCase();
    const selectedRole = document.getElementById('history-role-filter')?.value || '';

    const filtered = this.interviews.filter(item => {
      const matchQuery =
        (item.candidate_name || '').toLowerCase().includes(query) ||
        (item.target_role || '').toLowerCase().includes(query) ||
        (item.skills_summary || '').toLowerCase().includes(query);

      const matchRole = !selectedRole || item.target_role === selectedRole;
      return matchQuery && matchRole;
    });

    this.renderTable(filtered);
  },

  renderTable(list) {
    const tableBody = document.getElementById('history-table-body');
    if (!tableBody) return;

    if (list.length === 0) {
      tableBody.innerHTML = `
        <tr>
          <td colspan="7" style="text-align: center; padding: 3rem; color: var(--text-muted);">
            No interview records found. Start a new mock interview session to build your history!
          </td>
        </tr>
      `;
      return;
    }

    tableBody.innerHTML = list.map(item => {
      const score = Math.round(item.overall_score || 0);
      let scoreBadgeClass = 'badge-warning';
      if (score >= 80) scoreBadgeClass = 'badge-success';
      else if (score < 60) scoreBadgeClass = 'badge-primary';

      return `
        <tr>
          <td>
            <strong>#${item.id}</strong>
          </td>
          <td>
            <div style="font-weight:600; color:var(--text-primary);">${item.candidate_name || 'Candidate'}</div>
            <div style="font-size:0.75rem; color:var(--text-muted);">${item.github_username ? '@' + item.github_username : 'No GitHub'}</div>
          </td>
          <td>
            <div>${item.target_role}</div>
            <span class="badge badge-primary" style="font-size:0.7rem;">${item.difficulty}</span>
          </td>
          <td>
            <span class="badge ${scoreBadgeClass}" style="font-size:0.82rem; font-weight:700;">
              ${score}%
            </span>
          </td>
          <td>
            ${item.answered_questions || 0} / ${item.total_questions || 0} Answered
          </td>
          <td style="font-size:0.8rem; color:var(--text-muted);">
            ${item.created_at}
          </td>
          <td>
            <div style="display:flex; gap:0.5rem;">
              <button class="btn btn-secondary btn-sm" onclick="viewPastReport(${item.id})">
                Report
              </button>
              <button class="btn btn-danger btn-sm" onclick="deleteInterviewSession(${item.id})">
                🗑️
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  }
};

// Global helper to view a past report
async function viewPastReport(interviewId) {
  try {
    const res = await fetch(`/api/interview/${interviewId}`);
    const result = await res.json();
    if (!res.ok) throw new Error(result.error || 'Failed to fetch interview details.');

    const interview = result.data;
    if (window.InterviewController) {
      window.InterviewController.interviewId = interviewId;
      window.InterviewController.questions = interview.questions || [];
      window.InterviewController.renderFinalAssessment(interview);
      window.switchTab('report');
    }
  } catch (err) {
    window.showToast(err.message, 'error');
  }
}

// Global helper to delete an interview
async function deleteInterviewSession(interviewId) {
  if (!confirm(`Are you sure you want to delete interview #${interviewId}? This action cannot be undone.`)) {
    return;
  }

  try {
    const res = await fetch(`/api/interview/${interviewId}`, {
      method: 'DELETE'
    });
    const result = await res.json();
    if (!res.ok) throw new Error(result.error || 'Failed to delete interview.');

    window.showToast(`Interview #${interviewId} deleted.`, 'info');
    HistoryController.loadHistory();
  } catch (err) {
    window.showToast(err.message, 'error');
  }
}

document.addEventListener('DOMContentLoaded', () => {
  HistoryController.init();
});

window.HistoryController = HistoryController;
window.viewPastReport = viewPastReport;
window.deleteInterviewSession = deleteInterviewSession;
