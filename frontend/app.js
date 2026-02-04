/**
 * AI Interview Intelligence - Frontend Application
 * Main JavaScript file handling all UI interactions and API calls
 */

// ========== Configuration ==========
const API_BASE_URL = 'http://localhost:8000/api';

// ========== State Management ==========
const state = {
    token: localStorage.getItem('token'),
    user: null,
    jobs: [],
    candidates: [],
    currentJobId: null
};

// ========== API Helper ==========
async function api(endpoint, options = {}) {
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };

    if (state.token) {
        headers['Authorization'] = `Bearer ${state.token}`;
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers
    });

    if (response.status === 401) {
        logout();
        throw new Error('Session expired');
    }

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Request failed' }));
        throw new Error(error.detail || 'Request failed');
    }

    if (response.status === 204) return null;
    return response.json();
}

async function apiForm(endpoint, formData) {
    const headers = {};
    if (state.token) {
        headers['Authorization'] = `Bearer ${state.token}`;
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        headers,
        body: formData
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Upload failed' }));
        throw new Error(error.detail || 'Upload failed');
    }

    return response.json();
}

// ========== Toast Notifications ==========
function showToast(message, type = 'success') {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => toast.remove(), 4000);
}

// ========== Screen Management ==========
function showScreen(screenId) {
    document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
    document.getElementById(screenId).classList.add('active');
}

function showView(viewId) {
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    document.getElementById(`${viewId}-view`).classList.add('active');

    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    document.querySelector(`[data-view="${viewId}"]`)?.classList.add('active');

    // Load data for view
    switch (viewId) {
        case 'dashboard': loadDashboard(); break;
        case 'jobs': loadJobs(); break;
        case 'candidates': loadAllCandidates(); break;
        case 'compare': loadCompareView(); break;
    }
}

// ========== Modal Management ==========
function showModal(modalId) {
    document.getElementById('modal-overlay').classList.remove('hidden');
    document.querySelectorAll('.modal').forEach(m => m.classList.add('hidden'));
    document.getElementById(modalId).classList.remove('hidden');
}

function hideModals() {
    document.getElementById('modal-overlay').classList.add('hidden');
    document.querySelectorAll('.modal').forEach(m => m.classList.add('hidden'));
}

// ========== Auth Functions ==========
async function login(email, password) {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formData
    });

    if (!response.ok) {
        throw new Error('Invalid credentials');
    }

    const data = await response.json();
    state.token = data.access_token;
    localStorage.setItem('token', data.access_token);

    await loadUser();
    showScreen('dashboard-screen');
    showView('dashboard');
}

async function register(name, email, company, password) {
    await api('/auth/register', {
        method: 'POST',
        body: JSON.stringify({
            email,
            password,
            full_name: name,
            company
        })
    });

    await login(email, password);
}

async function loadUser() {
    state.user = await api('/auth/me');
    document.getElementById('user-name').textContent = state.user.full_name || 'User';
    document.getElementById('user-email').textContent = state.user.email;
}

function logout() {
    state.token = null;
    state.user = null;
    localStorage.removeItem('token');
    showScreen('auth-screen');
}

// ========== Dashboard Functions ==========
async function loadDashboard() {
    try {
        const data = await api('/compare/dashboard');

        document.getElementById('stat-jobs').textContent = data.total_jobs;
        document.getElementById('stat-candidates').textContent = data.total_candidates;
        document.getElementById('stat-interviews').textContent = data.completed_interviews;
        document.getElementById('stat-avg-score').textContent = data.average_score ? data.average_score.toFixed(0) : '--';

        const topCandidates = document.getElementById('top-candidates');
        if (data.top_candidates && data.top_candidates.length > 0) {
            topCandidates.innerHTML = data.top_candidates.map(c => `
                <div class="candidate-item">
                    <div class="candidate-info">
                        <strong>${escapeHtml(c.name)}</strong>
                        <span>${escapeHtml(c.job)}</span>
                    </div>
                    <span class="score-badge ${getScoreClass(c.score)}">${c.score.toFixed(0)}</span>
                </div>
            `).join('');
        } else {
            topCandidates.innerHTML = '<p class="empty-state">No candidates yet. Create a job to get started!</p>';
        }
    } catch (err) {
        console.error('Dashboard load error:', err);
    }
}

