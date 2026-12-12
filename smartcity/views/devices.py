import json

from django.shortcuts import render
from django.http import JsonResponse
from django.utils import timezone
from django.db import transaction, IntegrityError

from ..models import MqttDevice, DeviceSensor
from ..permissions import DynamicPermissionMixin


# 機器のアクセス権限
def check_device_type(device_type, condition, is_admin):
    if is_admin:
        return True

    if condition.get('view_all_devices', False):
        return True

    allowed_types = condition.get('allowed_device_types', [])

    if not isinstance(allowed_types, list):
        return False

    return device_type in allowed_types


# アクセス可能な機器情報
def get_accessible_devices(condition, is_admin):
    devices = MqttDevice.objects.filter(enabled=True)

    if not is_admin:
        if not condition.get('view_all_devices', False):
            allowed_types = condition.get('allowed_device_types', [])

            if not isinstance(allowed_types, list):
                allowed_types = []

            devices = devices.filter(device_type__in=allowed_types)

    return devices


# 緯度・経度の確認
def check_coordinate(value, limit):
    value = float(value)

    if not -limit <= value <= limit:
        raise ValueError('緯度・経度の値が正しくありません。')

    return value


# 機器情報
def get_device_data(device):
    return {
        'seq': device.seq,
        'name': device.name,
        'latitude': device.latitude,
        'longitude': device.longitude,
        'device_code': device.device_code or '',
        'device_type': device.device_type or '',
        'url': device.url or '',
        'remark': device.remark or '',
    }


# 機器入力確認
def check_device_data(body, seq=None):
    name = body.get('name', '').strip()
    device_code = body.get('device_code', '').strip()
    device_type = body.get('device_type', '').strip()

    if not name:
        raise ValueError('機器名を入力してください。')

    if len(name) > 100:
        raise ValueError('機器名が長すぎます。')

    if len(device_code) > 100:
        raise ValueError('機器コードが長すぎます。')

    if device_type not in ['CCTV', 'SENSOR', 'EMERGENCY_BELL']:
        raise ValueError('機器種別が正しくありません。')

    devices = MqttDevice.objects.filter(
        name=name,
        enabled=True
    )

    if seq is not None:
        devices = devices.exclude(seq=seq)

    if devices.exists():
        raise ValueError('同じ機器名が登録されています。')

    if device_code:
        devices = MqttDevice.objects.filter(
            device_code=device_code
        )

        if seq is not None:
            devices = devices.exclude(seq=seq)

        if devices.exists():
            raise ValueError('同じ機器コードが登録されています。')

    latitude = check_coordinate(body.get('latitude'), 90)
    longitude = check_coordinate(body.get('longitude'), 180)

    return {
        'name': name,
        'latitude': latitude,
        'longitude': longitude,
        'device_code': device_code or None,
        'device_type': device_type or None,
        'url': body.get('url') or None,
        'remark': body.get('remark') or None,
    }


# 機器とセンサーの無効化
def disable_device(device, user_seq):
    updated = timezone.now()

    device.enabled = False
    device.updated = updated
    device.updated_by = user_seq

    device.save(update_fields=[
        'enabled',
        'updated',
        'updated_by',
    ])

    DeviceSensor.objects.filter(
        device_seq=device,
        enabled=True
    ).update(
        enabled=False,
        updated=updated,
        updated_by=user_seq
    )


# 機器管理画面
class DeviceManagePageView(DynamicPermissionMixin):
    resource_name = 'device'

    def get(self, request):
        devices = get_accessible_devices(
            self.function_condition,
            self.is_admin
        ).prefetch_related('sensors').order_by('-seq')

        devices_data = []

        for device in devices:
            sensors = []

            for sensor in device.sensors.all():
                if sensor.enabled:
                    sensors.append(sensor)

            devices_data.append({
                'device': device,
                'sensors': sensors,
            })

        return render(request, 'devices.html', {
            'devices': devices_data,
        })


# 機器照会・登録・一括削除
class DeviceListCreateDeleteView(DynamicPermissionMixin):
    resource_name = 'device'

    # 機器照会
    def get(self, request):
        devices = get_accessible_devices(
            self.function_condition,
            self.is_admin
        ).order_by('-seq')

        devices_data = []

        for device in devices:
            devices_data.append(get_device_data(device))

        return JsonResponse({
            'status': 'success',
            'data': devices_data,
        })

    # 機器登録
    def post(self, request):
        try:
            body = json.loads(request.body)
            data = check_device_data(body)

            if not check_device_type(
                data['device_type'],
                self.function_condition,
                self.is_admin
            ):
                return JsonResponse({
                    'status': 'error',
                    'message': '機器種別の登録権限がありません。',
                }, status=403)

            device = MqttDevice.objects.create(
                **data,
                created_by=self.current_user.seq
            )

        except (ValueError, TypeError, AttributeError) as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e),
            }, status=400)

        except IntegrityError:
            return JsonResponse({
                'status': 'error',
                'message': '機器情報が重複しています。',
            }, status=400)

        return JsonResponse({
            'status': 'success',
            'seq': device.seq,
        })

    # 機器一括削除
    def delete(self, request):
        try:
            body = json.loads(request.body)
            seqs = body.get('seqs', [])

            if not isinstance(seqs, list) or not seqs:
                raise ValueError('機器を選択してください。')

            for seq in seqs:
                if type(seq) is not int or seq <= 0:
                    raise ValueError('機器番号が正しくありません。')

            with transaction.atomic():
                devices = get_accessible_devices(
                    self.function_condition,
                    self.is_admin
                ).select_for_update().filter(seq__in=seqs)

                devices = list(devices)

                if len(devices) != len(set(seqs)):
                    return JsonResponse({
                        'status': 'error',
                        'message': '削除できない機器が含まれています。',
                    }, status=403)

                for device in devices:
                    disable_device(
                        device,
                        self.current_user.seq
                    )

        except (ValueError, TypeError, AttributeError) as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e),
            }, status=400)

        return JsonResponse({
            'status': 'success',
        })


