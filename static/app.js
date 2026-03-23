/**
 * Resume Analyzer Pro — Frontend JS
 * Fixes: relative API URL, tab selector, modal API, export handlers, comparison tab
 */

'use strict';

// ── API (relative, served by Flask) ──────────────────────────
const API = '/api';

// ── State ─────────────────────────────────────────────────────
let selectedFile   = null;
let currentResumeId = null;
let currentAnalysis = null;
let compareId1 = null;
let compareId2 = null;
let statsLoaded   = false;
let historyLoaded = false;

// ── DOM refs ──────────────────────────────────────────────────
const dropZone        = document.getElementById('dropZone');
const fileInput       = document.getElementById('fileInput');
const uploadForm      = document.getElementById('uploadForm');
const selectedFileName = document.getElementById('selectedFileName');
const selectedFileSize = document.getElementById('selectedFileSize');
const removeFileBtn   = document.getElementById('removeFile');
const candidateNameInput = document.getElementById('candidateName');
const uploadBtn       = document.getElementById('uploadBtn');
const analysisResult  = document.getElementById('analysisResult');
const historyList     = document.getElementById('historyList');
const statsContent    = document.getElementById('statsContent');
const compareList1    = document.getElementById('compareList1');
const compareList2    = document.getElementById('compareList2');
const compareBtn      = document.getElementById('compareBtn');
const comparisonResult = document.getElementById('comparisonResult');
const modalBody       = document.getElementById('modalBody');
const statusDot       = document.getElementById('statusDot');
const themeToggle     = document.getElementById('themeToggle');
const themeIcon       = document.getElementById('themeIcon');

// ── Init ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initTabs();
    initUpload();
    initModal();
    checkHealth();
});

// ── Theme ─────────────────────────────────────────────────────
function initTheme() {
    const saved = localStorage.getItem('theme') || 'light';
    setTheme(saved);
    themeToggle.addEventListener('click', () => {
        const current = document.documentElement.getAttribute('data-theme');
        setTheme(current === 'dark' ? 'light' : 'dark');
    });
}

function setTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
    themeIcon.className = theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
}

// ── Health ────────────────────────────────────────────────────
async function checkHealth() {
    try {
        const res = await fetch(`${API}/health`);
        if (!res.ok) throw new Error();
        statusDot.innerHTML = '<span></span> Online';
        statusDot.className = 'status-dot';
    } catch {
        statusDot.innerHTML = '<span></span> Offline';
        statusDot.className = 'status-dot offline';
    }
}

// ── Tabs ──────────────────────────────────────────────────────
function initTabs() {
    // FIX: was querying '.tab-btn' class — now queries [data-tab] attribute
    const tabBtns = document.querySelectorAll('.tab-btn[data-tab]');
    const sections = document.querySelectorAll('.tab-section');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;

            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            sections.forEach(s => s.classList.remove('active'));
            const target = document.getElementById(tabId);
            if (target) target.classList.add('active');

            // Lazy-load data
            if (tabId === 'history' && !historyLoaded) { loadHistory(); historyLoaded = true; }
            if (tabId === 'stats'   && !statsLoaded)   { loadStats();   statsLoaded = true; }
            if (tabId === 'compare') loadComparisonResumes();
        });
    });

    // Load history on first page visit (upload tab is active by default)
    loadHistory();
}

// ── File Upload ───────────────────────────────────────────────
function initUpload() {
    dropZone.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', e => {
        if (e.target.files.length > 0) handleFileSelect(e.target.files[0]);
    });

    dropZone.addEventListener('dragover', e => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
    dropZone.addEventListener('drop', e => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) handleFileSelect(e.dataTransfer.files[0]);
    });

    removeFileBtn.addEventListener('click', resetUpload);
    uploadBtn.addEventListener('click', uploadResume);

    document.getElementById('refreshHistory').addEventListener('click', () => {
        historyLoaded = false;
        loadHistory();
    });

    // FIX: wire export history button
    document.getElementById('exportHistory').addEventListener('click', () => exportAllJSON());
}

