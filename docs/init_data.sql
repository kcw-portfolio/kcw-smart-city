BEGIN;

--基本設定
INSERT INTO basic_setting (condition, remark, enabled, created, updated)
VALUES ('{"system_name": "KCW-SMART-CITY", "default_lat": 35.681236, "default_lng": 139.767125, "default_zoom": 15}'::jsonb, '初期設定', true, NOW(), NOW());

--グループ
INSERT INTO organization_group (name, phone, address, event_condition, remark, enabled, created, updated)
VALUES
    ('市役所 管制センター', '03-1111-0001', '東京都千代田区丸の内1', '{"prefix": "CITY", "format": "YYYY-NNNN"}'::jsonb, '管制', true, NOW(), NOW()),
    ('警察署 管制課', '03-1111-0002', '東京都千代田区丸の内2', '{"prefix": "POL", "format": "YYYY-NNNN"}'::jsonb, '管制担当', true, NOW(), NOW()),
    ('消防署 防災課', '03-1111-0003', '東京都千代田区丸の内3', '{"prefix": "FIRE", "format": "YYYY-NNNN"}'::jsonb, '管制担当', true, NOW(), NOW());

--権限
INSERT INTO role_function (name, condition, remark, enabled, created, updated)
VALUES
    ('ALL', '{"view_all_devices": true, "allowed_device_types": [], "receive_all_alerts": true, "alert_device_types": [], "alert_sensor_types": [], "permissions": {"device": ["C","R","U","D"], "event": ["C","R","U","D"], "alert": ["C","R","U","D"], "user": ["C","R","U","D"], "setting": ["C","R","U","D"]}}'::jsonb, 'システム管理者権限', true, NOW(), NOW()),
    ('POLICE_FUNC', '{"view_all_devices": false, "allowed_device_types": ["CCTV", "EMERGENCY_BELL"], "receive_all_alerts": false, "alert_device_types": ["CCTV", "EMERGENCY_BELL"], "alert_sensor_types": ["MOTION", "EMERGENCY_BTN"], "permissions": {"device": ["R"], "event": ["C","R","U"], "alert": ["R"], "user": [], "setting": []}}'::jsonb, '警察管制権限', true, NOW(), NOW()),
    ('FIRE_FUNC', '{"view_all_devices": false, "allowed_device_types": ["SENSOR"], "receive_all_alerts": false, "alert_device_types": ["SENSOR"], "alert_sensor_types": ["TEMP", "SMOKE", "GAS"], "permissions": {"device": ["R"], "event": ["C","R","U"], "alert": ["C","R","U"], "user": [], "setting": []}}'::jsonb, '消防防災権限（環境火災センサー・温度煙ガスアラート受信）', true, NOW(), NOW());

--役割
INSERT INTO user_role (name, function_seq, remark, enabled, created, updated)
VALUES
    ('統合管理者', (SELECT seq FROM role_function WHERE name = 'ALL' LIMIT 1), '全部可能', true, NOW(), NOW()),
    ('警察管制官', (SELECT seq FROM role_function WHERE name = 'POLICE_FUNC' LIMIT 1), '警察管制担当', true, NOW(), NOW()),
    ('消防管制官', (SELECT seq FROM role_function WHERE name = 'FIRE_FUNC' LIMIT 1), '消防管制担当', true, NOW(), NOW());

--機器
INSERT INTO mqtt_device (name, latitude, longitude, device_code, device_type, url, remark, enabled, created, updated)
VALUES
    ('東京駅丸の内北口 CCTV-01', 35.682500, 139.766200, 'DEV_CCTV_01', 'CCTV', 'https://www.youtube.com/embed/dfVK7ld38Ys?si=Gz7YhcMvMRRYnzCS', '北口監視カメラ', true, NOW(), NOW()),
    ('丸の内火災環境センサー', 35.683800, 139.766800, 'DEV_FIRE_01', 'SENSOR', NULL, '温度・煙センサー', true, NOW(), NOW()),
    ('東京駅非常通報装置-01', 35.680500, 139.769500, 'DEV_BELL_01', 'EMERGENCY_BELL', NULL, '北口非常通報装置', true, NOW(), NOW());

