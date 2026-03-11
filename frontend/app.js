/**
 * FireReach – Frontend Logic
 * Handles form submission, progress animation, and result display.
 */

const STEP_IDS = ['step1', 'step2', 'step3', 'step4'];
const STEP_DELAYS = [0, 1500, 3000, 5000]; // simulated progress timing

function setStepState(stepId, state) {
    const el = document.getElementById(stepId);
    el.classList.remove('active', 'done');
    if (state) el.classList.add(state);
}

function simulateProgress() {
    STEP_IDS.forEach((id, i) => {
        setTimeout(() => {
            // Mark previous steps as done
            for (let j = 0; j < i; j++) setStepState(STEP_IDS[j], 'done');
            setStepState(id, 'active');
        }, STEP_DELAYS[i]);
    });
}

function revealSection(sectionId, delay) {
    setTimeout(() => {
        const el = document.getElementById(sectionId);
        el.classList.add('reveal');
    }, delay);
}

async function runOutreach() {
    const icp = document.getElementById('icp').value.trim();
    const company = document.getElementById('company').value.trim();
    const email = document.getElementById('email').value.trim();

    if (!icp || !company || !email) {
        alert('Please fill in all fields.');
        return;
    }

    // Reset UI
    const btn = document.getElementById('btnGenerate');
    btn.disabled = true;
    btn.textContent = '⏳  Processing…';

    document.getElementById('results').classList.remove('visible');
    document.querySelectorAll('.result-section').forEach(s => s.classList.remove('reveal'));
    STEP_IDS.forEach(id => setStepState(id, null));

    // Show progress
    const progressBar = document.getElementById('progressBar');
    progressBar.classList.add('active');
    simulateProgress();

    try {
        const res = await fetch('/api/outreach', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ icp, company, email }),
        });

        if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: 'Unknown error' }));
            throw new Error(err.detail || `HTTP ${res.status}`);
        }

        const data = await res.json();

        // Mark all steps done
        STEP_IDS.forEach(id => setStepState(id, 'done'));

        // Populate results
        renderSignals(data.signals);
        renderBrief(data.research_brief);
        renderEmail(data.email);
        renderStatus(data.email);
        renderExecutionLog(data.execution_log);
        renderReasoning(data.agent_reasoning);

        // Show results with staggered reveal
        document.getElementById('results').classList.add('visible');
        revealSection('sectionSignals', 300);
        revealSection('sectionBrief', 600);
        revealSection('sectionEmail', 900);
        revealSection('sectionStatus', 1200);
        revealSection('sectionReasoning', 1500);
        revealSection('sectionExecLog', 1800);

    } catch (err) {
        alert('Error: ' + err.message);
        progressBar.classList.remove('active');
    } finally {
        btn.disabled = false;
        btn.textContent = '🚀  Generate Outreach';
    }
}

function renderSignals(signals) {
    // Tags
    const tagsEl = document.getElementById('signalTags');
    tagsEl.innerHTML = signals.signals
        .map(s => `<span class="signal-tag">${s}</span>`)
        .join('');

    // Headlines
    const headlinesEl = document.getElementById('headlines');
    headlinesEl.innerHTML = signals.headlines
        .map(h => `<li>${escapeHtml(h)}</li>`)
        .join('');
}

function renderBrief(brief) {
    const el = document.getElementById('researchBrief');
    el.innerHTML = brief
        .split('\n')
        .filter(p => p.trim())
        .map(p => `<p>${escapeHtml(p)}</p>`)
        .join('');
}

function renderEmail(email) {
    document.getElementById('emailPreview').textContent = email.email_body;
}

function renderStatus(email) {
    const statusMap = {
        email_sent: 'Email Delivered',
        email_simulated: 'Email Simulated',
    };
    document.getElementById('statusText').textContent =
        statusMap[email.status] || email.status;
    document.getElementById('statusDetail').textContent =
        email.send_detail || `Recipient: ${email.recipient}`;
}

function renderReasoning(reasoning) {
    if (!reasoning) return;
    document.getElementById('reasonSignal').textContent =
        reasoning.signal_interpretation || '';
    document.getElementById('reasonIcp').textContent =
        reasoning.icp_alignment || '';
    document.getElementById('reasonStrategy').textContent =
        reasoning.outreach_strategy || '';
}

function renderExecutionLog(execLog) {
    const el = document.getElementById('execLogList');
    if (!execLog || !execLog.length) {
        el.innerHTML = '<li class="exec-log-item"><span style="color:var(--text-muted)">No execution log available.</span></li>';
        return;
    }
    el.innerHTML = execLog
        .map((entry, i) => `
            <li class="exec-log-item">
                <div class="exec-log-num">${i + 1}</div>
                <div class="exec-log-body">
                    <div class="exec-log-tool">${escapeHtml(entry.tool)} <span class="called-badge">${escapeHtml(entry.status)}</span></div>
                    <div class="exec-log-detail">→ ${escapeHtml(entry.detail)}</div>
                </div>
            </li>`)
        .join('');
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
