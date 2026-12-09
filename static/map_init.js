// 機器・事件情報
const devicesData = JSON.parse(
    JSON.parse(document.getElementById('devices-data').textContent)
);

const eventsData = JSON.parse(
    JSON.parse(document.getElementById('events-data').textContent)
);


const mapSetting = JSON.parse(document.getElementById('map-setting-data').textContent);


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


let defaultZoom = Number(mapSetting.default_zoom);

if (!Number.isInteger(defaultZoom) || defaultZoom < 1 || defaultZoom > 19) {
    defaultZoom = 15;
}

const hasCoords = typeof mapSetting.default_lat === 'number' &&
    typeof mapSetting.default_lng === 'number' &&
    Math.abs(mapSetting.default_lat) <= 90 &&
    Math.abs(mapSetting.default_lng) <= 180;

if (hasCoords) {
    defaultLat = mapSetting.default_lat;
    defaultLng = mapSetting.default_lng;
}


// 地図初期化
const map = L.map('map', {
    zoomControl: false
});

map.setView([defaultLat, defaultLng], defaultZoom);

// 現在位置
if (!hasCoords && mapSetting.default_lat === null &&
    mapSetting.default_lng === null && navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(function(position) {
        map.setView([
            position.coords.latitude,
            position.coords.longitude
        ], defaultZoom);
    }, function() {
        //初期位置を維持
    }, {
        timeout: 5000
    });
}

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