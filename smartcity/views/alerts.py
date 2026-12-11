import json
import hmac
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from config import settings
from ..models import DeviceSensor, EventAlert, MqttDevice, AlertLog
from ..permissions import DynamicPermissionMixin

from .common import check_alert_condition, is_duplicate_active, get_allowed_alert_sensor_seqs

# アラート管理
class AlertManagePageView(DynamicPermissionMixin):
    resource_name = 'alert'

    # 警告管理画面表示
    def get(self, request):
        allowed_sensor_seqs = get_allowed_alert_sensor_seqs(
            self.function_condition, self.is_admin
        )
        alerts = EventAlert.objects.filter(
            enabled=True, sensor_seq__in=allowed_sensor_seqs
        ).order_by('-seq')
        alert_logs = AlertLog.objects.filter(
            sensor_seq__in=allowed_sensor_seqs
        ).order_by('-created')[:50]
        sensors = DeviceSensor.objects.select_related('device_seq').filter(
            enabled=True,
            device_seq__enabled=True,
            seq__in=allowed_sensor_seqs,
            sensor_type__in=['TEMP', 'SMOKE', 'GAS', 'MOTION', 'EMERGENCY_BTN'],
        )
        return render(request, 'alerts.html', {
            'alerts': alerts,
            'alert_logs': alert_logs,
            'sensors': sensors,
            'devices': MqttDevice.objects.filter(seq__in=sensors.values_list('device_seq', flat=True)).order_by('name'),
        })


class AlertRuleListCreateDeleteView(DynamicPermissionMixin):
    resource_name = 'alert'

    # 警告ルール情報登録
    def post(self, request):
        try:
            body = json.loads(request.body.decode('utf-8'))
            alert_type = body.get('type', '').strip()
            urgency = body.get('urgency', 'WARNING').strip()
            message = body.get('message', '').strip()
            condition = body.get('condition', {})
            if not isinstance(condition, dict):
                return JsonResponse({'status': 'error', 'message': '条件の形式が正しくありません。'}, status=400)

            sensor_seq = body.get('sensor_seq') or condition.get('sensor_seq')
            allowed_sensor_seqs = get_allowed_alert_sensor_seqs(
                self.function_condition, self.is_admin
            )
            sensor = DeviceSensor.objects.filter(
                seq=sensor_seq,
                enabled=True,
                device_seq__enabled=True,
                seq__in=allowed_sensor_seqs,
            ).first()
            if not sensor:
                return JsonResponse({'status': 'error', 'message': '対象センサーが見つかりません。'}, status=400)

            condition = check_alert_condition(condition, sensor, urgency)

            if not alert_type:
                return JsonResponse({'status': 'error', 'message': 'アラート種別は必須です。'}, status=400)
            if is_duplicate_active(EventAlert, type=alert_type, sensor_seq=sensor):
                return JsonResponse({'status': 'error', 'message': '既に登録されているアラート種別です。'}, status=400)

            rule = EventAlert.objects.create(
                sensor_seq=sensor,
                type=alert_type,
                urgency=urgency,
                message=message or None,
                condition=condition,
                created_by=getattr(self.current_user, 'seq', None),
            )
            return JsonResponse({'status': 'success', 'seq': rule.seq}, status=201)
        except Exception as exception:
            return JsonResponse({'status': 'error', 'message': str(exception)}, status=400)

    # 警告ルール一括削除
    def delete(self, request):
        try:
            body = json.loads(request.body.decode('utf-8'))
            seq_list = body.get('seq', [])
            allowed_sensor_seqs = get_allowed_alert_sensor_seqs(
                self.function_condition, self.is_admin
            )
            count = EventAlert.objects.filter(
                seq__in=seq_list, enabled=True, sensor_seq__in=allowed_sensor_seqs
            ).update(
                enabled=False,
                updated=timezone.now(),
                updated_by=getattr(self.current_user, 'seq', None),
            )
            return JsonResponse({'status': 'success', 'deleted_count': count}, status=200)
        except Exception as exception:
            return JsonResponse({'status': 'error', 'message': str(exception)}, status=400)


