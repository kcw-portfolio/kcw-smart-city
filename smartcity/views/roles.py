import json
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from ..models import RoleFunction, UserRole, User

from .common import is_duplicate_active, AdminUserMixin

# 機能権限の入力確認
def check_condition(condition):
    if not isinstance(condition, dict):
        raise ValueError('condition')

    permissions = condition.get('permissions', {})
    if not isinstance(permissions, dict):
        raise ValueError('permissions')

    result = {}
    for resource in ['device', 'event', 'alert', 'user', 'setting']:
        actions = permissions.get(resource, [])
        if not isinstance(actions, list):
            raise ValueError('permissions')
        result[resource] = []
        for action in actions:
            if action not in ['C', 'R', 'U', 'D']:
                raise ValueError('permissions')
            if action not in result[resource]:
                result[resource].append(action)

    allowed_types = condition.get('allowed_device_types', [])
    if not isinstance(allowed_types, list):
        raise ValueError('allowed_device_types')
    for device_type in allowed_types:
        if device_type not in ['CCTV', 'SENSOR', 'EMERGENCY_BELL']:
            raise ValueError('allowed_device_types')

    for key, choices in [
        ('alert_device_types', ['CCTV', 'SENSOR', 'EMERGENCY_BELL']),
        ('alert_sensor_types', ['TEMP', 'SMOKE', 'GAS', 'MOTION', 'EMERGENCY_BTN']),
    ]:
        types = condition.get(key, [])
        if not isinstance(types, list) or any(item not in choices for item in types):
            raise ValueError(key)

    return {
        'receive_all_alerts': condition.get('receive_all_alerts') is True,
        'alert_device_types': condition.get('alert_device_types', []),
        'alert_sensor_types': condition.get('alert_sensor_types', []),
        'permissions': result,
        'allowed_device_types': allowed_types,
        'view_all_devices': condition.get('view_all_devices') is True,
        'ocr': condition.get('ocr') is True,
    }


# 権限役割管理
class RoleManagePageView(AdminUserMixin):
    resource_name = 'user'

    # 役割管理画面表示
    def get(self, request):
        roles = UserRole.objects.select_related('function_seq').filter(enabled=True).order_by('-seq')
        functions = RoleFunction.objects.filter(enabled=True).order_by('-seq')

        device_types = ['CCTV', 'SENSOR', 'EMERGENCY_BELL']

        return render(request, 'roles.html', {
            'roles': roles,
            'functions': functions,
            'device_types': device_types,
            'sensor_types': ['TEMP', 'SMOKE', 'GAS', 'MOTION', 'EMERGENCY_BTN'],
        })


class RoleListCreateDeleteView(AdminUserMixin):
    resource_name = 'user'

    # 役割登録・役割情報登録
    def post(self, request):
        if not self.is_admin:
            return self._deny_write(request)

        try:
            body = json.loads(request.body.decode('utf-8'))
            name = body.get('name', '').strip()
            if not name or len(name) > 100:
                return JsonResponse({'status': 'error', 'message': '役割名を入力してください。'}, status=400)
            if is_duplicate_active(UserRole, name=name):
                return JsonResponse({'status': 'error', 'message': '既に登録されている役割名です。'}, status=400)

            func_seq = body.get('function_seq') or None
            if func_seq and not RoleFunction.objects.filter(seq=func_seq, enabled=True).exists():
                raise ValueError('function_seq')
            role = UserRole.objects.create(
                name=name,
                function_seq_id=int(func_seq) if func_seq else None,
                remark=body.get('remark', '').strip() or None,
                created_by=getattr(self.current_user, 'seq', None),
            )
            return JsonResponse({'status': 'success', 'seq': role.seq}, status=201)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)


class RoleDetailUpdateDeleteView(AdminUserMixin):
    resource_name = 'user'

    # 役割詳細照会
    # 役割の詳細情報
    def get(self, request, seq):
        role = UserRole.objects.filter(seq=seq, enabled=True).first()
        if not role:
            return JsonResponse({'status': 'error', 'message': '対象役割が見つかりません。'}, status=404)

        data = {
            'seq': role.seq,
            'name': role.name,
            'function_seq': getattr(role, 'function_seq_id', '') or '',
            'remark': role.remark or '',
        }
        return JsonResponse({'status': 'success', 'data': data}, status=200)

    # 役割修正・役割情報更新
    def put(self, request, seq):
        if not self.is_admin:
            return self._deny_write(request)

        role = UserRole.objects.filter(seq=seq, enabled=True).first()
        if not role:
            return JsonResponse({'status': 'error', 'message': '対象役割が見つかりません。'}, status=404)

        try:
            body = json.loads(request.body.decode('utf-8'))
            if 'name' in body:
                name = body['name'].strip()
                if not name or len(name) > 100:
                    return JsonResponse({'status': 'error', 'message': '役割名を入力してください。'}, status=400)
                if is_duplicate_active(UserRole, exclude_seq=seq, name=name):
                    return JsonResponse({'status': 'error', 'message': '既に登録されている役割名です。'}, status=400)
                role.name = name

            if 'function_seq' in body:
                setattr(role, 'function_seq_id', int(body['function_seq']) if body['function_seq'] else None)
            if 'remark' in body:
                role.remark = body['remark'].strip() or None

            if User.objects.filter(role_seq=role, enabled=True, seq=self.current_user.seq).exists():
                return JsonResponse({'status': 'error', 'message': '自身の役割は変更できません。'}, status=400)
            if role.function_seq_id and not RoleFunction.objects.filter(seq=role.function_seq_id, enabled=True).exists():
                raise ValueError('function_seq')
            role.updated = timezone.now()
            role.updated_by = getattr(self.current_user, 'seq', None)
            role.save()
            return JsonResponse({'status': 'success', 'seq': role.seq}, status=200)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)

    # 役割削除
    def delete(self, request, seq):
        if not self.is_admin:
            return self._deny_write(request)

        role = UserRole.objects.filter(seq=seq, enabled=True).first()
        if not role:
            return JsonResponse({'status': 'error', 'message': '対象役割が見つかりません。'}, status=404)

        if User.objects.filter(role_seq=role, enabled=True).exists():
            return JsonResponse({'status': 'error', 'message': '使用中の役割です。'}, status=400)

        role.enabled = False
        role.updated = timezone.now()
        role.updated_by = getattr(self.current_user, 'seq', None)
        role.save()
        return JsonResponse({'status': 'success', 'seq': role.seq}, status=200)