# 機器詳細・修正・削除
class DeviceDetailUpdateDeleteView(DynamicPermissionMixin):
    resource_name = 'device'

    # 対象機器情報
    def get_device(self, seq):
        devices = get_accessible_devices(
            self.function_condition,
            self.is_admin
        )

        return devices.filter(seq=seq).first()

    # 機器詳細
    def get(self, request, seq):
        device = self.get_device(seq)

        if not device:
            return JsonResponse({
                'status': 'error',
                'message': '機器が見つかりません。',
            }, status=404)

        data = get_device_data(device)
        sensors = []

        for sensor in device.sensors.filter(enabled=True):
            sensors.append({
                'seq': sensor.seq,
                'name': sensor.name,
                'value': sensor.value or {},
            })

        data['sensors'] = sensors

        return JsonResponse({
            'status': 'success',
            'data': data,
        })

    # 機器情報修正
    def put(self, request, seq):
        device = self.get_device(seq)

        if not device:
            return JsonResponse({
                'status': 'error',
                'message': '機器が見つかりません。',
            }, status=404)

        try:
            body = json.loads(request.body)

            data = get_device_data(device)
            data.update(body)

            data = check_device_data(data, seq)

            if not check_device_type(
                data['device_type'],
                self.function_condition,
                self.is_admin
            ):
                return JsonResponse({
                    'status': 'error',
                    'message': '機器種別の修正権限がありません。',
                }, status=403)

            device.name = data['name']
            device.latitude = data['latitude']
            device.longitude = data['longitude']
            device.device_code = data['device_code']
            device.device_type = data['device_type']
            device.url = data['url']
            device.remark = data['remark']
            device.updated = timezone.now()
            device.updated_by = self.current_user.seq

            device.save()

        except (ValueError, TypeError, AttributeError) as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e),
            }, status=400)

        except IntegrityError:
            return JsonResponse({
                'status': 'error',
                'message': '機器情報が重複しています。',
            }, status=400)

        return JsonResponse({
            'status': 'success',
        })

    # 機器削除
    def delete(self, request, seq):
        with transaction.atomic():
            devices = get_accessible_devices(
                self.function_condition,
                self.is_admin
            )

            device = devices.select_for_update().filter(
                seq=seq
            ).first()

            if not device:
                return JsonResponse({
                    'status': 'error',
                    'message': '機器が見つかりません。',
                }, status=404)

            disable_device(
                device,
                self.current_user.seq
            )

        return JsonResponse({
            'status': 'success',
        })


# センサー登録
class SensorCreateDeleteView(DynamicPermissionMixin):
    resource_name = 'device'

    def post(self, request):
        try:
            body = json.loads(request.body)

            device_seq = body.get('device_seq')
            name = body.get('name', '').strip()
            value = body.get('value', {})
            sensor_type = body.get('sensor_type', '')
            if sensor_type not in ['TEMP', 'SMOKE', 'GAS', 'MOTION', 'EMERGENCY_BTN']:
                raise ValueError('センサー種別が正しくありません。')

            if not name or len(name) > 100:
                raise ValueError('センサー名を確認してください。')

            if not isinstance(value, dict):
                raise ValueError('センサー情報が正しくありません。')

            with transaction.atomic():
                devices = get_accessible_devices(
                    self.function_condition,
                    self.is_admin
                )

                device = devices.select_for_update().filter(
                    seq=device_seq
                ).first()

                if not device:
                    return JsonResponse({
                        'status': 'error',
                        'message': '機器が見つかりません。',
                    }, status=404)

                sensors = DeviceSensor.objects.filter(
                    device_seq=device,
                    name=name,
                    enabled=True
                )

                if sensors.exists():
                    raise ValueError(
                        '同じセンサー名が登録されています。'
                    )

                sensor = DeviceSensor.objects.create(
                    name=name,
                    device_seq=device,
                    value=value,
                    sensor_type=sensor_type,
                    created_by=self.current_user.seq
                )

        except (ValueError, TypeError, AttributeError) as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e),
            }, status=400)

        return JsonResponse({
            'status': 'success',
            'seq': sensor.seq,
        })


# センサー削除
class SensorDetailUpdateDeleteView(DynamicPermissionMixin):
    resource_name = 'device'

    def delete(self, request, seq):
        devices = get_accessible_devices(
            self.function_condition,
            self.is_admin
        )

        sensor = DeviceSensor.objects.filter(
            seq=seq,
            device_seq__in=devices,
            enabled=True
        ).first()

        if not sensor:
            return JsonResponse({
                'status': 'error',
                'message': 'センサーが見つかりません。',
            }, status=404)

        sensor.enabled = False
        sensor.updated = timezone.now()
        sensor.updated_by = self.current_user.seq

        sensor.save(update_fields=[
            'enabled',
            'updated',
            'updated_by',
        ])

        return JsonResponse({
            'status': 'success',
        })