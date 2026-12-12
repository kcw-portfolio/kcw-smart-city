const ALERT_MANAGE_URL = document.getElementById('alert-manage-link')?.getAttribute('href') || '';

function escapeHtml(value) {
    const element = document.createElement('div');
    element.textContent = value == null ? '' : String(value);
    return element.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// アラート緊急度表示
function alertUrgencyBadge(urgency) {
    const labels = document.getElementById('alert-label-data');
    let label = urgency;
    let badgeClass = 'bg-secondary';

    if (urgency === 'CRITICAL') {
        label = labels.dataset.critical;
        badgeClass = 'bg-danger';
    } else if (urgency === 'WARNING') {
        label = labels.dataset.warning;
        badgeClass = 'bg-warning text-dark';
    }

    return `<span class="badge ${badgeClass}">${escapeHtml(label)}</span>`;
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

    const newItemHtml = `
        <div class="alert-mini-item">
            <a href="${escapeHtml(ALERT_MANAGE_URL)}" class="fw-bold text-decoration-none">${escapeHtml(data.type)} <i class="bi bi-box-arrow-up-right ms-1" style="font-size: 11px;"></i></a>
            ${alertUrgencyBadge(data.urgency)}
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
