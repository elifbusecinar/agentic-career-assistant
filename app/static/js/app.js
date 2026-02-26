/* ==================== TEST CASES ==================== */
const TEST_CASES = {
    interview: {
        sender_name: 'Jane Smith',
        sender_email: 'jane.smith@techcorp.com',
        company: 'TechCorp',
        subject: 'Interview Invitation — Software Engineer Position',
        body: 'Dear Candidate,\n\nWe reviewed your application and would like to invite you for an interview next week. Please let us know your availability.\n\nBest regards,\nJane Smith\nHR Manager, TechCorp',
    },
    technical: {
        sender_name: 'John Doe',
        sender_email: 'john.doe@startupx.io',
        company: 'StartupX',
        subject: 'Technical Screening Question',
        body: 'Hi,\n\nAs part of our screening process, could you briefly explain how REST APIs work and how you have used them in your projects?\n\nThanks,\nJohn Doe\nCTO, StartupX',
    },
    salary: {
        sender_name: 'Sarah Johnson',
        sender_email: 'sarah@bigcorp.com',
        company: 'BigCorp',
        subject: 'Compensation Discussion',
        body: 'Hello,\n\nWhat salary do you expect? We can offer $X but it\'s confidential at this stage. Please share your expected compensation range.\n\nRegards,\nSarah Johnson\nRecruiter, BigCorp',
    },
};

document.querySelectorAll('.btn-test').forEach((btn) => {
    btn.addEventListener('click', () => {
        const testType = btn.dataset.test;
        const testData = TEST_CASES[testType];
        if (!testData) return;

        document.getElementById('sender-name').value = testData.sender_name;
        document.getElementById('sender-email').value = testData.sender_email;
        document.getElementById('company').value = testData.company;
        document.getElementById('subject').value = testData.subject;
        document.getElementById('message-body').value = testData.body;

        showToast(`Loaded "${testType}" test case`, 'info');
    });
});

/* ==================== FORM SUBMISSION ==================== */
const form = document.getElementById('message-form');
const sendBtn = document.getElementById('send-btn');
const btnText = sendBtn.querySelector('.btn-text');
const btnLoader = sendBtn.querySelector('.btn-loader');
const statusBadge = document.getElementById('system-status');

form.addEventListener('submit', async (e) => {
    e.preventDefault();
    await processMessage();
});

async function processMessage() {
    const payload = {
        sender_name: document.getElementById('sender-name').value.trim(),
        sender_email: document.getElementById('sender-email').value.trim(),
        company: document.getElementById('company').value.trim(),
        subject: document.getElementById('subject').value.trim(),
        body: document.getElementById('message-body').value.trim(),
    };

    setLoading(true);
    showToast('Processing employer message...', 'info');

    try {
        const res = await fetch('/employer-message', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });

        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || `Server error: ${res.status}`);
        }

        const data = await res.json();
        displayResponse(data);
        displayMetrics(data);
        addLogEntry(data, payload.company);

        if (data.requires_human_review) {
            showToast('Human review required! Check notifications.', 'warning');
        } else {
            showToast('Response approved and sent!', 'success');
        }
    } catch (err) {
        showToast(`Error: ${err.message}`, 'error');
        console.error(err);
    } finally {
        setLoading(false);
    }
}

function setLoading(loading) {
    sendBtn.disabled = loading;
    btnText.style.display = loading ? 'none' : 'inline';
    btnLoader.style.display = loading ? 'inline' : 'none';

    if (loading) {
        statusBadge.classList.add('processing');
        statusBadge.querySelector('span:last-child').textContent = 'Processing...';
    } else {
        statusBadge.classList.remove('processing');
        statusBadge.querySelector('span:last-child').textContent = 'System Ready';
    }
}

/* ==================== DISPLAY RESPONSE ==================== */
function displayResponse(data) {
    document.getElementById('response-placeholder').style.display = 'none';
    document.getElementById('response-content').style.display = 'block';

    document.getElementById('response-text').textContent = data.response;

    const typeBadge = document.getElementById('message-type-badge');
    typeBadge.style.display = 'inline-block';
    typeBadge.textContent = formatType(data.message_type);

    const retryBadge = document.getElementById('retry-badge');
    if (data.retry_count > 0) {
        retryBadge.style.display = 'inline-block';
        retryBadge.textContent = `${data.retry_count} retry`;
    } else {
        retryBadge.style.display = 'none';
    }

    document.getElementById('meta-type').textContent = formatType(data.message_type);
    document.getElementById('meta-retries').textContent = data.retry_count;

    const statusEl = document.getElementById('meta-status');
    if (data.requires_human_review) {
        statusEl.textContent = 'Human Review';
        statusEl.style.color = '#D32F2F';
    } else if (data.retry_count > 0) {
        statusEl.textContent = 'Revised & Sent';
        statusEl.style.color = '#E68A00';
    } else {
        statusEl.textContent = 'Approved';
        statusEl.style.color = '#388E3C';
    }

    const issuesSection = document.getElementById('issues-section');
    const issuesList = document.getElementById('issues-list');
    if (data.evaluation.issues && data.evaluation.issues.length > 0) {
        issuesSection.style.display = 'block';
        issuesList.innerHTML = data.evaluation.issues.map((i) => `<li>${i}</li>`).join('');
    } else {
        issuesSection.style.display = 'none';
    }
}

