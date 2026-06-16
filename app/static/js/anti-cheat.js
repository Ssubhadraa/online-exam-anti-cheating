(function () {
    const config = window.EXAM_CONFIG;
    if (!config) return;

    const modal = document.getElementById('violation-modal');
    const titleEl = document.getElementById('violation-title');
    const messageEl = document.getElementById('violation-message');
    const dismissBtn = document.getElementById('violation-dismiss');

    let violationCooldown = false;

    const warnings = {
        1: {
            title: 'Warning',
            message: 'Please stay on the exam tab. Switching away is monitored.',
            className: 'timer-amber'
        },
        2: {
            title: 'Final Warning',
            message: 'This is your final warning — the next violation will auto-submit your exam.',
            className: 'timer-red'
        }
    };

    function showWarning(count, max) {
        const warning = warnings[count] || {
            title: 'Exam Submitted',
            message: 'Maximum violations reached. Your exam is being submitted.',
            className: 'timer-red'
        };
        titleEl.textContent = warning.title;
        messageEl.textContent = warning.message;
        modal.classList.remove('hidden');
    }

    dismissBtn.addEventListener('click', () => {
        modal.classList.add('hidden');
    });

    function reportViolation(type) {
        if (violationCooldown) return;
        violationCooldown = true;
        setTimeout(() => { violationCooldown = false; }, 2000);

        fetch(config.violationsUrl, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ violation_type: type })
        })
            .then(r => r.json())
            .then(data => {
                if (data.auto_submitted) {
                    showWarning(data.count, data.max);
                    setTimeout(() => {
                        if (window.examSubmit) window.examSubmit('violations');
                    }, 1500);
                } else {
                    showWarning(data.count, data.max);
                }
            })
            .catch(() => {});
    }

    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            reportViolation('tab_switch');
        }
    });

    window.addEventListener('blur', () => {
        reportViolation('window_blur');
    });

    document.addEventListener('fullscreenchange', () => {
        if (!document.fullscreenElement) {
            reportViolation('fullscreen_exit');
        }
    });

    function requestFullscreen() {
        const el = document.documentElement;
        if (el.requestFullscreen) {
            el.requestFullscreen().catch(() => {});
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', requestFullscreen);
    } else {
        requestFullscreen();
    }
})();
