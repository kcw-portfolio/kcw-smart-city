import math
from ..models import DeviceSensor
from PIL import Image

from ..permissions import DynamicPermissionMixin


# 管理者の変更権限確認
class AdminUserMixin(DynamicPermissionMixin):
    resource_name = 'user'

    def _deny_write(self, request):
        return self._deny(request, '管理者権限が必要です。')


# 重複情報確認
def is_duplicate_active(model_cls, exclude_seq=None, include_disabled=False, **filters):
    query_result = model_cls.objects.filter(**filters)

    if not include_disabled:
        query_result = query_result.filter(enabled=True)

    if exclude_seq is not None:
        query_result = query_result.exclude(seq=exclude_seq)

    return query_result.exists()

# イメージファイルのサイズと形式確認
def check_image(uploaded_file):
    if uploaded_file.size > 5 * 1024 * 1024:
        raise ValueError('イメージは5MB以下にしてください。')
    with Image.open(uploaded_file) as image:
        image_format = image.format
        image.verify()
    uploaded_file.seek(0)
    if image_format not in ('JPEG', 'PNG', 'GIF', 'WEBP'):
        raise ValueError('イメージ形式が正しくありません。')
    return {'JPEG': '.jpg', 'PNG': '.png', 'GIF': '.gif', 'WEBP': '.webp'}[image_format]


# 警告条件確認
def check_alert_condition(condition, sensor, urgency):
    if urgency not in ('WARNING', 'CRITICAL'):
        raise ValueError('緊急度が正しくありません。')
    if condition.get('op') not in ('>', '>=', '<', '<=', '=='):
        raise ValueError('比較条件が正しくありません。')
    fields = {'TEMP': 'temp', 'SMOKE': 'smoke', 'GAS': 'gas', 'MOTION': 'motion', 'EMERGENCY_BTN': 'button'}
    if not sensor.sensor_type or condition.get('field') != fields.get(sensor.sensor_type):
        raise ValueError('センサー項目が正しくありません。')
    value = float(condition['value'])
    if not math.isfinite(value):
        raise ValueError('閾値が正しくありません。')
    condition.update(sensor_seq=sensor.seq, sensor_name=sensor.name,
                     sensor_type=sensor.sensor_type, device_code=sensor.device_seq.device_code,
                     device_name=sensor.device_seq.name, device_type=sensor.device_seq.device_type,
                     value=value)
    return condition

# 警告受信対象センサーID照会
def get_allowed_alert_sensor_seqs(condition, is_admin=False):
    sensors = DeviceSensor.objects.filter(enabled=True, device_seq__enabled=True)

    if is_admin or condition.get('receive_all_alerts', False):
        return sensors.values_list('seq', flat=True)

    from django.db.models import Q

    alert_device_types = condition.get('alert_device_types', [])
    alert_sensor_types = condition.get('alert_sensor_types', [])
    sensor_filter = Q()

    if alert_device_types:
        sensor_filter |= Q(device_seq__device_type__in=alert_device_types)
    if alert_sensor_types:
        sensor_filter |= Q(sensor_type__in=alert_sensor_types)

    if not alert_device_types and not alert_sensor_types:
        return sensors.none().values_list('seq', flat=True)

    return sensors.filter(sensor_filter).values_list('seq', flat=True)
