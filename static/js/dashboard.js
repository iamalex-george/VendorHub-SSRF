document.addEventListener("DOMContentLoaded", () => {
    const banner = document.getElementById("lab-success-banner");
    const statusElement = document.getElementById("lab-status-value");

    if (!banner || !statusElement) {
        console.error("Lab status interface elements were not found.");
        return;
    }

    let audioContext = null;
    let soundPlayed = false;
    let soundStarting = false;
    let soundPending = banner.dataset.playSound === "true";

    let previousSolvedState =
        statusElement.dataset.solved === "true";

    async function playChime() {
        if (soundPlayed || soundStarting || !soundPending) {
            return;
        }

        const AudioContextClass =
            window.AudioContext || window.webkitAudioContext;

        if (!AudioContextClass) {
            console.warn("AudioContext is not supported by this browser.");
            return;
        }

        soundStarting = true;

        try {
            if (!audioContext) {
                audioContext = new AudioContextClass();
            }

            if (audioContext.state !== "running") {
                await audioContext.resume();
            }

            if (audioContext.state !== "running") {
                return;
            }

            const now = audioContext.currentTime;

            const notes = [
                { frequency: 880, start: 0, duration: 0.16 },
                { frequency: 1174.66, start: 0.17, duration: 0.22 }
            ];

            notes.forEach((note) => {
                const oscillator = audioContext.createOscillator();
                const gain = audioContext.createGain();

                oscillator.type = "sine";
                oscillator.frequency.value = note.frequency;

                gain.gain.setValueAtTime(0.0001, now + note.start);
                gain.gain.exponentialRampToValueAtTime(
                    0.45,
                    now + note.start + 0.025
                );
                gain.gain.exponentialRampToValueAtTime(
                    0.0001,
                    now + note.start + note.duration
                );

                oscillator.connect(gain);
                gain.connect(audioContext.destination);

                oscillator.start(now + note.start);
                oscillator.stop(now + note.start + note.duration);
            });

            soundPlayed = true;
            soundPending = false;

            document.removeEventListener("pointerdown", retryPlayback);
            document.removeEventListener("keydown", retryPlayback);

        } catch (error) {
            console.warn("Notification sound could not be played:", error);
        } finally {
            soundStarting = false;
        }
    }

    function retryPlayback() {
        playChime();
    }

    // Handle a successful solve completed before this page loaded.
    if (soundPending) {
        document.addEventListener("pointerdown", retryPlayback);
        document.addEventListener("keydown", retryPlayback);
        playChime();
    }

    // Handle a lab that was already solved when the page loaded.
    if (previousSolvedState) {
        banner.hidden = false;
        banner.dataset.visible = "true";
    } else {
        banner.hidden = true;
    }

});
