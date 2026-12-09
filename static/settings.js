// 緯度・経度入力欄
function toggleCoordInputs() {
    const useGps = document.getElementById('useCurrentLocation').checked;

    document.getElementById('defaultLat').disabled = useGps;
    document.getElementById('defaultLng').disabled = useGps;
}


// 基本設定保存
async function saveBasicSetting() {
    const useGps = document.getElementById('useCurrentLocation').checked;
    const systemNameVal = document.getElementById('setSystemName').value.trim();
    const remarkVal = document.getElementById('setRemark').value.trim();
    let lat = null;
    let lng = null;

    if (!useGps) {
        lat = document.getElementById('defaultLat').value.trim();
        lng = document.getElementById('defaultLng').value.trim();

        if (!lat || !lng) {
            alert('緯度と経度を入力してください。');
            return;
        }
    }

    const payload = {
        system_name: systemNameVal,
        default_lat: lat,
        default_lng: lng,
        default_zoom: document.getElementById('defaultZoom').value,
        remark: remarkVal
    };

    try {
        const response = await apiRequest('/api/setting', 'POST', payload);

        if (response.status === 'success') {
            alert('設定を保存しました。');
            location.reload();
        } else {
            alert(response.message || '保存に失敗しました。');
        }
    } catch (error) {
        alert('設定の保存に失敗しました。');
    }
}
