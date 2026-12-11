import json
import math
import urllib.request
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.conf import settings
from smartcity.models import MqttDevice, DeviceSensor, EventAlert, AlertLog

def compare_value(value, threshold, op):
    if op == '>':
        return value > threshold
    if op == '>=':
        return value >= threshold
    if op == '<':
        return value < threshold
    if op == '<=':
        return value <= threshold
    if op == '==':
        return value == threshold
    return False


class Command(BaseCommand):
    help = 'シミュレーション'

    def add_arguments(self, parser):
        parser.add_argument('--device', type=str, required=True, help='対象機器コード')
        parser.add_argument('--field', type=str, default='temp', help='センサー項目名')
        parser.add_argument('--value', type=float, required=True, help='シミュレーション値')

    # 警告シミュレーション実行
    def handle(self, *args, **options):
        device_code = options['device']
        field = options['field']
        value = options['value']

        if not math.isfinite(value):
            raise CommandError('センサー値は有限の数値を指定してください。')

        device = MqttDevice.objects.filter(device_code=device_code, enabled=True).first()
        if not device:
            raise CommandError(f'機器コード [{device_code}] が見つかりません。')

        sensors = DeviceSensor.objects.filter(device_seq=device, enabled=True)
        if not sensors.exists():
            raise CommandError(f'機器 [{device.name}] に紐づくセンサーがありません。')

        fields = {'TEMP': 'temp', 'SMOKE': 'smoke', 'GAS': 'gas', 'MOTION': 'motion', 'EMERGENCY_BTN': 'button'}
        triggered_count = 0
        updated_count = 0

        for sensor in sensors:
            current_value = dict(sensor.value) if isinstance(sensor.value, dict) else {}
            if fields.get(sensor.sensor_type) != field:
                continue
            current_value[field] = value
            updated_count += 1
            sensor.value = current_value
            sensor.updated = timezone.now()
            sensor.save()

            for rule in EventAlert.objects.filter(enabled=True, sensor_seq=sensor):
                condition = rule.condition or {}
                if condition.get('field') != field:
                    continue

                op = condition.get('op', '>')
                try:
                    threshold = float(condition['value'])
                except (KeyError, TypeError, ValueError):
                    self.stderr.write(f'アラート条件不正: {rule.seq}')
                    continue
                if not math.isfinite(threshold):
                    continue

                if compare_value(value, threshold, op):
                    message = rule.message or f'{device.name} ({sensor.name}) で閾値超過検知: {field}={value} (基準: {threshold})'
                    alert_log = AlertLog.objects.create(
                        sensor_seq=sensor.seq,
                        type=rule.type,
                        urgency=rule.urgency,
                        message=message,
                        condition=condition,
                    )
                    triggered_count += 1
                    self.stdout.write(self.style.WARNING(f'[アラート発報] {message}'))

                    payload = {'log_seq': alert_log.seq}
                    broadcast_url = f"http://{settings.SERVER_HOST}:{settings.SERVER_PORT}/api/alert/broadcast"
                    try:
                        broadcast_request = urllib.request.Request(
                            broadcast_url,
                            data=json.dumps(payload).encode('utf-8'),
                            headers={'Content-Type': 'application/json',
                                     'X-Alert-Token': settings.ALERT_BROADCAST_TOKEN},
                            method='POST',
                        )
                        with urllib.request.urlopen(broadcast_request, timeout=3) as response:
                            response.read()
                        self.stdout.write(self.style.SUCCESS(' -> WebSocket配信リクエスト完了'))
                    except Exception as exception:
                        self.stderr.write(f'WebSocket配信失敗 (サーバー起動確認): {exception}')

        if updated_count == 0:
            raise CommandError(f'センサー項目 [{field}] が見つかりません。')

        if triggered_count == 0:
            self.stdout.write(self.style.SUCCESS(f'値更新完了 ({field}={value})。閾値を超過したルールはありませんでした。'))
