const ALL_SENSORS = [];
for (const option of document.querySelectorAll('#allSensorsSource option')) {
    ALL_SENSORS.push({
        seq: Number(option.value),
        name: option.dataset.name || '',
        sensor_type: option.dataset.sensorType || 'TEMP',
        device_seq: Number(option.dataset.deviceSeq),
        device_name: option.dataset.deviceName || '',
        device_code: option.dataset.deviceCode || '',
        device_type: option.dataset.deviceType || ''
    });
}

    const SENSOR_TYPE_PRESETS = {
    'TEMP': { typeName: '高温検知', field: 'temp', defaultVal: 50 },
    'SMOKE': { typeName: '煙・火災検知', field: 'smoke', defaultVal: 1 },
    'GAS': { typeName: 'ガス漏れ検知', field: 'gas', defaultVal: 30 },
    'MOTION': { typeName: '侵入検知', field: 'motion', defaultVal: 1 },
    'EMERGENCY_BTN': { typeName: '非常通報ボタン検知', field: 'button', defaultVal: 1 },
};

    let createRuleModal = null;
    let detailRuleModal = null;
    let currentPreset = { typeName: '', field: '' };

    // 警告ルールの登録画面表示
    function openCreateRuleModal() {
        if (!createRuleModal) {
            createRuleModal = new bootstrap.Modal(document.getElementById('createRuleModal'));
        }
        onCreateDeviceChange();
        createRuleModal.show();
    }

    // 選択機器のセンサー目錄更新
    function onCreateDeviceChange() {
        const devSelect = document.getElementById('createDeviceSelect');
        const sensorSelect = document.getElementById('createSensorSelect');
        sensorSelect.innerHTML = '';

        const devSeq = Number(devSelect.value);
        const matchedSensors = [];
        for (const sensor of ALL_SENSORS) {
            if (sensor.device_seq === devSeq) {
                matchedSensors.push(sensor);
            }
        }

        if (matchedSensors.length === 0) {
            sensorSelect.innerHTML = '<option value="">接続済みセンサーなし</option>';
            document.getElementById('dispRuleType').innerText = '-';
            document.getElementById('dispCondField').innerText = '-';
            currentPreset = { typeName: '', field: '' };
            return;
        }

        for (const sensor of matchedSensors) {
            sensorSelect.add(new Option(sensor.name, sensor.seq));
        }
        onCreateSensorChange();
    }

    // 選択センサーの入力項目更新
    function onCreateSensorChange() {
        const sensorSeq = Number(document.getElementById('createSensorSelect').value);
        const sensor = findSensor(sensorSeq);
        if (!sensor) return;

        const sType = sensor.sensor_type || 'TEMP';
        const preset = SENSOR_TYPE_PRESETS[sType] || { typeName: `${sType}異常検知`, field: sType.toLowerCase(), defaultVal: 50 };
        currentPreset = preset;

        document.getElementById('dispRuleType').innerText = preset.typeName;
        document.getElementById('dispCondField').innerText = preset.field;
        document.getElementById('createCondValue').value = preset.defaultVal;
    }

    // 警告ルールの登録リクエスト
    async function submitCreateRule() {
        const sensorSeq = Number(document.getElementById('createSensorSelect').value);
        const sensor = findSensor(sensorSeq);
        if (!sensor) {
            alert('接続済みセンサーを選択してください。');
            return;
        }

        const payload = {
            type: currentPreset.typeName,
            urgency: document.getElementById('createRuleUrgency').value,
            message: document.getElementById('createRuleMsg').value.trim(),
            condition: {
                sensor_seq: sensor.seq,
                device_code: sensor.device_code,
                device_name: sensor.device_name,
                device_type: sensor.device_type,
                sensor_name: sensor.name,
                sensor_type: sensor.sensor_type,
                field: currentPreset.field,
                op: document.getElementById('createCondOp').value,
                value: parseFloat(document.getElementById('createCondValue').value),
            }
        };
        const response = await apiRequest('/api/alert', 'POST', payload);
        if (response.status === 'success') {
            location.reload();
        } else {
            alert(response.message || '登録に失敗しました。');
        }
    }

    // 警告ルールの詳細画面表示
    async function openDetailRuleModal(seq) {
        const response = await apiRequest(`/api/alert/${seq}`, 'GET');
        if (response.status !== 'success') return;
        const alertRule = response.data;
        const cond = alertRule.condition || {};

        document.getElementById('detailRuleSeq').value = alertRule.seq;
        document.getElementById('detailDeviceName').innerText = cond.device_name || '-';
        document.getElementById('detailSensorName').innerText = cond.sensor_name || '-';
        document.getElementById('detailDispType').innerText = alertRule.type || '-';
        document.getElementById('detailDispField').innerText = cond.field || '-';

        document.getElementById('detailRuleUrgency').value = alertRule.urgency;
        document.getElementById('detailCondOp').value = cond.op || '>';
        document.getElementById('detailCondValue').value = cond.value == null ? 0 : cond.value;
        document.getElementById('detailRuleMsg').value = alertRule.message || '';

        if (!detailRuleModal) {
            detailRuleModal = new bootstrap.Modal(document.getElementById('detailRuleModal'));
        }
        detailRuleModal.show();
    }

    // 警告ルールの更新リクエスト
    async function submitUpdateRule() {
        const seq = document.getElementById('detailRuleSeq').value;
        const payload = {
            urgency: document.getElementById('detailRuleUrgency').value,
            message: document.getElementById('detailRuleMsg').value.trim(),
            condition: {
                op: document.getElementById('detailCondOp').value,
                value: parseFloat(document.getElementById('detailCondValue').value),
            }
        };
        const response = await apiRequest(`/api/alert/${seq}`, 'PUT', payload);
        if (response.status === 'success') {
            location.reload();
        } else {
            alert(response.message || '更新に失敗しました。');
        }
    }

    // 警告ルールの一括選択
    function toggleAllRules(master) {
        for (const checkbox of document.querySelectorAll('.rule-checkbox')) {
            checkbox.checked = master.checked;
        }
    }

    // 指定された警告ルール削除
    async function deleteSingleRule(seq) {
        if (!confirm('このアラートルールを削除しますか？')) return;
        const response = await apiRequest(`/api/alert/${seq}`, 'DELETE');
        if (response.status === 'success') location.reload();
    }

    // 選択された警告ルール一括削除
    async function deleteSelectedRules() {
        const seqList = [];
        for (const checkbox of document.querySelectorAll('.rule-checkbox:checked')) {
            seqList.push(Number(checkbox.value));
        }
        if (seqList.length === 0) return alert('削除する項目を選択してください。');
        if (!confirm(`選択した ${seqList.length} 件を削除しますか？`)) return;
        const response = await apiRequest('/api/alert', 'DELETE', { seq: seqList });
        if (response.status === 'success') location.reload();
    }

// 指定されたIDのセンサー情報検索
function findSensor(sensorSeq) {
    for (const sensor of ALL_SENSORS) {
        if (sensor.seq === sensorSeq) {
            return sensor;
        }
    }
    return undefined;
}