function handleFileSelect(file) {
    const validExtensions = ['.pdf', '.docx', '.txt'];
    const ext = '.' + file.name.split('.').pop().toLowerCase();

    if (!validExtensions.includes(ext)) {
        showToast('Invalid file type. Please upload PDF, DOCX, or TXT.', 'error');
        return;
    }

    selectedFile = file;
    selectedFileName.textContent = file.name;
    selectedFileSize.textContent = formatBytes(file.size);

    // Set icon based on type
    const iconEl = document.getElementById('fileTypeIcon');
    if (ext === '.pdf')  iconEl.className = 'fas fa-file-pdf';
    else if (ext === '.docx') iconEl.className = 'fas fa-file-word';
    else iconEl.className = 'fas fa-file-alt';

    dropZone.style.display = 'none';
    uploadForm.style.display = 'block';
    analysisResult.style.display = 'none';
}

function resetUpload() {
    selectedFile = null;
    fileInput.value = '';
    uploadForm.style.display = 'none';
    dropZone.style.display = 'block';
    analysisResult.style.display = 'none';
    candidateNameInput.value = '';
}

function formatBytes(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

async function uploadResume() {
    if (!selectedFile) return;

    const btnText   = uploadBtn.querySelector('.btn-text');
    const btnLoader = uploadBtn.querySelector('.btn-loader');

    btnText.style.display = 'none';
    btnLoader.style.display = 'inline-flex';
    uploadBtn.disabled = true;

    try {
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('name', candidateNameInput.value.trim() || selectedFile.name);

        const response = await fetch(`${API}/upload`, { method: 'POST', body: formData });
        const data = await response.json();

        if (response.ok) {
            currentAnalysis = data.analysis;
            displayAnalysis(data.analysis);
            historyLoaded = false; // force refresh on next visit
            showToast('Resume analyzed successfully!', 'success');
        } else {
            showToast(data.error || 'Upload failed. Please try again.', 'error');
        }
    } catch (err) {
        console.error(err);
        showToast('Could not reach the server. Make sure Flask is running.', 'error');
    } finally {
        btnText.style.display = 'inline-flex';
        btnLoader.style.display = 'none';
        uploadBtn.disabled = false;
    }
}

// ── Display Analysis ──────────────────────────────────────────
function displayAnalysis(analysis) {
    const score = analysis.score.total;
    const grade = analysis.score.grade;
    const circumference = 2 * Math.PI * 44; // r=44
    const offset = circumference - (score / 100) * circumference;

    // Build staggered delay for skills
    const skillsHTML = analysis.skills.length > 0
        ? analysis.skills.map((s, i) =>
            `<span class="skill-tag" style="animation-delay:${i * 0.04}s">${s}</span>`
          ).join('')
        : '<span style="color:var(--text-3);font-size:0.85rem;">No skills detected</span>';

    // Contact rows
    const emailVal = analysis.contact.emails.filter(Boolean).join(', ') || null;
    const phoneVal = analysis.contact.phones.filter(Boolean).join(', ') || null;
    const urlVal   = analysis.contact.urls.filter(Boolean).slice(0,2).join(', ') || null;

    // Section items
    const sectionHTML = Object.entries(analysis.sections).map(([s, present]) => `
        <div class="sec-item ${present ? 'ok' : 'miss'}">
            <i class="fas fa-${present ? 'check' : 'times'}"></i>
            ${s.charAt(0).toUpperCase() + s.slice(1)}
        </div>
    `).join('');

    // Score breakdown bars
    const bd = analysis.score.breakdown;
    const barsHTML = [
        { label: 'Contact Info', val: bd.contact_info, max: 20 },
        { label: 'Skills',       val: bd.skills,       max: 30 },
        { label: 'Education',    val: bd.education,    max: 20 },
        { label: 'Sections',     val: bd.sections,     max: 20 },
        { label: 'Length',       val: bd.length,       max: 10 }
    ].map(item => {
        const pct = Math.round((item.val / item.max) * 100);
        return `
            <div class="score-bar-item">
                <div class="score-bar-meta">
                    <span class="score-bar-name">${item.label}</span>
                    <span class="score-bar-val">${item.val}/${item.max}</span>
                </div>
                <div class="score-bar-track">
                    <div class="score-bar-fill" data-pct="${pct}"></div>
                </div>
            </div>
        `;
    }).join('');

    // Suggestions with styling
    const suggestionsHTML = analysis.suggestions.filter(Boolean).map(s => {
        let cls = 'tip', icon = 'lightbulb';
        if (s.startsWith('⚠️')) { cls = 'warn'; icon = 'exclamation-triangle'; }
        if (s.startsWith('✅')) { cls = 'ok';   icon = 'check-circle'; }
        const clean = s.replace(/^[⚠️💡✅]\s*/, '');
        return `<li class="${cls}"><i class="fas fa-${icon}"></i>${clean}</li>`;
    }).join('');

    analysisResult.innerHTML = `
        <!-- Score Hero -->
        <div class="result-hero">
            <div class="result-hero-text">
                <h3>📊 Analysis Complete</h3>
                <p>${analysis.candidate_name} &nbsp;•&nbsp; ${analysis.score.word_count} words</p>
            </div>
            <div class="score-ring-wrap">
                <svg width="110" height="110" viewBox="0 0 110 110" aria-label="Score: ${score}/100">
                    <circle class="score-ring-track" cx="55" cy="55" r="44" fill="none" stroke-width="9"/>
                    <circle class="score-ring-fill" id="scoreRingFill"
                        cx="55" cy="55" r="44" fill="none" stroke-width="9"
                        stroke-dasharray="${circumference}"
                        stroke-dashoffset="${circumference}"/>
                    <text class="score-ring-text" x="55" y="50" text-anchor="middle" font-size="22">${score}</text>
                    <text class="score-ring-text" x="55" y="68" text-anchor="middle" font-size="12" opacity="0.8">/ 100</text>
                </svg>
                <span class="score-ring-label">Grade ${grade}</span>
            </div>
        </div>

        <!-- Info sections -->
        <div class="result-sections-grid">
            <!-- Contact -->
            <div class="glass-card result-section">
                <div class="rs-title"><i class="fas fa-address-card"></i>Contact Information</div>
                <div class="contact-row">
                    <div class="ci-icon"><i class="fas fa-envelope"></i></div>
                    <div class="ci-val ${emailVal ? 'found' : 'miss'}">${emailVal || 'Not found'}</div>
                </div>
                <div class="contact-row">
                    <div class="ci-icon"><i class="fas fa-phone"></i></div>
                    <div class="ci-val ${phoneVal ? 'found' : 'miss'}">${phoneVal || 'Not found'}</div>
                </div>
                <div class="contact-row">
                    <div class="ci-icon"><i class="fas fa-link"></i></div>
                    <div class="ci-val ${urlVal ? 'found' : 'miss'}">${urlVal || 'Not found'}</div>
                </div>
            </div>

            <!-- Skills -->
            <div class="glass-card result-section">
                <div class="rs-title"><i class="fas fa-code"></i>Skills Detected (${analysis.skills.length})</div>
                <div class="skills-cloud">${skillsHTML}</div>
            </div>

            <!-- Sections -->
            <div class="glass-card result-section">
                <div class="rs-title"><i class="fas fa-list-check"></i>Resume Sections</div>
                <div class="sections-grid-inner">${sectionHTML}</div>
            </div>

            <!-- Score Breakdown -->
            <div class="glass-card result-section">
                <div class="rs-title"><i class="fas fa-chart-bar"></i>Score Breakdown</div>
                <div class="score-bars">${barsHTML}</div>
            </div>

            <!-- Suggestions -->
            <div class="glass-card result-section" style="grid-column:1/-1;">
                <div class="rs-title"><i class="fas fa-lightbulb"></i>Improvement Suggestions</div>
                <ul class="suggestions-list">${suggestionsHTML}</ul>
            </div>
        </div>
    `;

    analysisResult.style.display = 'block';
    analysisResult.scrollIntoView({ behavior: 'smooth', block: 'start' });

    // Animate ring after paint
    requestAnimationFrame(() => {
        setTimeout(() => {
            const ring = document.getElementById('scoreRingFill');
            if (ring) ring.style.strokeDashoffset = offset;
        }, 80);
        // Animate bars
        document.querySelectorAll('.score-bar-fill').forEach(bar => {
            setTimeout(() => { bar.style.width = bar.dataset.pct + '%'; }, 150);
        });
    });
}

// ── History ───────────────────────────────────────────────────
async function loadHistory() {
    historyList.innerHTML = '<div class="skeleton-list"><div class="skeleton-card"></div><div class="skeleton-card"></div><div class="skeleton-card"></div></div>';

    try {
        const res  = await fetch(`${API}/resumes`);
        const data = await res.json();

        if (data.resumes.length === 0) {
            historyList.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon"><i class="fas fa-inbox"></i></div>
                    <h3>No resumes yet</h3>
                    <p>Upload your first resume to get started!</p>
                </div>`;
            return;
        }

        historyList.innerHTML = data.resumes.map(r => {
            const grade = r.score.grade.toLowerCase();
            const date  = new Date(r.uploaded_at).toLocaleDateString('en-US', { month:'short', day:'numeric', year:'numeric' });
            const dlBtn = r.has_file
                ? `<a class="icon-btn accent" href="/api/resumes/${r.id}/download" download title="Download stored file">
                       <i class="fas fa-download"></i>
                   </a>`
                : '';
            return `
                <div class="history-card">
                    <div class="history-info">
                        <div class="h-name">${escHtml(r.candidate_name)}</div>
                        <div class="h-meta">${escHtml(r.filename)} &nbsp;•&nbsp; ${date} &nbsp;•&nbsp; ${r.score.word_count} words
                            ${r.has_file ? '<span class="db-badge"><i class="fas fa-database"></i> Stored in DB</span>' : ''}
                        </div>
                    </div>
                    <div class="history-actions">
                        <div class="grade-badge grade-${grade}" title="Grade ${r.score.grade}">${r.score.total}</div>
                        ${dlBtn}
                        <button class="icon-btn" onclick="viewResume(${r.id})"><i class="fas fa-eye"></i> View</button>
                        <button class="icon-btn danger" onclick="deleteResume(${r.id})"><i class="fas fa-trash"></i></button>
                    </div>
                </div>`;
        }).join('');
    } catch (err) {
        console.error(err);
        historyList.innerHTML = '<p class="muted-text" style="padding:40px;text-align:center;">Failed to load history. Is the server running?</p>';
    }
}

// ── View / Delete Resume ──────────────────────────────────────
async function viewResume(id) {
    try {
        const res      = await fetch(`${API}/resumes/${id}`);
        const analysis = await res.json();
        currentResumeId  = id;
        currentAnalysis  = analysis;
        displayAnalysisInModal(analysis);
    } catch {
        showToast('Failed to load resume details.', 'error');
    }
}

async function deleteResume(id) {
    if (!confirm('Are you sure you want to delete this resume?')) return;
    try {
        const res = await fetch(`${API}/resumes/${id}`, { method: 'DELETE' });
        if (res.ok) {
            showToast('Resume deleted.', 'info');
            historyLoaded = false;
            loadHistory();
            statsLoaded = false;
        } else {
            showToast('Failed to delete resume.', 'error');
        }
    } catch {
        showToast('Error connecting to server.', 'error');
    }
}

// ── Stats ─────────────────────────────────────────────────────
async function loadStats() {
    statsContent.innerHTML = '<div class="skeleton-card tall" style="width:100%;"></div>';

    try {
        const res   = await fetch(`${API}/stats`);
        const stats = await res.json();

        if (stats.total_resumes === 0) {
            statsContent.innerHTML = `
                <div class="empty-state" style="grid-column:span 2;">
                    <div class="empty-icon"><i class="fas fa-chart-pie"></i></div>
                    <h3>No data yet</h3>
                    <p>Upload resumes to see analytics!</p>
                </div>`;
            return;
        }

        const maxGrade = Math.max(...Object.values(stats.grade_distribution), 1);
        const gradeHTML = ['A','B','C','D','F'].map(g => {
            const count = stats.grade_distribution[g] || 0;
            const pct   = Math.round((count / maxGrade) * 100);
            return `
                <div class="grade-bar-item">
                    <div class="grade-bar-track">
                        <div class="grade-bar-fill-inner" data-h="${pct}" style="height:0%;"></div>
                    </div>
                    <div class="grade-bar-label">${g}</div>
                    <div class="grade-bar-count">${count}</div>
                </div>`;
        }).join('');

        const skillsHTML = stats.top_skills.length > 0
            ? stats.top_skills.map(s => `<span class="skill-tag">${s.skill} (${s.count})</span>`).join('')
            : '<span style="color:var(--text-3);">No data yet</span>';

        statsContent.innerHTML = `
            <div class="stat-card">
                <div class="stat-big">${stats.total_resumes}</div>
                <div class="stat-label">Total Resumes Analyzed</div>
            </div>
            <div class="stat-card">
                <div class="stat-big">${stats.average_score}</div>
                <div class="stat-label">Average Score</div>
            </div>
            <div class="stat-card wide">
                <div class="rs-title" style="margin-bottom:0;"><i class="fas fa-chart-bar"></i>Grade Distribution</div>
                <div class="grade-bars">${gradeHTML}</div>
            </div>
            <div class="stat-card wide">
                <div class="rs-title" style="margin-bottom:10px;"><i class="fas fa-star"></i>Top Skills</div>
                <div class="skills-cloud">${skillsHTML}</div>
            </div>
        `;

        // Animate grade bars
        requestAnimationFrame(() => {
            setTimeout(() => {
                document.querySelectorAll('.grade-bar-fill-inner').forEach(bar => {
                    bar.style.height = bar.dataset.h + '%';
                });
            }, 100);
        });

    } catch (err) {
        console.error(err);
        statsContent.innerHTML = '<p class="muted-text" style="padding:40px;text-align:center;">Failed to load statistics.</p>';
    }
}

// ── Comparison Tab ────────────────────────────────────────────
let allResumesCache = [];

async function loadComparisonResumes() {
    try {
        const res  = await fetch(`${API}/resumes`);
        const data = await res.json();
        allResumesCache = data.resumes;

        if (data.resumes.length < 2) {
            const msg = '<p class="muted-text">Upload at least 2 resumes to compare.</p>';
            compareList1.innerHTML = msg;
            compareList2.innerHTML = msg;
            return;
        }

        renderCompareList(compareList1, 1);
        renderCompareList(compareList2, 2);
    } catch {
        compareList1.innerHTML = compareList2.innerHTML = '<p class="muted-text">Failed to load resumes.</p>';
    }
}

function renderCompareList(container, slot) {
    container.innerHTML = allResumesCache.map(r => {
        const selected = (slot === 1 && r.id === compareId1) || (slot === 2 && r.id === compareId2);
        return `
            <div class="compare-item ${selected ? 'selected' : ''}" onclick="selectCompare(${slot}, ${r.id})">
                <div class="grade-badge grade-${r.score.grade.toLowerCase()}" style="width:34px;height:34px;font-size:0.78rem;">${r.score.total}</div>
                <span class="ci-name">${escHtml(r.candidate_name)}</span>
                <span class="ci-date">${new Date(r.uploaded_at).toLocaleDateString()}</span>
            </div>`;
    }).join('');
}

function selectCompare(slot, id) {
    if (slot === 1) compareId1 = id;
    else            compareId2 = id;

    renderCompareList(compareList1, 1);
    renderCompareList(compareList2, 2);
    compareBtn.disabled = !(compareId1 && compareId2 && compareId1 !== compareId2);
}

compareBtn.addEventListener('click', async () => {
    if (!compareId1 || !compareId2) return;
    try {
        const [r1, r2] = await Promise.all([
            fetch(`${API}/resumes/${compareId1}`).then(r => r.json()),
            fetch(`${API}/resumes/${compareId2}`).then(r => r.json())
        ]);
        renderComparison(r1, r2);
    } catch {
        showToast('Failed to load comparison data.', 'error');
    }
});

function renderComparison(r1, r2) {
    const winner = r1.score.total >= r2.score.total ? 1 : 2;

    const col = (r, isWinner) => `
        <div class="comparison-col glass-card">
            <div class="col-h">
                <div class="grade-badge grade-${r.score.grade.toLowerCase()}">${r.score.total}</div>
                <div>
                    <div style="font-weight:700;">${escHtml(r.candidate_name)}</div>
                    <div style="font-size:0.78rem;color:var(--text-3);">Grade ${r.score.grade}</div>
                </div>
                ${isWinner ? '<span class="winner-badge">🏆 Winner</span>' : ''}
            </div>
            <div class="score-bars">
                ${[
                    { label:'Contact', val: r.score.breakdown.contact_info, max:20 },
                    { label:'Skills',  val: r.score.breakdown.skills,       max:30 },
                    { label:'Education', val:r.score.breakdown.education,   max:20 },
                    { label:'Sections',  val:r.score.breakdown.sections,    max:20 },
                    { label:'Length',    val:r.score.breakdown.length,      max:10 }
                ].map(item => `
                    <div class="score-bar-item">
                        <div class="score-bar-meta">
                            <span class="score-bar-name">${item.label}</span>
                            <span class="score-bar-val">${item.val}/${item.max}</span>
                        </div>
                        <div class="score-bar-track">
                            <div class="score-bar-fill" data-pct="${Math.round(item.val/item.max*100)}"></div>
                        </div>
                    </div>`).join('')}
            </div>
        </div>`;

    comparisonResult.innerHTML = `<div class="comparison-grid">${col(r1, winner===1)}${col(r2, winner===2)}</div>`;
    comparisonResult.style.display = 'block';
    comparisonResult.scrollIntoView({ behavior:'smooth' });

    requestAnimationFrame(() => {
        setTimeout(() => {
            comparisonResult.querySelectorAll('.score-bar-fill').forEach(b => {
                b.style.width = b.dataset.pct + '%';
            });
        }, 100);
    });
}

// ── Modal ─────────────────────────────────────────────────────
function initModal() {
    document.getElementById('exportDetailBtn').addEventListener('click', () => {
        if (currentAnalysis) exportJSON(currentAnalysis, currentAnalysis.candidate_name);
    });

    // Download from DB button
    document.getElementById('downloadDetailBtn').addEventListener('click', () => {
        if (currentResumeId && currentAnalysis?.has_file) {
            window.location.href = `/api/resumes/${currentResumeId}/download`;
        } else {
            showToast('No file stored in database for this resume.', 'warning');
        }
    });

    document.getElementById('deleteDetailBtn').addEventListener('click', () => {
        if (!currentResumeId) return;
        if (!confirm('Delete this resume?')) return;
        deleteResume(currentResumeId);
        bootstrap.Modal.getInstance(document.getElementById('detailModal'))?.hide();
    });
}

function displayAnalysisInModal(analysis) {
    // Reuse same builder but render a compact version
    const grade = analysis.score.grade.toLowerCase();
    const emailVal = analysis.contact.emails.filter(Boolean).join(', ') || 'Not found';
    const phoneVal = analysis.contact.phones.filter(Boolean).join(', ') || 'Not found';
    const urlVal   = analysis.contact.urls.filter(Boolean).slice(0,2).join(', ') || 'Not found';
    const skills   = analysis.skills.filter(Boolean);
    const circumference = 2 * Math.PI * 44;
    const score = analysis.score.total;
    const offset = circumference - (score / 100) * circumference;

    modalBody.innerHTML = `
        <div class="result-hero" style="margin:0 0 20px;">
            <div class="result-hero-text">
                <h3>${escHtml(analysis.candidate_name)}</h3>
                <p>${escHtml(analysis.filename)} &nbsp;•&nbsp; ${new Date(analysis.uploaded_at).toLocaleString()}</p>
            </div>
            <div class="score-ring-wrap">
                <svg width="90" height="90" viewBox="0 0 110 110">
                    <circle class="score-ring-track" cx="55" cy="55" r="44" fill="none" stroke-width="9"/>
                    <circle class="score-ring-fill" id="modalRingFill"
                        cx="55" cy="55" r="44" fill="none" stroke-width="9"
                        stroke-dasharray="${circumference}" stroke-dashoffset="${circumference}"/>
                    <text class="score-ring-text" x="55" y="50" text-anchor="middle" font-size="22">${score}</text>
                    <text class="score-ring-text" x="55" y="68" text-anchor="middle" font-size="12" opacity="0.8">/ 100</text>
                </svg>
                <span class="score-ring-label">Grade ${analysis.score.grade}</span>
            </div>
        </div>
        <div class="contact-row"><div class="ci-icon"><i class="fas fa-envelope"></i></div><div class="ci-val">${escHtml(emailVal)}</div></div>
        <div class="contact-row"><div class="ci-icon"><i class="fas fa-phone"></i></div><div class="ci-val">${escHtml(phoneVal)}</div></div>
        <div class="contact-row" style="margin-bottom:16px;"><div class="ci-icon"><i class="fas fa-link"></i></div><div class="ci-val">${escHtml(urlVal)}</div></div>
        <div class="rs-title"><i class="fas fa-code"></i>Skills (${skills.length})</div>
        <div class="skills-cloud" style="margin-bottom:14px;">${skills.map(s=>`<span class="skill-tag">${s}</span>`).join('')||'None'}</div>
        <div class="sections-grid-inner" style="margin-bottom:14px;">
            ${Object.entries(analysis.sections).map(([s,p])=>`
                <div class="sec-item ${p?'ok':'miss'}">
                    <i class="fas fa-${p?'check':'times'}"></i>${s.charAt(0).toUpperCase()+s.slice(1)}
                </div>`).join('')}
        </div>
        <ul class="suggestions-list">
            ${analysis.suggestions.filter(Boolean).map(s => {
                let cls='tip', icon='lightbulb';
                if(s.startsWith('⚠️')){cls='warn';icon='exclamation-triangle';}
                if(s.startsWith('✅')){cls='ok';icon='check-circle';}
                return `<li class="${cls}"><i class="fas fa-${icon}"></i>${s.replace(/^[⚠️💡✅]\s*/,'')}</li>`;
            }).join('')}
        </ul>`;

    // FIX: use Bootstrap 5 modal API instead of modal.style.display
    const modalEl = document.getElementById('detailModal');
    const bsModal = bootstrap.Modal.getOrCreateInstance(modalEl);
    bsModal.show();

    // Animate ring
    requestAnimationFrame(() => {
        setTimeout(() => {
            const ring = document.getElementById('modalRingFill');
            if (ring) ring.style.strokeDashoffset = offset;
        }, 150);
    });
}

// ── Export ────────────────────────────────────────────────────
function exportJSON(data, name) {
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = `${(name || 'resume').replace(/\s+/g, '_')}_analysis.json`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('Analysis exported as JSON.', 'success');
}

async function exportAllJSON() {
    try {
        const res  = await fetch(`${API}/resumes`);
        const data = await res.json();
        exportJSON(data.resumes, 'all_resumes');
    } catch {
        showToast('Failed to export data.', 'error');
    }
}

// ── Toast Notifications ────────────────────────────────────────
const toastContainer = document.getElementById('toastContainer');
const TOAST_ICONS = { success:'fas fa-check-circle', error:'fas fa-times-circle', info:'fas fa-info-circle', warning:'fas fa-exclamation-triangle' };

function showToast(message, type = 'info', duration = 3500) {
    const div = document.createElement('div');
    div.className = `toast-item ${type}`;
    div.innerHTML = `
        <i class="${TOAST_ICONS[type] || TOAST_ICONS.info} toast-icon"></i>
        <span class="toast-msg">${message}</span>`;
    toastContainer.appendChild(div);

    setTimeout(() => {
        div.classList.add('out');
        div.addEventListener('animationend', () => div.remove());
    }, duration);
}

// ── Sanitize HTML ─────────────────────────────────────────────
function escHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}
