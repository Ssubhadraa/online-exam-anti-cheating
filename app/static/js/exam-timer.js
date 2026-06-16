(function () {
    const config = window.EXAM_CONFIG;
    if (!config) return;

    let secondsRemaining = config.secondsRemaining;
    const totalSeconds = config.totalSeconds;
    const timerEl = document.getElementById('exam-timer');
    const displayEl = document.getElementById('timer-display');
    let syncInterval = null;
    let countdownInterval = null;

    function formatTime(seconds) {
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = seconds % 60;
        if (h > 0) {
            return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
        }
        return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
    }

    function applyTimerColor(colorClass) {
        timerEl.classList.remove('timer-green', 'timer-amber', 'timer-red');
        if (colorClass) timerEl.classList.add(colorClass);
    }

    function updateDisplay() {
        displayEl.textContent = formatTime(Math.max(0, secondsRemaining));
        const ratio = totalSeconds > 0 ? secondsRemaining / totalSeconds : 0;
        if (ratio <= 0.1) applyTimerColor('timer-red');
        else if (ratio <= 0.25) applyTimerColor('timer-amber');
        else applyTimerColor('timer-green');
    }

    function syncWithServer() {
        fetch(config.timeRemainingUrl)
            .then(r => r.json())
            .then(data => {
                secondsRemaining = data.seconds_remaining;
                updateDisplay();
                if (data.timer_color) applyTimerColor(data.timer_color);
                if (data.status === 'auto_submitted' || secondsRemaining <= 0) {
                    window.examSubmit('timer');
                }
            })
            .catch(() => {});
    }

    function tick() {
        if (secondsRemaining <= 0) {
            window.examSubmit('timer');
            return;
        }
        secondsRemaining -= 1;
        updateDisplay();
    }

    updateDisplay();
    countdownInterval = setInterval(tick, 1000);
    syncInterval = setInterval(syncWithServer, 60000);

    window.examSubmit = function (reason) {
        clearInterval(countdownInterval);
        clearInterval(syncInterval);

        if (window.examSaveAnswers) window.examSaveAnswers();

        fetch(config.submitUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            body: JSON.stringify({ reason: reason || 'manual' })
        })
            .then(r => r.json())
            .then(data => {
                window.location.href = data.redirect || config.resultUrl;
            })
            .catch(() => {
                window.location.href = config.resultUrl;
            });
    };
})();
