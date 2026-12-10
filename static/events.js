function escapeHtml(value) {
    const element = document.createElement('div');
    element.textContent = String(value);
    return element.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

let createModal = null;
let detailModal = null;
let deletedFileSeqs = [];
let currentExistingCount = 0;

// イメージ選択枚数の個数確認
function validateMaxTwoFiles(input) {
    if (input.files && input.files.length > 2) {
        alert('現場イメージは最大2枚まで添付できます。');
        input.value = '';
    }
}

// 既存イメージの画面表示除外
function removeExistingDetailImage(btn, fileSeq) {
    deletedFileSeqs.push(fileSeq);
    currentExistingCount = Math.max(0, currentExistingCount - 1);
    btn.closest('.detail-img-item').remove();
}

// 追加イメージの選択枚数確認
function validateDetailNewFiles(input) {
    if (currentExistingCount + input.files.length > 2) {
        alert('現場イメージは最大2枚まで添付できます。');
        input.value = '';
    }
}

// 事件の登録画面表示
function openCreateEventModal() {
    document.getElementById('createTitle').value = '';
    document.getElementById('createContent').value = '';
    document.getElementById('createFiles').value = '';
    if (!createModal) {
        createModal = new bootstrap.Modal(document.getElementById('createEventModal'));
    }
    createModal.show();

    if (navigator.geolocation) {
        // 現在位置取得
        navigator.geolocation.getCurrentPosition(function(position) {
            document.getElementById('createLat').value = position.coords.latitude.toFixed(6);
            document.getElementById('createLng').value = position.coords.longitude.toFixed(6);
        });
    }
}

// 事件情報の登録リクエスト
async function submitCreateEvent() {
    const title = document.getElementById('createTitle').value.trim();
    const content = document.getElementById('createContent').value.trim();
    const fileInput = document.getElementById('createFiles');

    if (!title || !content) {
        alert('件名と内容は必須項目です。');
        return;
    }
    if (fileInput.files.length > 2) {
        alert('現場イメージは最大2枚まで添付できます。');
        fileInput.value = '';
        return;
    }

    const formData = new FormData();
    formData.append('latitude', document.getElementById('createLat').value);
    formData.append('longitude', document.getElementById('createLng').value);
    formData.append('event_type', document.getElementById('createType').value);
    formData.append('event_title', title);
    formData.append('event_content', content);

    for (let i = 0; i < fileInput.files.length; i++) {
        formData.append('images', fileInput.files[i]);
    }

    const response = await fetch('/api/event', {
        method: 'POST',
        headers: { 'X-CSRFToken': getCsrfToken() },
        body: formData,
    });
    const result = await response.json();

    if (response.ok && result.status === 'success') {
        alert(`事件が登録されました。(${result.event_number})`);
        location.reload();
    } else {
        alert(result.message || '登録に失敗しました。');
    }
}

// 事件の詳細画面表示
async function openDetailEventModal(seq) {
    const result = await apiRequest(`/api/event/${seq}`, 'GET');
    if (result.status !== 'success') {
        alert(result.message || 'データの取得に失敗しました。');
        return;
    }

    const incidentEvent = result.data;
    deletedFileSeqs = [];
    currentExistingCount = incidentEvent.files ? incidentEvent.files.length : 0;

    document.getElementById('detailSeq').value = incidentEvent.seq;
    document.getElementById('detailLat').value = incidentEvent.latitude === null ? '' : incidentEvent.latitude;
    document.getElementById('detailLng').value = incidentEvent.longitude === null ? '' : incidentEvent.longitude;
    document.getElementById('detailEventNumber').textContent = incidentEvent.event_number || '番号未設定';
    document.getElementById('detailType').value = incidentEvent.event_type || 'PATROL';
    document.getElementById('detailStatus').value = incidentEvent.status || 'RECEIVED';
    document.getElementById('detailTitle').value = incidentEvent.event_title;
    document.getElementById('detailContent').value = incidentEvent.event_content;
    document.getElementById('detailRemark').value = incidentEvent.remark || '';

    const newFileInput = document.getElementById('detailNewFiles');
    if (newFileInput) newFileInput.value = '';

    const filesBox = document.getElementById('detailFilesBox');
    filesBox.innerHTML = '';

    if (incidentEvent.files && incidentEvent.files.length > 0) {
        for (const file of incidentEvent.files) {
            const delBtn = (CURRENT_PERMS.event && CURRENT_PERMS.event.U)
                ? `<button type="button" class="btn btn-danger btn-sm position-absolute top-0 end-0 m-1 py-0 px-1" onclick="removeExistingDetailImage(this, ${file.seq})" title="イメージ削除">&times;</button>`
                : '';
            filesBox.innerHTML += `
                <div class="detail-img-item position-relative d-inline-block">
                    <a href="${escapeHtml(file.url)}" target="_blank">
                        <img src="${escapeHtml(file.url)}" alt="${escapeHtml(file.name)}" class="rounded border shadow-sm" style="height: 120px; width: 160px; object-fit: cover;">
                    </a>
                    ${delBtn}
                </div>
            `;
        }
    } else {
        filesBox.innerHTML = '<span class="text-muted small">添付イメージはありません。</span>';
    }

    if (!detailModal) {
        detailModal = new bootstrap.Modal(document.getElementById('detailEventModal'));
    }
    detailModal.show();
}

// 事件情報の更新リクエスト
async function submitUpdateEvent() {
    const seq = document.getElementById('detailSeq').value;
    const newFileInput = document.getElementById('detailNewFiles');
    const newFilesCount = newFileInput ? newFileInput.files.length : 0;

    if (currentExistingCount + newFilesCount > 2) {
        alert('現場イメージは合計最大2枚まで設定できます。');
        return;
    }

    const formData = new FormData();
    formData.append('event_type', document.getElementById('detailType').value);
    formData.append('latitude', document.getElementById('detailLat').value);
    formData.append('longitude', document.getElementById('detailLng').value);
    formData.append('status', document.getElementById('detailStatus').value);
    formData.append('event_title', document.getElementById('detailTitle').value.trim());
    formData.append('event_content', document.getElementById('detailContent').value.trim());
    formData.append('remark', document.getElementById('detailRemark').value.trim());

    for (const fileSeq of deletedFileSeqs) {
        formData.append('delete_file_seqs', fileSeq);
    }
    if (newFileInput && newFilesCount > 0) {
        for (let i = 0; i < newFilesCount; i++) {
            formData.append('images', newFileInput.files[i]);
        }
    }

    const response = await fetch(`/api/event/${seq}`, {
        method: 'PUT',
        headers: { 'X-CSRFToken': getCsrfToken() },
        body: formData,
    });
    const result = await response.json();

    if (response.ok && result.status === 'success') {
        alert('更新されました。');
        location.reload();
    } else {
        alert(result.message || '更新に失敗しました。');
    }
}

// 事件一括選択
function toggleAllCheckboxes(master) {
    for (const checkbox of document.querySelectorAll('.event-checkbox')) {
        checkbox.checked = master.checked;
    }
}

// 事件削除
async function deleteSingleEvent(seq) {
    if (!confirm('この事件データを削除しますか？')) return;
    const result = await apiRequest(`/api/event/${seq}`, 'DELETE');
    if (result.status === 'success') {
        location.reload();
    } else {
        alert(result.message || '削除に失敗しました。');
    }
}

// 事件一括削除
async function deleteSelectedEvents() {
    const seqList = [];
    for (const checkbox of document.querySelectorAll('.event-checkbox:checked')) {
        seqList.push(Number(checkbox.value));
    }
    if (seqList.length === 0) {
        alert('削除する項目を選択してください。');
        return;
    }
    if (!confirm(`選択した ${seqList.length} 件を削除しますか？`)) return;

    const result = await apiRequest('/api/event', 'DELETE', { seq: seqList });
    if (result.status === 'success') {
        location.reload();
    } else {
        alert(result.message || '削除に失敗しました。');
    }
}

const targetSeq = new URLSearchParams(window.location.search).get('seq');
if (targetSeq) {
    openDetailEventModal(targetSeq);
}
