import json

from django.shortcuts import render
from ..models import MqttDevice, DeviceSensor, IncidentEvent, AlertLog, BasicSetting
from ..permissions import DynamicPermissionMixin


# ダッシュボード
class DashboardPageView(DynamicPermissionMixin):

    # ダッシュボード情報
    def get(self, request):
        devices_data = self.get_devices_data()
        active_events_data, recent_events = self.get_events_data()
        recent_alerts = self.get_recent_alerts()

        setting = BasicSetting.objects.filter(enabled=True).order_by('-seq').first()
        setting_condition = setting.condition if setting else {}

        if not isinstance(setting_condition, dict):
            setting_condition = {}

        context = {
            'map_setting': setting_condition,
            'devices_json': json.dumps(devices_data, ensure_ascii=False),
            'events_json': json.dumps(active_events_data, ensure_ascii=False),
            'recent_alerts': recent_alerts,
            'recent_events': recent_events,
        }

        return render(request, 'dashboard.html', context)

    # read権限確認
    def can_read(self, resource):
        if self.is_admin:
            return True

        raw_permissions = self.function_condition.get('permissions', {})

        if not isinstance(raw_permissions, dict):
            return False

        allowed_actions = raw_permissions.get(resource, [])

        if not isinstance(allowed_actions, list):
            return False

        return 'R' in allowed_actions

    # 機器確認
    def get_accessible_devices(self):
        devices_list = MqttDevice.objects.filter(enabled=True)

        if not self.is_admin:
            if not self.function_condition.get('view_all_devices', False):
                allowed_types = self.function_condition.get('allowed_device_types', [])

                if not isinstance(allowed_types, list):
                    allowed_types = []

                devices_list = devices_list.filter(device_type__in=allowed_types)

        return devices_list

    # 機器情報
    def get_devices_data(self):
        devices_data = []

        if not self.can_read('device'):
            return devices_data

        devices_list = self.get_accessible_devices().prefetch_related('sensors')

        for device in devices_list:
            sensors_data = []

            # センサー情報
            for sensor in getattr(device, 'sensors').all():
                if not sensor.enabled:
                    continue

                sensors_data.append({
                    'seq': sensor.seq,
                    'name': sensor.name,
                    'value': sensor.value or {},
                })

            devices_data.append({
                'seq': device.seq,
                'name': device.name,
                'latitude': device.latitude,
                'longitude': device.longitude,
                'device_code': device.device_code or '',
                'device_type': device.device_type or '',
                'url': device.url or '',
                'sensors': sensors_data,
            })

        return devices_data

    # 事件情報
    def get_events_data(self):
        events_list = IncidentEvent.objects.filter(enabled=True).order_by('-created')

        if not self.can_read('event'):
            events_list = events_list.none()

        recent_events = events_list[:10]
        active_events_data = []

        for event in events_list.exclude(status='CLOSED'):
            if event.latitude is None or event.longitude is None:
                continue

            active_events_data.append({
                'seq': event.seq,
                'event_type': event.event_type or '',
                'event_number': event.event_number or '',
                'event_title': event.event_title or '',
                'event_content': event.event_content,
                'status': event.status,
                'latitude': event.latitude,
                'longitude': event.longitude,
                'created': event.created.strftime('%Y-%m-%d %H:%M'),
            })

        return active_events_data, recent_events

    # 最新警告
    def get_recent_alerts(self):
        recent_alerts = AlertLog.objects.none()

        if not self.can_read('alert'):
            return recent_alerts

        devices_list = self.get_accessible_devices()

        sensor_list = DeviceSensor.objects.filter(
            enabled=True,
            device_seq__in=devices_list
        )

        sensor_seqs = sensor_list.values_list('seq', flat=True)

        recent_alerts = AlertLog.objects.filter(
            sensor_seq__in=sensor_seqs
        ).order_by('-created')[:10]

        return recent_alerts