--センサー
INSERT INTO device_sensor (device_seq, name, sensor_type, value, remark, enabled, created, updated)
VALUES
    ((SELECT seq FROM mqtt_device WHERE device_code = 'DEV_FIRE_01' LIMIT 1), '1階温度センサー', 'TEMP', '{"temp": 24.5}'::jsonb, '通常室温20〜28度', true, NOW(), NOW()),
    ((SELECT seq FROM mqtt_device WHERE device_code = 'DEV_FIRE_01' LIMIT 1), '1階煙感知器', 'SMOKE', '{"smoke": 0}'::jsonb, '煙濃度検知', true, NOW(), NOW()),
    ((SELECT seq FROM mqtt_device WHERE device_code = 'DEV_CCTV_01' LIMIT 1), '北口侵入検知センサー', 'MOTION', '{"motion": 0}'::jsonb, '夜間立入検知', true, NOW(), NOW()),
    ((SELECT seq FROM mqtt_device WHERE device_code = 'DEV_BELL_01' LIMIT 1), '非常通報押しボタン', 'EMERGENCY_BTN', '{"button": 0}'::jsonb, '押下時緊急通報警報', true, NOW(), NOW());

--アラートルール
INSERT INTO event_alert (sensor_seq, type, urgency, message, condition, enabled, created, updated)
VALUES
    (
        (SELECT seq FROM device_sensor WHERE name = '1階温度センサー' LIMIT 1),
        '高温検知',
        'CRITICAL',
        '異常高温(50℃)を検知、直ちに確認してください。',
        jsonb_build_object(
            'sensor_seq', (SELECT seq FROM device_sensor WHERE name = '1階温度センサー' LIMIT 1),
            'device_code', 'DEV_FIRE_01',
            'device_name', '丸の内火災環境センサー',
            'device_type', 'SENSOR',
            'sensor_name', '1階温度センサー',
            'sensor_type', 'TEMP',
            'field', 'temp',
            'op', '>',
            'value', 50
        ),
        true, NOW(), NOW()
    ),
    (
        (SELECT seq FROM device_sensor WHERE name = '北口侵入検知センサー' LIMIT 1),
        '侵入検知',
        'WARNING',
        '不審物を検知しました。',
        jsonb_build_object(
            'sensor_seq', (SELECT seq FROM device_sensor WHERE name = '北口侵入検知センサー' LIMIT 1),
            'device_code', 'DEV_CCTV_01',
            'device_name', '東京駅丸の内北口 CCTV-01',
            'device_type', 'CCTV',
            'sensor_name', '北口侵入検知センサー',
            'sensor_type', 'MOTION',
            'field', 'motion',
            'op', '>=',
            'value', 1
        ),
        true, NOW(), NOW()
    ),
    (
        (SELECT seq FROM device_sensor WHERE name = '非常通報押しボタン' LIMIT 1),
        '非常通報ボタン検知',
        'CRITICAL',
        '非常通報ボタンの押し感知、確認してください。',
        jsonb_build_object(
            'sensor_seq', (SELECT seq FROM device_sensor WHERE name = '非常通報押しボタン' LIMIT 1),
            'device_code', 'DEV_BELL_01',
            'device_name', '東京駅非常通報装置-01',
            'device_type', 'EMERGENCY_BELL',
            'sensor_name', '非常通報押しボタン',
            'sensor_type', 'EMERGENCY_BTN',
            'field', 'button',
            'op', '==',
            'value', 1
        ),
        true, NOW(), NOW()
    );

--事件
INSERT INTO incident_event (event_type, event_number, event_title, event_content, latitude, longitude, status, remark, enabled, created, updated)
VALUES
    (
        'SECURITY',
        'POL-2026-0001',
        '北口放置荷物通報',
        '東京駅丸の内北口付近に不審物が放置されている。',
        35.682200,
        139.766500,
        'RECEIVED',
        '警察官確認中',
        true, NOW(), NOW()
    ),
    (
        'TRAFFIC',
        'CITY-2026-0001',
        '中央口信号機通信異常',
        '交差点の交通信号制御装置に一時的な通信問題が発生。',
        35.680800,
        139.769000,
        'IN_PROGRESS',
        '保守チーム出動中',
        true, NOW(), NOW()
    ),
    (
        'FIRE',
        'FIRE-2026-0001',
        '誤報感知器点検完了',
        '丸の内地下街の煙感知器が作動したが、誤作動と判明しリセット完了。',
        35.683500,
        139.767100,
        'CLOSED',
        '異常なし',
        true, NOW(), NOW()
    );

COMMIT;