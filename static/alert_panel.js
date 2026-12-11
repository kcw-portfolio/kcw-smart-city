const ALERT_MANAGE_URL = '/alerts/';

// HTML文字列変換
function escapeHtml(value) {
    const element = document.createElement('div');
    element.textContent = value == null ? '' : String(value);
    return element.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// 最新アラートパネル折りたたみ
// 警告一覧の表示状態切替
function toggleAlertPanelBody(btn) {
    const box = document.getElementById('recentAlertListBox');
    const icon = btn.querySelector('i');
    box.classList.toggle('d-none');
    icon.className = box.classList.contains('d-none') ? 'bi bi-chevron-down' : 'bi bi-chevron-up';
}

// 一覧先頭への最新警告追加
function prependRecentAlertItem(data) {
    const listBox = document.getElementById('recentAlertListBox');
    if (!listBox) return;

    const emptyMsg = document.getElementById('emptyAlertPlaceholder');
    if (emptyMsg) emptyMsg.remove();

    const badgeHtml = data.urgency === 'CRITICAL'
        ? '<span class="badge bg-danger" style="font-size: 10px;">緊急</span>'
        : '<span class="badge bg-warning text-dark" style="font-size: 10px;">警告</span>';

    const newItemHtml = `
        <div class="alert-mini-item bg-danger-subtle rounded px-2 mb-1">
            <div class="d-flex justify-content-between align-items-center mb-1">
                <a href="${ALERT_MANAGE_URL}" class="fw-bold text-dark text-decoration-none">
                    ${escapeHtml(data.type)} <i class="bi bi-box-arrow-up-right text-primary" style="font-size: 10px;"></i>
                </a>
                ${badgeHtml}
            </div>
            <div class="text-secondary text-truncate" title="${escapeHtml(data.message)}">${escapeHtml(data.message)}</div>
            <div class="text-muted mt-1" style="font-size: 10px;">${escapeHtml(data.created)}</div>
        </div>
    `;
    listBox.insertAdjacentHTML('afterbegin', newItemHtml);

    while (listBox.children.length > 10) {
        listBox.removeChild(listBox.lastElementChild);
    }
}

// 警告発生位置への地図移動
function focusAlertLocation(lat, lng) {
    if (lat == null || lng == null) return;
    map.setView([lat, lng], 17);
}
