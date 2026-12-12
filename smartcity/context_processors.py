import json
from .models import BasicSetting
from django.conf import settings
from .permissions import get_active_user_and_function


# 会員権限の情報
def auth_permissions(request):
    user, func_name, condition, is_admin = get_active_user_and_function(request)

    if not user:
        return {
            'script_prefix': (settings.FORCE_SCRIPT_NAME or '').rstrip('/'),
            'current_user': {'is_authenticated': False},
            'perms': {},
            'perms_json': '{}',
        }

    raw_permissions = condition.get('permissions', {})

    if not isinstance(raw_permissions, dict):
        raw_permissions = {}

    # 操作権限確認
    def has_action(resource, action):
        allowed_actions = raw_permissions.get(resource, [])

        if not isinstance(allowed_actions, list):
            allowed_actions = []

        return is_admin or (action in allowed_actions)

    from .consumers import get_alert_group_names

    perms = {
        'can_receive_alert': bool(get_alert_group_names(condition, is_admin)),
        'is_admin': is_admin,
        'view_all_devices': is_admin or bool(condition.get('view_all_devices', False)),
        'allowed_device_types': condition.get('allowed_device_types', []),
        'can_use_ocr': is_admin or bool(condition.get('ocr', False)),
        'device': {},
        'event': {},
        'alert': {},
        'user': {},
        'setting': {},
    }

    # CRUD権限設定
    for resource in ['device', 'event', 'alert', 'user', 'setting']:
        for action in ['C', 'R', 'U', 'D']:
            perms[resource][action] = has_action(resource, action)

    setting = BasicSetting.objects.filter(enabled=True).order_by('-seq').first()
    setting_condition = setting.condition if setting else {}

    if not isinstance(setting_condition, dict):
        setting_condition = {}

    return {
        'system_name': setting_condition.get('system_name') or 'KCW-SMART-CITY',
        'current_user': {
            'is_authenticated': True,
            'seq': user.seq,
            'name': user.name,
            'email': user.email,
            'group': user.group_seq.name if user.group_seq else '',
            'role': user.role_seq.name if user.role_seq else '',
            'function': func_name,
        },
        'perms': perms,
        'perms_json': json.dumps(perms, ensure_ascii=False),
        'script_prefix': (settings.FORCE_SCRIPT_NAME or '').rstrip('/'),
    }