const deviceMarkers = [];
const eventMarkers = [];


// 機器マーカー表示
function drawDeviceMarkers() {
    for (const device of devicesData) {
        const popup = document.createElement('div');

        const title = document.createElement('a');
        title.href = 'devices/?seq=' + encodeURIComponent(device.seq);
        title.className = 'fw-bold text-decoration-none text-primary';
        title.textContent = '[施設] ' + device.name + ' ';
        const titleIcon = document.createElement('i');
        titleIcon.className = 'bi bi-box-arrow-up-right';
        title.appendChild(titleIcon);

        const detail = document.createElement('small');
        detail.textContent = '種別: ' + device.device_type
            + ' / コード: ' + device.device_code;

        popup.appendChild(title);
        popup.appendChild(document.createElement('br'));
        popup.appendChild(detail);

        if (/^https?:\/\//i.test(device.url || '')) {
            const videoSection = document.createElement('div');
            videoSection.className = 'mt-2';

            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'btn btn-primary btn-sm w-100';
            button.dataset.url = device.url;
            button.textContent = '映像表示';
            button.addEventListener('click', function () {
                togglePopupVideo(button);
            });

            const box = document.createElement('div');
            box.className = 'video-box mt-2 d-none';

            const iframe = document.createElement('iframe');
            iframe.style.cssText = 'width: 100%; height: 145px; border: 0; display: block;';
            iframe.title = '映像';
            iframe.allowFullscreen = true;
            box.appendChild(iframe);
            videoSection.appendChild(button);
            videoSection.appendChild(box);
            popup.appendChild(videoSection);
        }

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

        marker.bindPopup(popup, { maxWidth: 300 });
        marker.on('popupclose', function () {
            const box = popup.querySelector('.video-box');
            if (box && !box.classList.contains('d-none')) {
                togglePopupVideo(box.previousElementSibling);
            }
        });
        deviceLayerGroup.addLayer(marker);

        deviceMarkers.push({
            seq: device.seq,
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

        const title = document.createElement('a');
        title.href = 'events/?seq=' + encodeURIComponent(event.seq);
        title.className = 'fw-bold text-decoration-none text-danger';
        title.textContent = '[事件] ' + eventTitle + ' ';
        const titleIcon = document.createElement('i');
        titleIcon.className = 'bi bi-box-arrow-up-right';
        title.appendChild(titleIcon);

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

// 映像表示
function togglePopupVideo(btn) {
    const box = btn.nextElementSibling;
    const iframe = box.querySelector('iframe');

    if (box.classList.contains('d-none')) {
        iframe.src = btn.dataset.url;
        box.classList.remove('d-none');
        btn.textContent = '映像を閉じる';
    } else {
        iframe.removeAttribute('src');
        box.classList.add('d-none');
        btn.textContent = '映像表示';
    }
}
