const ALERT_MANAGE_URL = '/alerts/';

function escapeHtml(value) {
    const element = document.createElement('div');
    element.textContent = value == null ? '' : String(value);
    return element.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// 警告の表示状態
function toggleAlertPanelBody(btn) {
    const box = document.getElementById('recentAlertListBox');
    const icon = btn.querySelector('i');
    box.classList.toggle('d-none');
    icon.className = box.classList.contains('d-none') ? 'bi bi-chevron-down' : 'bi bi-chevron-up';
}

// 最新警告追加
function prependRecentAlertItem(data) {
    const listBox = document.getElementById('recentAlertListBox');
    if (!listBox) return;

    const emptyMsg = document.getElementById('emptyAlertPlaceholder');
    if (emptyMsg) emptyMsg.remove();

    let urgencyClass = '';
    if (data.urgency === 'CRITICAL') {
        urgencyClass = 'alert-critical';
    } else if (data.urgency === 'WARNING') {
        urgencyClass = 'alert-warning';
    }

    const newItemHtml = `
        <div class="alert-mini-item">
            <strong>${escapeHtml(data.type)}</strong>
            <span class="alert-urgency ${urgencyClass}">${escapeHtml(data.urgency)}</span>
            <div>${escapeHtml(data.message)}</div>
            <div class="alert-created">${escapeHtml(data.created)}</div>
        </div>
    `;
    listBox.insertAdjacentHTML('afterbegin', newItemHtml);

    while (listBox.children.length > 10) {
        listBox.removeChild(listBox.lastElementChild);
    }
}

// 警告発生位置へ移動
function focusAlertLocation(lat, lng) {
    if (lat == null || lng == null) return;
    map.setView([lat, lng], 17);
}
