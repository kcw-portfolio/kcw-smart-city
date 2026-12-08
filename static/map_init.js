// 機器・事件情報
const devicesData = JSON.parse(
    JSON.parse(document.getElementById('devices-data').textContent)
);

const eventsData = JSON.parse(
    JSON.parse(document.getElementById('events-data').textContent)
);


// 初期中心緯度・経度
let defaultLat = 35.681236;
let defaultLng = 139.767125;

if (devicesData.length > 0) {
    defaultLat = devicesData[0].latitude;
    defaultLng = devicesData[0].longitude;

} else if (eventsData.length > 0) {
    defaultLat = eventsData[0].latitude;
    defaultLng = eventsData[0].longitude;
}


// 地図初期化
const map = L.map('map', {
    zoomControl: false
});

map.setView([defaultLat, defaultLng], 15);

L.control.zoom({
    position: 'bottomright'
}).addTo(map);


//背景地図URL
const tileUrl = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}';

L.tileLayer(tileUrl, {
    attribution: 'Tiles &copy; Esri',
    maxZoom: 19
}).addTo(map);


// 管制レイヤー
const deviceLayerGroup = L.layerGroup().addTo(map);
const eventLayerGroup = L.layerGroup().addTo(map);