class AlertRuleDetailUpdateDeleteView(DynamicPermissionMixin):
    resource_name = 'alert'

    # 警告ルールの詳細情報取得
    def get(self, request, seq):
        allowed_sensor_seqs = get_allowed_alert_sensor_seqs(
            self.function_condition, self.is_admin
        )
        rule = EventAlert.objects.filter(
            seq=seq, enabled=True, sensor_seq__in=allowed_sensor_seqs
        ).first()
        if not rule:
            return JsonResponse({'status': 'error', 'message': '対象ルールが見つかりません。'}, status=404)
        return JsonResponse({
            'status': 'success',
            'data': {
                'seq': rule.seq,
                'type': rule.type,
                'urgency': rule.urgency,
                'message': rule.message or '',
                'sensor_seq': rule.sensor_seq_id,
                'condition': rule.condition or {},
            }
        })

    # 警告ルール情報更新
    def put(self, request, seq):
        allowed_sensor_seqs = get_allowed_alert_sensor_seqs(
            self.function_condition, self.is_admin
        )
        rule = EventAlert.objects.filter(
            seq=seq, enabled=True, sensor_seq__in=allowed_sensor_seqs
        ).first()
        if not rule:
            return JsonResponse({'status': 'error', 'message': '対象ルールが見つかりません。'}, status=404)
        try:
            body = json.loads(request.body.decode('utf-8'))
            if 'type' in body:
                alert_type = body['type'].strip()
                if not alert_type:
                    return JsonResponse({'status': 'error', 'message': 'アラート種別は必須です。'}, status=400)
                rule.type = alert_type
            if 'urgency' in body:
                rule.urgency = body['urgency'].strip()
            if 'message' in body:
                rule.message = body['message'].strip()
            if 'condition' in body:
                if not isinstance(body['condition'], dict):
                    return JsonResponse({'status': 'error', 'message': '条件の形式が正しくありません。'}, status=400)

                existing_cond = dict(rule.condition) if isinstance(rule.condition, dict) else {}
                existing_cond.update(body['condition'])

                sensor_seq = body.get('sensor_seq') or existing_cond.get('sensor_seq', rule.sensor_seq_id)
                allowed_sensor_seqs = get_allowed_alert_sensor_seqs(
                    self.function_condition, self.is_admin
                )
                sensor = DeviceSensor.objects.filter(
                    seq=sensor_seq,
                    enabled=True,
                    device_seq__enabled=True,
                    seq__in=allowed_sensor_seqs,
                ).first()
                if not sensor:
                    return JsonResponse({'status': 'error', 'message': '対象センサーが見つかりません。'}, status=400)

                rule.sensor_seq = sensor
                existing_cond['sensor_seq'] = sensor.seq
                rule.condition = existing_cond
            elif 'sensor_seq' in body:
                allowed_sensor_seqs = get_allowed_alert_sensor_seqs(
                    self.function_condition, self.is_admin
                )
                sensor = DeviceSensor.objects.filter(
                    seq=body['sensor_seq'],
                    enabled=True,
                    device_seq__enabled=True,
                    seq__in=allowed_sensor_seqs,
                ).first()
                if not sensor:
                    return JsonResponse({'status': 'error', 'message': '対象センサーが見つかりません。'}, status=400)
                rule.sensor_seq = sensor
                existing_cond = dict(rule.condition) if isinstance(rule.condition, dict) else {}
                existing_cond['sensor_seq'] = sensor.seq
                rule.condition = existing_cond
            rule.condition = check_alert_condition(dict(rule.condition or {}), rule.sensor_seq, rule.urgency)
            if is_duplicate_active(EventAlert, exclude_seq=seq, type=rule.type, sensor_seq=rule.sensor_seq):
                raise ValueError('既に登録されているアラート種別です。')
            rule.updated = timezone.now()
            rule.updated_by = getattr(self.current_user, 'seq', None)
            rule.save()
            return JsonResponse({'status': 'success', 'seq': rule.seq})
        except Exception as exception:
            return JsonResponse({'status': 'error', 'message': str(exception)}, status=400)

    # 警告ルール削除
    def delete(self, request, seq):
        allowed_sensor_seqs = get_allowed_alert_sensor_seqs(
            self.function_condition, self.is_admin
        )
        rule = EventAlert.objects.filter(
            seq=seq, enabled=True, sensor_seq__in=allowed_sensor_seqs
        ).first()
        if not rule:
            return JsonResponse({'status': 'error', 'message': '対象ルールが見つかりません。'}, status=404)
        rule.enabled = False
        rule.updated = timezone.now()
        rule.updated_by = getattr(self.current_user, 'seq', None)
        rule.save()
        return JsonResponse({'status': 'success', 'seq': rule.seq})


@method_decorator(csrf_exempt, name='dispatch')
class AlertBroadcastInternalView(View):
    # リクエスト検証・警告
    def post(self, request):
        if request.META.get('REMOTE_ADDR') not in ['127.0.0.1', '::1']:
            return JsonResponse({'status': 'error', 'message': 'Forbidden'}, status=403)
        token = settings.ALERT_BROADCAST_TOKEN
        if not token or not hmac.compare_digest(token.encode('utf-8'), request.headers.get('X-Alert-Token', '').encode('utf-8')):
            return JsonResponse({'status': 'error', 'message': 'Forbidden'}, status=403)
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return JsonResponse({'status': 'error', 'message': 'リクエスト形式が正しくありません。'}, status=400)

        if not isinstance(payload, dict):
            return JsonResponse({'status': 'error', 'message': 'リクエスト形式が正しくありません。'}, status=400)

        log_seq = payload.get('log_seq')
        if type(log_seq) is not int:
            return JsonResponse({'status': 'error', 'message': 'Invalid log_seq'}, status=400)
        alert_log = AlertLog.objects.filter(seq=log_seq).first()
        sensor = DeviceSensor.objects.select_related('device_seq').filter(
            seq=alert_log.sensor_seq if alert_log else None, enabled=True, device_seq__enabled=True
        ).first()
        if not alert_log or not sensor:
            return JsonResponse({'status': 'error', 'message': 'Alert not found'}, status=404)
        device = sensor.device_seq
        payload = {'log_seq': alert_log.seq, 'device_seq': device.seq, 'device_name': device.name,
                   'device_type': device.device_type or '', 'sensor_type': sensor.sensor_type or '',
                   'latitude': device.latitude, 'longitude': device.longitude,
                   'type': alert_log.type, 'urgency': alert_log.urgency, 'message': alert_log.message or '',
                   'created': timezone.localtime(alert_log.created).strftime('%Y-%m-%d %H:%M:%S')}

        channel_layer = get_channel_layer()
        if not channel_layer:
            return JsonResponse({'status': 'error', 'message': 'Channel layer unavailable'}, status=503)
        if channel_layer:
            target_groups = ['alerts_all']
            device_type = payload.get('device_type')
            sensor_type = payload.get('sensor_type')
            if device_type:
                target_groups.append(f"alerts_dev_{device_type}")
            if sensor_type:
                target_groups.append(f"alerts_sen_{sensor_type}")

            for group_name in target_groups:
                async_to_sync(channel_layer.group_send)(
                    group_name,
                    {'type': 'send_alert_message', 'payload': payload}
                )
        return JsonResponse({'status': 'success'})
