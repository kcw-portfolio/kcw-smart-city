let roleModal = null;
let funcModal = null;

// 役割の登録・編集画面表示
async function openRoleModal(seq = null) {
    if (!roleModal) roleModal = new bootstrap.Modal(document.getElementById('roleModal'));
    document.getElementById('roleSeq').value = seq || '';

    if (seq) {
        document.getElementById('roleModalTitle').innerText = '役割修正';
        const response = await apiRequest(`/api/role/${seq}`, 'GET');
        if (response.status === 'success') {
            document.getElementById('roleName').value = response.data.name;
            document.getElementById('roleFuncSeq').value = response.data.function_seq;
            document.getElementById('roleRemark').value = response.data.remark;
            roleModal.show();
        }
    } else {
        document.getElementById('roleModalTitle').innerText = '役割登録';
        document.getElementById('roleName').value = '';
        document.getElementById('roleFuncSeq').value = '';
        document.getElementById('roleRemark').value = '';
        roleModal.show();
    }
}

// 役割情報登録・更新
async function saveRole() {
    const seq = document.getElementById('roleSeq').value;
    const payload = {
        name: document.getElementById('roleName').value,
        function_seq: document.getElementById('roleFuncSeq').value,
        remark: document.getElementById('roleRemark').value,
    };
    if (!payload.name) {
        alert('役割名を入力してください。');
        return;
    }
    const url = seq ? `/api/role/${seq}` : '/api/role';
    const method = seq ? 'PUT' : 'POST';
    const response = await apiRequest(url, method, payload);
    if (response.status === 'success') location.reload();
    else alert(response.message || 'エラーが発生しました。');
}

// 役割削除
async function deleteRole(seq) {
    if (!confirm('この役割を削除しますか？')) return;
    const response = await apiRequest(`/api/role/${seq}`, 'DELETE');
    if (response.status === 'success') location.reload();
    else alert(response.message);
}

// 条件の登録・編集画面表示
async function openFuncModal(seq = null) {
    if (!funcModal) funcModal = new bootstrap.Modal(document.getElementById('funcModal'));
    document.getElementById('funcSeq').value = seq || '';

    // チェックボックス初期化
    document.getElementById('chkViewAll').checked = false;
    document.getElementById('chkOcr').checked = false;
    document.getElementById('chkAlertAll').checked = false;
    for (const checkbox of document.querySelectorAll('.alert-dev-chk, .alert-sensor-chk')) {
        checkbox.checked = false;
    }
    for (const checkbox of document.querySelectorAll('.dev-type-chk, .perm-chk')) {
        checkbox.checked = false;
    }

    if (seq) {
        document.getElementById('funcModalTitle').innerText = '権限修正';
        const response = await apiRequest(`/api/function/${seq}`, 'GET');
        if (response.status === 'success') {
            const roleFunction = response.data;
            const cond = roleFunction.condition || {};
            document.getElementById('funcName').value = roleFunction.name;
            document.getElementById('funcRemark').value = roleFunction.remark;
            document.getElementById('chkViewAll').checked = !!cond.view_all_devices;
            document.getElementById('chkOcr').checked = !!cond.ocr;

            document.getElementById('chkAlertAll').checked = !!cond.receive_all_alerts;
            for (const checkbox of document.querySelectorAll('.alert-dev-chk')) {
                checkbox.checked = (cond.alert_device_types || []).includes(checkbox.value);
            }
            for (const checkbox of document.querySelectorAll('.alert-sensor-chk')) {
                checkbox.checked = (cond.alert_sensor_types || []).includes(checkbox.value);
            }
            const allowedTypes = cond.allowed_device_types || [];
            for (const checkbox of document.querySelectorAll('.dev-type-chk')) {
                checkbox.checked = allowedTypes.includes(checkbox.value);
            }

            const perms = cond.permissions || {};
            for (const checkbox of document.querySelectorAll('.perm-chk')) {
                const resName = checkbox.dataset.res;
                checkbox.checked = (perms[resName] || []).includes(checkbox.value);
            }
            funcModal.show();
        }
    } else {
        document.getElementById('funcModalTitle').innerText = '権限作成';
        document.getElementById('funcName').value = '';
        document.getElementById('funcRemark').value = '';
        funcModal.show();
    }
}

// 条件情報登録・更新
async function saveFunc() {
    const seq = document.getElementById('funcSeq').value;
    const allowedTypes = [];
    for (const checkbox of document.querySelectorAll('.dev-type-chk:checked')) {
        allowedTypes.push(checkbox.value);
    }
    const alertDeviceTypes = [];
    const alertSensorTypes = [];
    for (const checkbox of document.querySelectorAll('.alert-dev-chk:checked')) {
        alertDeviceTypes.push(checkbox.value);
    }
    for (const checkbox of document.querySelectorAll('.alert-sensor-chk:checked')) {
        alertSensorTypes.push(checkbox.value);
    }
    const permissions = { device: [], event: [], alert: [], user: [], setting: [] };

    for (const checkbox of document.querySelectorAll('.perm-chk:checked')) {
        permissions[checkbox.dataset.res].push(checkbox.value);
    }

    const payload = {
        name: document.getElementById('funcName').value,
        remark: document.getElementById('funcRemark').value,
        condition: {
            view_all_devices: document.getElementById('chkViewAll').checked,
            allowed_device_types: allowedTypes,
            ocr: document.getElementById('chkOcr').checked,
            receive_all_alerts: document.getElementById('chkAlertAll').checked,
            alert_device_types: alertDeviceTypes,
            alert_sensor_types: alertSensorTypes,
            permissions: permissions,
        }
    };

    if (!payload.name) {
        alert('権限名を入力してください。');
        return;
    }
    const url = seq ? `/api/function/${seq}` : '/api/function';
    const method = seq ? 'PUT' : 'POST';
    const response = await apiRequest(url, method, payload);
    if (response.status === 'success') location.reload();
    else alert(response.message || 'エラーが発生しました。');
}

// 条件削除
async function deleteFunc(seq) {
    if (!confirm('この権限を削除しますか？')) return;
    const response = await apiRequest(`/api/function/${seq}`, 'DELETE');
    if (response.status === 'success') location.reload();
    else alert(response.message);
}
