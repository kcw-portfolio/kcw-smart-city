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
function submitEventForm() {
    const eventForm = document.getElementById('eventCreateForm');

    if (!eventForm.reportValidity()) {
        return;
    }
}