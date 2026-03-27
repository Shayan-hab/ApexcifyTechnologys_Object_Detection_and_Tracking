document.addEventListener("DOMContentLoaded", () => {
    const fpsBadge = document.getElementById("fps-badge");
    const objectsList = document.getElementById("objects-list");
    const alertOverlay = document.getElementById("alert-overlay");
    const terminalOutput = document.getElementById("terminal-output");
    const videoStream = document.getElementById("video-stream");
    const btnWebcam = document.getElementById("btn-webcam");
    const videoUpload = document.getElementById("video-upload");
    const uploadStatus = document.getElementById("upload-status");
    const systemStatusText = document.getElementById("system-status-text");
    const systemStatusIndicator = document.getElementById("system-status-indicator");
    
    const classNames = {
        0: 'PERSON', 1: 'BICYCLE', 2: 'CAR', 3: 'MOTORCYCLE', 5: 'BUS', 7: 'TRUCK'
    };

    function logTerminal(msg, type="default") {
        const div = document.createElement("div");
        div.innerText = `> ${msg}`;
        if (type === "warn") div.className = "warn";
        if (type === "info") div.className = "info";
        terminalOutput.appendChild(div);
        terminalOutput.scrollTop = terminalOutput.scrollHeight;
        
        if (terminalOutput.childNodes.length > 50) {
            terminalOutput.removeChild(terminalOutput.firstChild);
        }
    }

    btnWebcam.addEventListener("click", async () => {
        btnWebcam.disabled = true;
        btnWebcam.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> INIT...`;
        logTerminal("INITIALIZING CAM DEVICE...", "info");
        try {
            const res = await fetch('/set_source', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({source: 'webcam'})
            });
            const data = await res.json();
            if(data.status === 'success') {
                videoStream.src = "/video_feed?" + new Date().getTime();
                uploadStatus.innerText = "WEBCAM ONLINE";
                logTerminal("WEBCAM FEED SECURED.", "info");
            }
        } catch (err) {
            logTerminal("CAM INIT FAILED.", "warn");
        }
        btnWebcam.innerHTML = `<i class="fa-solid fa-camera"></i> INIT WEBCAM`;
        btnWebcam.disabled = false;
    });

    videoUpload.addEventListener("change", async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append("video", file);

        uploadStatus.innerText = "UPLOADING...";
        logTerminal(`UPLOADING FILE: ${file.name}...`);
        
        try {
            const res = await fetch('/upload_video', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            if (data.status === 'success') {
                uploadStatus.innerHTML = "DATA UPLOADED";
                logTerminal("FILE RECEIVED. INITIATING ENGINE.", "info");
                setTimeout(() => {
                    videoStream.src = "/video_feed?" + new Date().getTime();
                }, 1000);
            } else {
                uploadStatus.innerText = "ERROR";
                logTerminal("UPLOAD FAILED: " + data.message, "warn");
            }
        } catch (err) {
            uploadStatus.innerText = "ERROR";
            logTerminal("NETWORK ERROR ON UPLOAD.", "warn");
        }
    });

    setInterval(async () => {
        try {
            const response = await fetch('/stats');
            if (response.ok) {
                const data = await response.json();
                updateDashboard(data);
            }
        } catch (error) {}
    }, 500);

    let lastAlertState = false;
    let knownTracks = new Set(); // We check the new tracks that are logged in stats if we pass them
    let lastProximityAlert = false;

    function updateDashboard(data) {
        fpsBadge.innerText = `SYNC: ${data.fps} FPS`;

        if (data.status) {
            systemStatusText.innerText = data.status.toUpperCase();
            if (data.status.toLowerCase().includes("error")) {
                systemStatusIndicator.classList.remove('online');
                systemStatusIndicator.classList.add('error');
            } else {
                systemStatusIndicator.classList.remove('error');
                systemStatusIndicator.classList.add('online');
            }
        }

        updateCounts(data.counts);

        // Terminal logging for alerts
        if (data.alert && !lastAlertState) {
            logTerminal("ALERT: UNAUTHORIZED ENTITY IN RESTRICTED ZONE!", "warn");
            alertOverlay.classList.remove('hidden');
        } else if (!data.alert && lastAlertState) {
            logTerminal("ZONE SECURE.", "info");
            alertOverlay.classList.add('hidden');
        }
        lastAlertState = data.alert;
        
        // Terminal logging for proximity
        if (data.proximity_alert && !lastProximityAlert) {
            logTerminal("WARNING: MULTIPLE ENTITIES IN CLOSE PROXIMITY!", "warn");
        }
        lastProximityAlert = data.proximity_alert;

        // Terminal logging for new tracts
        if (data.new_tracks && data.new_tracks.length > 0) {
            data.new_tracks.forEach(t => {
                if (!knownTracks.has(t)) {
                    logTerminal(`TARGET ACQUIRED: ID#${t}`, "info");
                    knownTracks.add(t);
                }
            });
        }
    }

    function updateCounts(counts) {
        if (!counts || Object.keys(counts).length === 0) {
            objectsList.innerHTML = `<div class="placeholder-text">NO TARGETS ACQUIRED</div>`;
            return;
        }

        let html = '';
        for (const [cls_id, count] of Object.entries(counts)) {
            const className = classNames[cls_id] || `ENTITY_${cls_id}`;
            html += `
                <div class="object-item">
                    <span class="object-name">[${className}]</span>
                    <span class="object-count">${count}</span>
                </div>
            `;
        }
        objectsList.innerHTML = html;
    }
});
