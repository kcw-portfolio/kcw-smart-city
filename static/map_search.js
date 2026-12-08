// 地図検索
function searchMap() {
    const searchInput = document.getElementById('mapSearchInput');
    const keyword = searchInput.value.trim().toLowerCase();

    if (keyword === '') {
        return;
    }

    for (const item of deviceMarkers) {
        if (item.name.toLowerCase().includes(keyword)) {
            const layerDevice = document.getElementById('layerDevice');

            if (layerDevice) {
                layerDevice.checked = true;
                toggleLayer('device');
            }

            map.setView(item.marker.getLatLng(), 17);
            item.marker.openPopup();

            return;
        }
    }

    for (const item of eventMarkers) {
        if (item.name.toLowerCase().includes(keyword)) {
            const layerEvent = document.getElementById('layerEvent');

            if (layerEvent) {
                layerEvent.checked = true;
                toggleLayer('event');
            }

            map.setView(item.marker.getLatLng(), 17);
            item.marker.openPopup();

            return;
        }
    }

    alert('検索結果がありません。');
}


// Enterキーを押す場合
document.getElementById('mapSearchInput').addEventListener(
    'keydown',
    function(event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            searchMap();
        }
    }
);