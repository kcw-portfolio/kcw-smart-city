import json
from collections import deque
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import User

# 受信対象の警告グループ名照会
def get_alert_group_names(condition, is_admin=False):
    if is_admin:
        return ['alerts_all']

    if not isinstance(condition, dict):
        return []
    permissions = condition.get('permissions', {})
    if not isinstance(permissions, dict):
        return []
    if 'R' not in permissions.get('alert', []):
        return []

    if condition.get('receive_all_alerts', False):
        return ['alerts_all']

    alert_device_types = condition.get('alert_device_types', [])
    alert_sensor_types = condition.get('alert_sensor_types', [])

    groups = []
    for device_type in alert_device_types:
        if device_type:
            group_name = f"alerts_dev_{device_type}"
            if group_name not in groups:
                groups.append(group_name)

    for sensor_type in alert_sensor_types:
        if sensor_type:
            group_name = f"alerts_sen_{sensor_type}"
            if group_name not in groups:
                groups.append(group_name)

    return groups


class AlertConsumer(AsyncWebsocketConsumer):
    # 接続
    async def connect(self):
        self.subscribed_groups = []
        self.received_logs = deque(maxlen=256)
        user = self.scope.get('user')
        if not user or not user.is_authenticated:
            await self.close()
            return

        groups = await self.get_allowed_alert_groups(user.seq)
        if not groups:
            await self.close()
            return

        self.subscribed_groups = groups
        for group_name in self.subscribed_groups:
            await self.channel_layer.group_add(group_name, self.channel_name)
        await self.accept()

    # 接続終了
    async def disconnect(self, close_code):
        for group_name in getattr(self, 'subscribed_groups', []):
            await self.channel_layer.group_discard(group_name, self.channel_name)

    # 警告送信
    async def send_alert_message(self, event):
        payload = event['payload']
        groups = await self.get_allowed_alert_groups(self.scope['user'].seq)
        if not groups:
            await self.close()
            return
        if ('alerts_all' not in groups and
                'alerts_dev_' + payload.get('device_type', '') not in groups and
                'alerts_sen_' + payload.get('sensor_type', '') not in groups):
            return
        log_seq = payload.get('log_seq')
        if log_seq is not None:
            if log_seq in self.received_logs:
                return
            self.received_logs.append(log_seq)
        await self.send(text_data=json.dumps(payload, ensure_ascii=False))

    # 権限ある警告グループ照会
    @database_sync_to_async
    def get_allowed_alert_groups(self, user_seq):
        current_user = User.objects.select_related('role_seq__function_seq').filter(seq=user_seq, enabled=True).first()
        if not current_user or not current_user.role_seq or not current_user.role_seq.enabled:
            return []
        role_function = current_user.role_seq.function_seq
        if not role_function or not role_function.enabled:
            return []

        condition = role_function.condition or {}
        return get_alert_group_names(condition, role_function.name == 'ALL')