class FunctionListCreateDeleteView(AdminUserMixin):
    resource_name = 'user'

    # 権限登録・条件情報登録
    def post(self, request):
        if not self.is_admin:
            return self._deny_write(request)

        try:
            body = json.loads(request.body.decode('utf-8'))
            name = body.get('name', '').strip()
            if not name or len(name) > 100:
                return JsonResponse({'status': 'error', 'message': '条件名を入力してください。'}, status=400)
            if is_duplicate_active(RoleFunction, name=name):
                return JsonResponse({'status': 'error', 'message': '既に登録されている権限名です。'}, status=400)

            if name == 'ALL':
                raise ValueError('ALL')

            condition = check_condition(body.get('condition') or {})
            func = RoleFunction.objects.create(
                name=name,
                condition=condition,
                remark=body.get('remark', '').strip() or None,
                created_by=getattr(self.current_user, 'seq', None),
            )
            return JsonResponse({'status': 'success', 'seq': func.seq}, status=201)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)


class FunctionDetailUpdateDeleteView(AdminUserMixin):
    resource_name = 'user'

    # 権限詳細照会
    # 条件の詳細情報取得
    def get(self, request, seq):
        role_function = RoleFunction.objects.filter(seq=seq, enabled=True).first()
        if not role_function:
            return JsonResponse({'status': 'error', 'message': '対象条件が見つかりません。'}, status=404)

        data = {
            'seq': role_function.seq,
            'name': role_function.name,
            'condition': role_function.condition or {},
            'remark': role_function.remark or '',
        }
        return JsonResponse({'status': 'success', 'data': data}, status=200)

    # 権限修正・条件情報更新
    def put(self, request, seq):
        if not self.is_admin:
            return self._deny_write(request)

        role_function = RoleFunction.objects.filter(seq=seq, enabled=True).first()
        if not role_function:
            return JsonResponse({'status': 'error', 'message': '対象条件が見つかりません。'}, status=404)

        if role_function.name == 'ALL':
            return JsonResponse({'status': 'error', 'message': 'ALLは変更できません。'}, status=400)

        try:
            body = json.loads(request.body.decode('utf-8'))
            if 'name' in body:
                name = body['name'].strip()
                if not name or len(name) > 100:
                    return JsonResponse({'status': 'error', 'message': '条件名を入力してください。'}, status=400)
                if is_duplicate_active(RoleFunction, exclude_seq=seq, name=name):
                    return JsonResponse({'status': 'error', 'message': '既に登録されている権限名です。'}, status=400)
                if name == 'ALL':
                    raise ValueError('ALL')
                role_function.name = name

            if 'condition' in body:
                role_function.condition = check_condition(body['condition'] or {})
            if 'remark' in body:
                role_function.remark = body['remark'].strip() or None

            role_function.updated = timezone.now()
            role_function.updated_by = getattr(self.current_user, 'seq', None)
            role_function.save()
            return JsonResponse({'status': 'success', 'seq': role_function.seq}, status=200)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)

    # 権限削除・条件削除
    def delete(self, request, seq):
        if not self.is_admin:
            return self._deny_write(request)

        role_function = RoleFunction.objects.filter(seq=seq, enabled=True).first()
        if not role_function:
            return JsonResponse({'status': 'error', 'message': '対象条件が見つかりません。'}, status=404)

        if role_function.name == 'ALL':
            return JsonResponse({'status': 'error', 'message': 'システム全体権限(ALL)は削除できません。'}, status=400)

        if UserRole.objects.filter(function_seq=role_function, enabled=True).exists():
            return JsonResponse({'status': 'error', 'message': '使用中の権限です。'}, status=400)

        role_function.enabled = False
        role_function.updated = timezone.now()
        role_function.updated_by = getattr(self.current_user, 'seq', None)
        role_function.save()
        return JsonResponse({'status': 'success', 'seq': role_function.seq}, status=200)