/* ==================== DISPLAY METRICS ==================== */
function displayMetrics(data) {
    document.getElementById('metrics-placeholder').style.display = 'none';
    document.getElementById('metrics-content').style.display = 'block';

    const eval_ = data.evaluation;

    animateScore('eval-score', eval_.score);
    animateBar('eval-bar', eval_.score);

    animateScore('conf-score', data.confidence_score);
    animateBar('conf-bar', data.confidence_score);

    const subScores = {
        tone: eval_.tone_score,
        clarity: eval_.clarity_score,
        complete: eval_.completeness_score,
        safety: eval_.safety_score,
        relevance: eval_.relevance_score,
    };

    Object.entries(subScores).forEach(([key, val]) => {
        animateBar(`${key}-bar`, val);
        document.getElementById(`${key}-val`).textContent = val.toFixed(2);
    });

    updateRisk(data);
}

function animateScore(elementId, targetValue) {
    const el = document.getElementById(elementId);
    let current = 0;
    const step = targetValue / 30;
    const interval = setInterval(() => {
        current += step;
        if (current >= targetValue) {
            current = targetValue;
            clearInterval(interval);
        }
        el.textContent = current.toFixed(2);
    }, 20);
}

function animateBar(elementId, value) {
    const el = document.getElementById(elementId);
    setTimeout(() => {
        el.style.width = `${value * 100}%`;

        el.style.background =
            value >= 0.75
                ? 'linear-gradient(90deg, #55768c, #dc97a5)'
                : value >= 0.5
                  ? 'linear-gradient(90deg, #845747, #dc97a5)'
                  : 'linear-gradient(90deg, #b83556, #dc97a5)';
    }, 100);
}

function updateRisk(data) {
    const riskBadge = document.getElementById('risk-badge');
    const riskReason = document.getElementById('risk-reason');

    riskBadge.className = 'risk-badge';

    if (data.requires_human_review) {
        riskBadge.classList.add('risk-high');
        riskBadge.innerHTML = '<span class="risk-dot risk-dot-high"></span><span class="risk-text">Human Review Required</span>';
        riskReason.style.display = 'block';
        riskReason.textContent = data.human_review_reason || 'Flagged for manual review';
    } else if (data.confidence_score < 0.75) {
        riskBadge.classList.add('risk-medium');
        riskBadge.innerHTML = '<span class="risk-dot risk-dot-medium"></span><span class="risk-text">Medium Risk</span>';
        riskReason.style.display = 'none';
    } else {
        riskBadge.classList.add('risk-low');
        riskBadge.innerHTML = '<span class="risk-dot risk-dot-low"></span><span class="risk-text">Low Risk</span>';
        riskReason.style.display = 'none';
    }
}

/* ==================== LOG ENTRIES ==================== */
function addLogEntry(data, company) {
    const tbody = document.getElementById('logs-body');
    const emptyRow = tbody.querySelector('.logs-empty');
    if (emptyRow) emptyRow.remove();

    const now = new Date().toLocaleString('tr-TR');

    let statusClass, statusText;
    if (data.requires_human_review) {
        statusClass = 'status-human-review';
        statusText = 'Human Review';
    } else if (data.retry_count > 0) {
        statusClass = 'status-revised';
        statusText = 'Revised';
    } else {
        statusClass = 'status-approved';
        statusText = 'Approved';
    }

    const row = document.createElement('tr');
    row.innerHTML = `
        <td>${now}</td>
        <td>${company}</td>
        <td>${formatType(data.message_type)}</td>
        <td>${data.evaluation.score.toFixed(2)}</td>
        <td>${data.confidence_score.toFixed(2)}</td>
        <td>${data.retry_count}</td>
        <td><span class="${statusClass}">${statusText}</span></td>
    `;

    tbody.insertBefore(row, tbody.firstChild);
}

document.getElementById('clear-logs').addEventListener('click', () => {
    const tbody = document.getElementById('logs-body');
    tbody.innerHTML = '<tr class="logs-empty"><td colspan="7">No interactions yet. Send a message to begin.</td></tr>';
    showToast('Logs cleared', 'info');
});

