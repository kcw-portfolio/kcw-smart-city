const deviceMarkers = [];
const eventMarkers = [];


// 機器マーカー表示
function drawDeviceMarkers() {
    for (const device of devicesData) {
        const popup = document.createElement('div');

        const title = document.createElement('strong');
        title.textContent = '[施設] ' + device.name;

        const detail = document.createElement('small');
        detail.textContent = '種別: ' + device.device_type
            + ' / コード: ' + device.device_code;

        popup.appendChild(title);
        popup.appendChild(document.createElement('br'));
        popup.appendChild(detail);

        const marker = L.circleMarker(
            [device.latitude, device.longitude],
            {
                radius: 9,
                fillColor: '#0284c7',
                color: '#ffffff',
                weight: 2,
                fillOpacity: 0.9
            }
        );

        marker.bindPopup(popup);
        deviceLayerGroup.addLayer(marker);

        deviceMarkers.push({
            name: device.name,
            marker: marker
        });
    }
}


// 事件マーカー表示
function drawEventMarkers() {
    for (const event of eventsData) {
        const popup = document.createElement('div');

        let eventTitle = event.event_title;

        if (!eventTitle) {
            eventTitle = event.event_type;
        }

        let eventNumber = event.event_number;

        if (!eventNumber) {
            eventNumber = '-';
        }

        const title = document.createElement('strong');
        title.className = 'text-danger';
        title.textContent = '[事件] ' + eventTitle;

        const detail = document.createElement('small');
        detail.textContent = '番号: ' + eventNumber
            + ' / 状態: ' + event.status;

        const content = document.createElement('p');
        content.className = 'small mb-0 mt-1';
        content.textContent = event.event_content;

        popup.appendChild(title);
        popup.appendChild(document.createElement('br'));
        popup.appendChild(detail);
        popup.appendChild(content);

        const link = document.createElement('a');
        link.href = '/events/?seq=' + event.seq;
        link.textContent = '詳細';
        popup.appendChild(link);

        const marker = L.circleMarker(
            [event.latitude, event.longitude],
            {
                radius: 10,
                fillColor: '#dc3545',
                color: '#ffffff',
                weight: 2,
                fillOpacity: 0.9
            }
        );

        marker.bindPopup(popup);
        eventLayerGroup.addLayer(marker);

        eventMarkers.push({
            name: eventTitle,
            marker: marker
        });
    }
}


// レイヤー表示
function toggleLayer(type) {
    if (type === 'device') {
        const layerDevice = document.getElementById('layerDevice');

        if (layerDevice.checked) {
            map.addLayer(deviceLayerGroup);
        } else {
            map.removeLayer(deviceLayerGroup);
        }

    } else if (type === 'event') {
        const layerEvent = document.getElementById('layerEvent');

        if (layerEvent.checked) {
            map.addLayer(eventLayerGroup);
        } else {
            map.removeLayer(eventLayerGroup);
        }
    }
}


drawDeviceMarkers();
drawEventMarkers();