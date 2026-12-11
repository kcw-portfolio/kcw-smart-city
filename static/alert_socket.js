// アラート受信
if (CURRENT_PERMS.can_receive_alert) {
    const websocketScheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
    const alertSocket = new WebSocket(`${websocketScheme}://${window.location.host}/ws/alerts/`);

// WebSocket受信警告情報処理
    alertSocket.onmessage = function(e) {
        const data = JSON.parse(e.data);
        prependRecentAlertItem(data);

        for (const item of deviceMarkers) {
            if (item.seq === data.device_seq) {
                item.marker.setStyle({fillColor: '#dc3545'});
            }
        }

        const box = document.getElementById('realtimeAlertContainer');
        if (box) {
            const toastId = 'alert-toast-' + Date.now();
            const latitude = Number(data.latitude);
            const longitude = Number(data.longitude);
            const hasCoordinates = (data.latitude != null && data.longitude != null
                && Number.isFinite(latitude) && Number.isFinite(longitude)
                && Math.abs(latitude) <= 90 && Math.abs(longitude) <= 180);
            const clickAttribute = hasCoordinates
                ? `style="cursor: pointer;" onclick="focusAlertLocation(${latitude}, ${longitude})"`
                : '';

            box.insertAdjacentHTML('beforeend', `
                <div id="${toastId}" class="alert alert-danger shadow-lg border-danger mb-2" role="alert" ${clickAttribute}>
                    <div class="d-flex justify-content-between align-items-center fw-bold mb-1">
                        <a href="${ALERT_MANAGE_URL}" class="text-danger text-decoration-none" onclick="event.stopPropagation();">
                            <i class="bi bi-exclamation-triangle-fill me-1"></i>[${escapeHtml(data.urgency)}] ${escapeHtml(data.type)}
                            <i class="bi bi-box-arrow-up-right ms-1" style="font-size: 11px;"></i>
                        </a>
                        <button type="button" class="btn-close btn-sm" onclick="event.stopPropagation(); document.getElementById('${toastId}').remove();"></button>
                    </div>
                    <div class="small">${escapeHtml(data.message)}</div>
                    <div class="text-muted mt-1" style="font-size: 11px;">
                        ${escapeHtml(data.device_name)} / ${escapeHtml(data.created)}
                        ${hasCoordinates ? '<span class="text-danger ms-1">(クリックで位置表示)</span>' : ''}
                    </div>
                </div>
            `);
        }
    };
}
