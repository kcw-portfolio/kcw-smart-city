let eventModalInstance = null;


// 地図中心緯度・経度設定
function setMapCenterPosition() {
    const center = map.getCenter();

    document.getElementById('evLat').value = center.lat.toFixed(6);
    document.getElementById('evLng').value = center.lng.toFixed(6);
}


// 事件登録画面
function openEventModal() {
    const eventModal = document.getElementById('eventCreateModal');

    if (!eventModal) {
        return;
    }

    if (!eventModalInstance) {
        eventModalInstance = new bootstrap.Modal(eventModal);
    }

    eventModalInstance.show();

    const latInput = document.getElementById('evLat');
    const lngInput = document.getElementById('evLng');

    latInput.value = '';
    lngInput.value = '';

    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            function(position) {
                latInput.value = position.coords.latitude.toFixed(6);
                lngInput.value = position.coords.longitude.toFixed(6);
            },
            function(error) {
                setMapCenterPosition();
            },
            {
                enableHighAccuracy: true,
                timeout: 5000
            }
        );

    } else {
        setMapCenterPosition();
    }
}


// 事件登録
async function submitEventForm() {
    const eventForm = document.getElementById('eventCreateForm');

    if (!eventForm.reportValidity()) {
        return;
    }

    const files = document.getElementById('evImages').files;

    if (files.length > 2) {
        alert('現場イメージは最大2枚まで添付できます。');
        return;
    }

    const formData = new FormData();
    formData.append('latitude', document.getElementById('evLat').value);
    formData.append('longitude', document.getElementById('evLng').value);
    formData.append('event_type', document.getElementById('evType').value);
    formData.append('event_title', document.getElementById('evTitle').value.trim());
    formData.append('event_content', document.getElementById('evContent').value.trim());

    for (const file of files) {
        formData.append('images', file);
    }

    try {
        const response = await fetch('/api/event', {
            method: 'POST',
            headers: {'X-CSRFToken': getCsrfToken()},
            body: formData
        });
        const result = await response.json();

        if (result.status === 'success') {
            location.reload();
        } else {
            alert(result.message);
        }
    } catch (error) {
        alert('事件登録に失敗しました。');
    }
}
