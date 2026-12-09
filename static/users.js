let userModal = null;
let groupModal = null;

// ユーザーの登録・編集画面表示
async function openUserModal(seq = null) {
    if (!userModal) {
        userModal = new bootstrap.Modal(document.getElementById('userModal'));
    }
    document.getElementById('usrSeq').value = seq || '';
    const emailInput = document.getElementById('usrEmail');

    if (seq) {
        document.getElementById('userModalTitle').innerText = 'ユーザー情報修正';
        document.getElementById('usrPwLabel').innerText = 'パスワード（変更時のみ入力）';
        emailInput.disabled = true;
        const response = await apiRequest(`/api/user/${seq}`, 'GET');
        if (response.status === 'success') {
            const user = response.data;
            emailInput.value = user.email;
            document.getElementById('usrPassword').value = '';
            document.getElementById('usrName').value = user.name;
            document.getElementById('usrGroup').value = user.group_seq;
            document.getElementById('usrRole').value = user.role_seq;
            document.getElementById('usrPhone').value = user.phone;
            document.getElementById('usrAddress').value = user.address;
            userModal.show();
        }
    } else {
        document.getElementById('userModalTitle').innerText = 'ユーザー登録';
        document.getElementById('usrPwLabel').innerText = 'パスワード *';
        emailInput.disabled = false;
        emailInput.value = '';
        document.getElementById('usrPassword').value = '';
        document.getElementById('usrName').value = '';
        document.getElementById('usrGroup').value = '';
        document.getElementById('usrRole').value = '';
        document.getElementById('usrPhone').value = '';
        document.getElementById('usrAddress').value = '';
        userModal.show();
    }
}

// ユーザー情報登録・更新
async function saveUser() {
    const seq = document.getElementById('usrSeq').value;
    const payload = {
        email: document.getElementById('usrEmail').value,
        password: document.getElementById('usrPassword').value,
        name: document.getElementById('usrName').value,
        group_seq: document.getElementById('usrGroup').value,
        role_seq: document.getElementById('usrRole').value,
        phone: document.getElementById('usrPhone').value,
        address: document.getElementById('usrAddress').value,
    };
    if (!payload.name || (!seq && (!payload.email || !payload.password))) {
        alert('必須項目を入力してください。');
        return;
    }
    const url = seq ? `/api/user/${seq}` : '/api/user';
    const method = seq ? 'PUT' : 'POST';
    const response = await apiRequest(url, method, payload);
    if (response.status === 'success') location.reload();
    else alert(response.message || 'エラーが発生しました。');
}

// ユーザー削除
async function deleteSingleUser(seq) {
    if (!confirm('このユーザーを削除しますか？')) return;
    const response = await apiRequest(`/api/user/${seq}`, 'DELETE');
    if (response.status === 'success') location.reload();
    else alert(response.message);
}

// ユーザーの選択状態一括切替
function toggleAllUserChecks(master) {
    for (const checkbox of document.querySelectorAll('.user-check')) {
        checkbox.checked = master.checked;
    }
}

// ユーザー一括削除
async function bulkDeleteUsers() {
    const seqList = [];
    for (const checkbox of document.querySelectorAll('.user-check:checked')) {
        seqList.push(Number(checkbox.value));
    }
    if (seqList.length === 0) {
        alert('削除するユーザーを選択してください。');
        return;
    }
    if (!confirm(`選択した ${seqList.length} 名のユーザーを削除しますか？`)) return;
    const response = await apiRequest('/api/user', 'DELETE', { seq: seqList });
    if (response.status === 'success') location.reload();
    else alert(response.message);
}

// グループの登録・編集画面表示
async function openGroupModal(seq = null) {
    if (!groupModal) {
        groupModal = new bootstrap.Modal(document.getElementById('groupModal'));
    }
    document.getElementById('grpSeq').value = seq || '';

    if (seq) {
        document.getElementById('groupModalTitle').innerText = 'グループ情報修正';
        const response = await apiRequest(`/api/group/${seq}`, 'GET');
        if (response.status === 'success') {
            const group = response.data;
            document.getElementById('grpName').value = group.name;
            document.getElementById('grpPrefix').value = group.event_prefix;
            document.getElementById('grpPhone').value = group.phone;
            document.getElementById('grpAddress').value = group.address;
            document.getElementById('grpRemark').value = group.remark;
            groupModal.show();
        }
    } else {
        document.getElementById('groupModalTitle').innerText = 'グループ登録';
        document.getElementById('grpName').value = '';
        document.getElementById('grpPrefix').value = '';
        document.getElementById('grpPhone').value = '';
        document.getElementById('grpAddress').value = '';
        document.getElementById('grpRemark').value = '';
        groupModal.show();
    }
}

// グループ情報登録・更新
async function saveGroup() {
    const seq = document.getElementById('grpSeq').value;
    const payload = {
        name: document.getElementById('grpName').value,
        event_prefix: document.getElementById('grpPrefix').value,
        phone: document.getElementById('grpPhone').value,
        address: document.getElementById('grpAddress').value,
        remark: document.getElementById('grpRemark').value,
    };
    if (!payload.name) {
        alert('グループ名を入力してください。');
        return;
    }
    const url = seq ? `/api/group/${seq}` : '/api/group';
    const method = seq ? 'PUT' : 'POST';
    const response = await apiRequest(url, method, payload);
    if (response.status === 'success') location.reload();
    else alert(response.message || 'エラーが発生しました。');
}

// 指定されたグループ削除
async function deleteSingleGroup(seq) {
    if (!confirm('このグループを削除しますか？')) return;
    const response = await apiRequest(`/api/group/${seq}`, 'DELETE');
    if (response.status === 'success') location.reload();
    else alert(response.message);
}