// ========== Jobs Functions ==========
async function loadJobs() {
    try {
        state.jobs = await api('/jobs/');
        renderJobs();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

function renderJobs() {
    const container = document.getElementById('jobs-list');

    if (state.jobs.length === 0) {
        container.innerHTML = '<p class="empty-state">No jobs created yet. Click "Create Job" to add your first position!</p>';
        return;
    }

    container.innerHTML = state.jobs.map(job => `
        <div class="job-card" data-job-id="${job.id}">
            <h3>${escapeHtml(job.title)}</h3>
            <p>${escapeHtml(job.description || 'No description')}</p>
            <div class="job-skills">
                ${(job.required_skills || []).slice(0, 4).map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join('')}
                ${(job.required_skills || []).length > 4 ? `<span class="skill-tag">+${job.required_skills.length - 4}</span>` : ''}
            </div>
            <div class="job-meta">
                <span>👥 ${job.candidate_count} candidates</span>
                <div class="job-actions">
                    <button class="btn btn-small btn-ghost" onclick="addCandidateToJob(${job.id})">Add Candidate</button>
                    <button class="btn btn-small btn-primary" onclick="viewJobCandidates(${job.id})">View</button>
                </div>
            </div>
        </div>
    `).join('');
}

async function createJob(title, description, skills) {
    try {
        await api('/jobs/', {
            method: 'POST',
            body: JSON.stringify({
                title,
                description,
                required_skills: skills.split(',').map(s => s.trim()).filter(s => s)
            })
        });

        hideModals();
        showToast('Job created successfully!');
        loadJobs();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

function addCandidateToJob(jobId) {
    state.currentJobId = jobId;
    document.getElementById('candidate-job-id').value = jobId;
    showModal('candidate-modal');
}

function viewJobCandidates(jobId) {
    state.currentJobId = jobId;
    showView('candidates');
}

// ========== Candidates Functions ==========
async function loadAllCandidates() {
    try {
        // First load jobs for filter
        if (state.jobs.length === 0) {
            state.jobs = await api('/jobs/');
        }

        const filter = document.getElementById('job-filter');
        filter.innerHTML = '<option value="">All Jobs</option>' +
            state.jobs.map(j => `<option value="${j.id}">${escapeHtml(j.title)}</option>`).join('');

        if (state.currentJobId) {
            filter.value = state.currentJobId;
        }

        // Load candidates
        const tbody = document.getElementById('candidates-tbody');
        tbody.innerHTML = '<tr><td colspan="5" class="loading">Loading...</td></tr>';

        let allCandidates = [];
        const jobsToLoad = state.currentJobId ?
            state.jobs.filter(j => j.id === state.currentJobId) :
            state.jobs;

        for (const job of jobsToLoad) {
            const candidates = await api(`/jobs/${job.id}/candidates/`);
            allCandidates.push(...candidates.map(c => ({ ...c, jobTitle: job.title })));
        }

        state.candidates = allCandidates;
        renderCandidates();

    } catch (err) {
        showToast(err.message, 'error');
    }
}

function renderCandidates() {
    const tbody = document.getElementById('candidates-tbody');

    if (state.candidates.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No candidates found.</td></tr>';
        return;
    }

    tbody.innerHTML = state.candidates.map(c => `
        <tr>
            <td><strong>${escapeHtml(c.name)}</strong></td>
            <td>${escapeHtml(c.jobTitle || '')}</td>
            <td>
                ${c.latest_score ?
            `<span class="score-badge ${getScoreClass(c.latest_score)}">${c.latest_score.toFixed(0)}</span>` :
            '<span class="status-badge status-pending">Not scored</span>'}
            </td>
            <td><span class="status-badge ${c.latest_score ? 'status-completed' : 'status-pending'}">
                ${c.latest_score ? 'Analyzed' : 'Pending'}
            </span></td>
            <td>
                <button class="btn btn-small btn-primary" onclick="uploadInterview(${c.id})">📤 Upload</button>
                <button class="btn btn-small btn-ghost" onclick="viewCandidateResults(${c.id}, ${c.job_id})">📊 View</button>
            </td>
        </tr>
    `).join('');
}

async function createCandidate(jobId, name, email) {
    try {
        await api(`/jobs/${jobId}/candidates/`, {
            method: 'POST',
            body: JSON.stringify({ name, email })
        });

        hideModals();
        showToast('Candidate added!');
        loadJobs();
        if (document.getElementById('candidates-view').classList.contains('active')) {
            loadAllCandidates();
        }
    } catch (err) {
        showToast(err.message, 'error');
    }
}

function uploadInterview(candidateId) {
    document.getElementById('interview-candidate-id').value = candidateId;
    document.getElementById('interview-file').value = '';
    document.getElementById('file-name').textContent = '';
    document.getElementById('interview-transcript').value = '';
    showModal('interview-modal');
}

async function submitInterview(candidateId, file, transcript) {
    try {
        let result;

        if (file) {
            const formData = new FormData();
            formData.append('file', file);
            result = await apiForm(`/interviews/upload/${candidateId}`, formData);
            showToast('Interview uploaded! Processing...');
        } else if (transcript) {
            const formData = new FormData();
            formData.append('transcript', transcript);
            result = await apiForm(`/interviews/transcript/${candidateId}`, formData);
            showToast('Interview analyzed!');
        } else {
            throw new Error('Please upload a file or enter a transcript');
        }

        hideModals();

        // Show results after short delay
        if (result.status === 'completed') {
            setTimeout(() => showInterviewResults(result), 500);
        }

        loadAllCandidates();

    } catch (err) {
        showToast(err.message, 'error');
    }
}

async function viewCandidateResults(candidateId, jobId) {
    try {
        const interviews = await api(`/interviews/candidate/${candidateId}`);

        if (interviews.length === 0) {
            showToast('No interviews found. Upload an interview first.', 'error');
            return;
        }

        const latest = interviews[0];

        if (latest.status !== 'completed') {
            showToast(`Interview status: ${latest.status}`, 'error');
            return;
        }

        showInterviewResults(latest);

    } catch (err) {
        showToast(err.message, 'error');
    }
}

function showInterviewResults(interview) {
    const content = document.getElementById('results-content');

    const skills = interview.skills_analysis || {};
    const strengths = interview.strengths || [];
    const weaknesses = interview.weaknesses || [];
    const redFlags = interview.red_flags || [];

    content.innerHTML = `
        <div class="results-header">
            <div class="score-circle ${getScoreClass(interview.overall_score)}">
                ${interview.overall_score ? interview.overall_score.toFixed(0) : '--'}
                <span>/ 100</span>
            </div>
            <div class="results-summary">
                <h3>Interview Summary</h3>
                <p>${escapeHtml(interview.summary || 'No summary available.')}</p>
            </div>
        </div>
        
        <div class="results-section">
            <h4>Skills Assessment</h4>
            <div class="skills-grid">
                ${Object.entries(skills).map(([skill, data]) => `
                    <div class="skill-item">
                        <span>${escapeHtml(skill)}</span>
                        <span class="skill-score">${data.score}/5</span>
                    </div>
                `).join('') || '<p>No skills data</p>'}
            </div>
        </div>
        
        <div class="results-section">
            <h4>💪 Strengths</h4>
            <div class="list-items">
                ${strengths.map(s => `<div class="list-item strength">✓ ${escapeHtml(s)}</div>`).join('') || '<p>None identified</p>'}
            </div>
        </div>
        
        <div class="results-section">
            <h4>📈 Areas for Improvement</h4>
            <div class="list-items">
                ${weaknesses.map(w => `<div class="list-item weakness">• ${escapeHtml(w)}</div>`).join('') || '<p>None identified</p>'}
            </div>
        </div>
        
        ${redFlags.length > 0 ? `
        <div class="results-section">
            <h4>⚠️ Red Flags</h4>
            <div class="list-items">
                ${redFlags.map(r => `<div class="list-item red-flag">! ${escapeHtml(r)}</div>`).join('')}
            </div>
        </div>
        ` : ''}
        
        ${interview.transcript ? `
        <div class="results-section">
            <h4>📝 Transcript</h4>
            <div style="background: var(--bg-primary); padding: 1rem; border-radius: 0.5rem; max-height: 300px; overflow-y: auto; white-space: pre-wrap; font-size: 0.875rem;">
${escapeHtml(interview.transcript)}
            </div>
        </div>
        ` : ''}
    `;

    showModal('results-modal');
}

// ========== Compare Functions ==========
async function loadCompareView() {
    try {
        if (state.jobs.length === 0) {
            state.jobs = await api('/jobs/');
        }

        let allCandidates = [];
        for (const job of state.jobs) {
            const candidates = await api(`/jobs/${job.id}/candidates/`);
            allCandidates.push(...candidates.map(c => ({ ...c, jobTitle: job.title })));
        }

        const container = document.getElementById('compare-candidates-list');

        if (allCandidates.length < 2) {
            container.innerHTML = '<p>Need at least 2 candidates with completed interviews to compare.</p>';
            return;
        }

        container.innerHTML = allCandidates
            .filter(c => c.latest_score)
            .map(c => `
                <label class="compare-checkbox">
                    <input type="checkbox" name="compare" value="${c.id}" onchange="updateCompareButton()">
                    <span>${escapeHtml(c.name)} (${escapeHtml(c.jobTitle)})</span>
                </label>
            `).join('');

    } catch (err) {
        showToast(err.message, 'error');
    }
}

function updateCompareButton() {
    const checked = document.querySelectorAll('input[name="compare"]:checked');
    document.getElementById('run-compare-btn').disabled = checked.length < 2;
}

async function runComparison() {
    const checked = document.querySelectorAll('input[name="compare"]:checked');
    const ids = Array.from(checked).map(c => c.value);

    try {
        const params = new URLSearchParams();
        ids.forEach(id => params.append('candidate_ids', id));

        const result = await api(`/compare/candidates?${params.toString()}`);

        const container = document.getElementById('comparison-results');
        container.classList.remove('hidden');

        container.innerHTML = `
            <div class="comparison-card">
                <h3>📊 Comparison: ${escapeHtml(result.job_title)}</h3>
                <p><strong>Recommendation:</strong> ${result.recommendation}</p>
            </div>
            
            <div class="comparison-card">
                <h3>🏆 Ranking</h3>
                ${result.ranking.map(r => `
                    <div class="candidate-item">
                        <div class="candidate-info">
                            <strong>#${r.rank} ${escapeHtml(r.candidate_name)}</strong>
                        </div>
                        <span class="score-badge ${getScoreClass(r.score)}">${r.score.toFixed(0)}</span>
                    </div>
                `).join('')}
            </div>
            
            <div class="comparison-card">
                <h3>🎯 Skills Comparison</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Skill</th>
                            ${result.candidates.map(c => `<th>${escapeHtml(c.candidate_name)}</th>`).join('')}
                        </tr>
                    </thead>
                    <tbody>
                        ${Object.entries(result.skills_comparison).map(([skill, scores]) => `
                            <tr>
                                <td>${escapeHtml(skill)}</td>
                                ${scores.map(s => `<td><span class="skill-score">${s.score}/5</span></td>`).join('')}
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;

    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ========== Utility Functions ==========
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text || '';
    return div.innerHTML;
}

function getScoreClass(score) {
    if (!score) return '';
    if (score >= 70) return 'score-high';
    if (score >= 50) return 'score-medium';
    return 'score-low';
}

// ========== Event Listeners ==========
document.addEventListener('DOMContentLoaded', () => {
    // Auth form toggling
    document.getElementById('show-register').addEventListener('click', (e) => {
        e.preventDefault();
        document.getElementById('login-form').classList.add('hidden');
        document.getElementById('register-form').classList.remove('hidden');
    });

    document.getElementById('show-login').addEventListener('click', (e) => {
        e.preventDefault();
        document.getElementById('register-form').classList.add('hidden');
        document.getElementById('login-form').classList.remove('hidden');
    });

    // Login form
    document.getElementById('login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('email').value;
        const password = document.getElementById('password').value;

        try {
            await login(email, password);
        } catch (err) {
            showToast(err.message, 'error');
        }
    });

    // Register form
    document.getElementById('register-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const name = document.getElementById('reg-name').value;
        const email = document.getElementById('reg-email').value;
        const company = document.getElementById('reg-company').value;
        const password = document.getElementById('reg-password').value;

        try {
            await register(name, email, company, password);
        } catch (err) {
            showToast(err.message, 'error');
        }
    });

    // Logout
    document.getElementById('logout-btn').addEventListener('click', logout);

    // Navigation
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', () => {
            const view = item.dataset.view;
            state.currentJobId = null;
            showView(view);
        });
    });

    // New job buttons
    document.getElementById('new-job-btn').addEventListener('click', () => showModal('job-modal'));
    document.getElementById('create-job-btn').addEventListener('click', () => showModal('job-modal'));

    // Job form
    document.getElementById('job-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const title = document.getElementById('job-title').value;
        const description = document.getElementById('job-description').value;
        const skills = document.getElementById('job-skills').value;
        createJob(title, description, skills);
    });

    // Candidate form
    document.getElementById('candidate-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const jobId = document.getElementById('candidate-job-id').value;
        const name = document.getElementById('candidate-name').value;
        const email = document.getElementById('candidate-email').value;
        createCandidate(jobId, name, email);
    });

    // Interview tabs
    document.querySelectorAll('.upload-tabs .tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.upload-tabs .tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));

            tab.classList.add('active');
            document.getElementById(`${tab.dataset.tab}-tab`).classList.add('active');
        });
    });

    // Upload zone
    const uploadZone = document.getElementById('upload-zone');
    const fileInput = document.getElementById('interview-file');

    uploadZone.addEventListener('click', () => fileInput.click());

    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('dragover');
    });

    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('dragover');
    });

    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('dragover');
        const file = e.dataTransfer.files[0];
        if (file) {
            fileInput.files = e.dataTransfer.files;
            document.getElementById('file-name').textContent = `Selected: ${file.name}`;
        }
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files[0]) {
            document.getElementById('file-name').textContent = `Selected: ${fileInput.files[0].name}`;
        }
    });

    // Interview form
    document.getElementById('interview-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const candidateId = document.getElementById('interview-candidate-id').value;
        const file = document.getElementById('interview-file').files[0];
        const transcript = document.getElementById('interview-transcript').value;
        submitInterview(candidateId, file, transcript);
    });

    // Compare button
    document.getElementById('run-compare-btn').addEventListener('click', runComparison);

    // Job filter
    document.getElementById('job-filter').addEventListener('change', (e) => {
        state.currentJobId = e.target.value ? parseInt(e.target.value) : null;
        loadAllCandidates();
    });

    // Modal close buttons
    document.querySelectorAll('.modal-close, .modal-cancel').forEach(btn => {
        btn.addEventListener('click', hideModals);
    });

    document.getElementById('modal-overlay').addEventListener('click', (e) => {
        if (e.target === e.currentTarget) hideModals();
    });

    // Check if logged in
    if (state.token) {
        loadUser()
            .then(() => {
                showScreen('dashboard-screen');
                showView('dashboard');
            })
            .catch(() => {
                logout();
            });
    }
});
