// 機器登録・修正画面
async function openDeviceModal(seq = null) {
    const form = document.getElementById('deviceForm');

    form.reset();

    document.getElementById('devSeq').value = '';
    document.getElementById('deviceModalTitle').textContent =
        '機器登録';

    if (seq !== null) {
        try {
            const result = await apiRequest('/api/device/' + seq);

            if (result.status !== 'success') {
                alert(result.message);
                return;
            }

            const device = result.data;

            document.getElementById('deviceModalTitle').textContent =
                '機器修正';

            document.getElementById('devSeq').value = device.seq;
            document.getElementById('devName').value = device.name;
            document.getElementById('devLat').value = device.latitude;
            document.getElementById('devLng').value = device.longitude;
            document.getElementById('devCode').value = device.device_code;
            document.getElementById('devUrl').value = device.url;
            document.getElementById('devRemark').value = device.remark;

            const deviceType = document.getElementById('devType');

            let exists = false;

            for (const option of deviceType.options) {
                if (option.value === device.device_type) {
                    exists = true;
                    break;
                }
            }

            if (!exists && device.device_type) {
                const option = document.createElement('option');

                option.value = device.device_type;
                option.textContent = device.device_type;

                deviceType.appendChild(option);
            }

            deviceType.value = device.device_type;

        } catch (error) {
            alert('機器情報の取得に失敗しました。');
            return;
        }
    }

    const modal = bootstrap.Modal.getOrCreateInstance(
        document.getElementById('deviceModal')
    );

    modal.show();
}


// 機器情報保存
async function saveDevice() {
    const form = document.getElementById('deviceForm');

    if (!form.reportValidity()) {
        return;
    }

    const seq = document.getElementById('devSeq').value;

    const body = {
        name: document.getElementById('devName').value.trim(),
        latitude: Number(document.getElementById('devLat').value),
        longitude: Number(document.getElementById('devLng').value),
        device_type: document.getElementById('devType').value,
        device_code: document.getElementById('devCode').value.trim(),
        url: document.getElementById('devUrl').value.trim(),
        remark: document.getElementById('devRemark').value.trim()
    };

    let url = '/api/device';
    let method = 'POST';

    if (seq) {
        url += '/' + seq;
        method = 'PUT';
    }

    try {
        const result = await apiRequest(url, method, body);

        if (result.status === 'success') {
            location.reload();
        } else {
            alert(result.message);
        }

    } catch (error) {
        alert('機器情報の保存に失敗しました。');
    }
}


// 機器削除
async function deleteSingleDevice(seq) {
    if (!confirm('機器を削除しますか？')) {
        return;
    }

    try {
        const result = await apiRequest(
            '/api/device/' + seq,
            'DELETE'
        );

        if (result.status === 'success') {
            location.reload();
        } else {
            alert(result.message);
        }

    } catch (error) {
        alert('機器の削除に失敗しました。');
    }
}


// チェックボックス全体選択
function toggleAllChecks(master) {
    const checkboxes = document.querySelectorAll('.device-check');

    for (const checkbox of checkboxes) {
        checkbox.checked = master.checked;
    }
}


// 機器一括削除
async function bulkDeleteDevices() {
    const checkboxes = document.querySelectorAll(
        '.device-check:checked'
    );

    const seqs = [];

    for (const checkbox of checkboxes) {
        seqs.push(Number(checkbox.value));
    }

    if (seqs.length === 0) {
        alert('機器を選択してください。');
        return;
    }

    if (!confirm('選択した機器を削除しますか？')) {
        return;
    }

    try {
        const result = await apiRequest(
            '/api/device',
            'DELETE',
            { seqs: seqs }
        );

        if (result.status === 'success') {
            location.reload();
        } else {
            alert(result.message);
        }

    } catch (error) {
        alert('機器の削除に失敗しました。');
    }
}


// センサー登録画面
function openSensorModal(deviceSeq, deviceName) {
    document.getElementById('sensorDeviceSeq').value = deviceSeq;
    document.getElementById('sensorName').value = '';

    document.getElementById('sensorModalTitle').textContent =
        deviceName + ' - センサー登録';

    const modal = bootstrap.Modal.getOrCreateInstance(
        document.getElementById('sensorModal')
    );

    modal.show();
}


// センサー登録
async function saveSensor() {
    const deviceSeq = document.getElementById('sensorDeviceSeq').value;
    const name = document.getElementById('sensorName').value.trim();

    if (!name) {
        alert('センサー名を入力してください。');
        return;
    }

    const body = {
        device_seq: Number(deviceSeq),
        name: name,
        value: {}
    };

    try {
        const result = await apiRequest(
            '/api/sensor',
            'POST',
            body
        );

        if (result.status === 'success') {
            location.reload();
        } else {
            alert(result.message);
        }

    } catch (error) {
        alert('センサーの登録に失敗しました。');
    }
}


// センサー削除
async function deleteSensor(seq) {
    if (!confirm('センサーを削除しますか？')) {
        return;
    }

    try {
        const result = await apiRequest(
            '/api/sensor/' + seq,
            'DELETE'
        );

        if (result.status === 'success') {
            location.reload();
        } else {
            alert(result.message);
        }

    } catch (error) {
        alert('センサーの削除に失敗しました。');
    }
}

// マーカーから機器修正画面を表示
const targetSeq = new URLSearchParams(window.location.search).get('seq');
if (targetSeq && /^[1-9][0-9]*$/.test(targetSeq) && CURRENT_PERMS.device.U) {
    const buttons = document.querySelectorAll('button[onclick]');
    for (const button of buttons) {
        if (button.getAttribute('onclick').trim() === 'openDeviceModal(' + targetSeq + ')') {
            openDeviceModal(targetSeq);
            break;
        }
    }
}