/* ==================== HELPERS ==================== */
function formatType(type) {
    if (!type) return 'Unknown';
    return type
        .replace(/_/g, ' ')
        .replace(/\b\w/g, (c) => c.toUpperCase());
}

/* ==================== TOAST NOTIFICATIONS ==================== */
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease-in forwards';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

/* ==================== PERSONALIZATION MODAL ==================== */
const overlay = document.getElementById('personalize-overlay');
const slides = document.querySelectorAll('.slide');
const dots = document.querySelectorAll('.dot');
const progressFill = document.getElementById('modal-progress-fill');
const btnNext = document.getElementById('slide-next');
const btnBack = document.getElementById('slide-back');
const totalSteps = slides.length;
let currentStep = 0;

function loadPersonalization() {
    const saved = JSON.parse(localStorage.getItem('agent_profile') || '{}');
    if (saved.name) document.getElementById('p-name').value = saved.name;
    if (saved.title) document.getElementById('p-title').value = saved.title;
    if (saved.email) document.getElementById('p-email').value = saved.email;
    if (saved.tone) {
        const radio = document.querySelector(`input[name="tone"][value="${saved.tone}"]`);
        if (radio) radio.checked = true;
    }
    if (saved.priorities) {
        document.querySelectorAll('.check-card input').forEach((cb) => {
            cb.checked = saved.priorities.includes(cb.value);
        });
    }
}

function savePersonalization() {
    const profile = {
        name: document.getElementById('p-name').value.trim(),
        title: document.getElementById('p-title').value.trim(),
        email: document.getElementById('p-email').value.trim(),
        tone: document.querySelector('input[name="tone"]:checked')?.value || 'professional',
        priorities: [...document.querySelectorAll('.check-card input:checked')].map((c) => c.value),
    };
    localStorage.setItem('agent_profile', JSON.stringify(profile));
    localStorage.setItem('agent_personalized', 'true');
    return profile;
}

function getPersonalization() {
    return JSON.parse(localStorage.getItem('agent_profile') || '{}');
}

function goToStep(step) {
    const prev = currentStep;
    currentStep = step;

    slides.forEach((s, i) => {
        s.classList.remove('active', 'exit-left', 'enter-right');
        if (i === currentStep) {
            s.classList.add(step > prev ? 'enter-right' : 'exit-left');
            requestAnimationFrame(() => {
                requestAnimationFrame(() => s.classList.add('active'));
            });
        } else if (i === prev) {
            s.classList.add(step > prev ? 'exit-left' : 'enter-right');
        }
    });

    dots.forEach((d, i) => d.classList.toggle('active', i === currentStep));
    progressFill.style.width = `${((currentStep + 1) / totalSteps) * 100}%`;

    btnBack.style.visibility = currentStep === 0 ? 'hidden' : 'visible';

    if (currentStep === totalSteps - 1) {
        btnNext.textContent = 'Done';
        const p = savePersonalization();
        const summary = document.getElementById('done-summary');
        summary.innerHTML =
            `<strong>${p.name || 'Not set'}</strong> &middot; ${p.title || 'Not set'}<br>` +
            `Tone: ${p.tone} &middot; Priorities: ${p.priorities.length} selected`;
    } else if (currentStep === 0) {
        btnNext.textContent = 'Get Started';
    } else {
        btnNext.textContent = 'Continue';
    }
}

function openPersonalize() {
    loadPersonalization();
    currentStep = 0;
    slides.forEach((s) => s.classList.remove('active', 'exit-left', 'enter-right'));
    slides[0].classList.add('active');
    dots.forEach((d, i) => d.classList.toggle('active', i === 0));
    progressFill.style.width = '20%';
    btnBack.style.visibility = 'hidden';
    btnNext.textContent = 'Get Started';
    overlay.classList.add('open');
}

function closePersonalize() {
    overlay.classList.remove('open');
}

document.getElementById('open-personalize').addEventListener('click', openPersonalize);
document.getElementById('close-personalize').addEventListener('click', closePersonalize);
overlay.addEventListener('click', (e) => { if (e.target === overlay) closePersonalize(); });

btnNext.addEventListener('click', () => {
    if (currentStep < totalSteps - 1) {
        goToStep(currentStep + 1);
    } else {
        savePersonalization();
        closePersonalize();
        showToast('Agent personalized successfully', 'success');
    }
});

btnBack.addEventListener('click', () => {
    if (currentStep > 0) goToStep(currentStep - 1);
});

if (!localStorage.getItem('agent_personalized')) {
    setTimeout(openPersonalize, 600);
}
