from django.shortcuts import redirect
from django.http import JsonResponse
from django.views import View
from django.contrib.auth import logout
from .models import User


# アクセス前の権限確認

# CRUDの権限
METHOD_ACTION_MAP = {
    'GET': 'R',
    'POST': 'C',
    'PUT': 'U',
    'DELETE': 'D',
}


# セッションとDB比較
def get_active_user_and_function(request):
    if not request.user.is_authenticated:
        return None, '', {}, False

    user_seq = request.user.pk

    user = User.objects.select_related('group_seq', 'role_seq__function_seq').filter(
        seq=user_seq,
        enabled=True
    ).first()

    if not user:
        logout(request)
        return None, '', {}, False

    role = None
    func = None
    func_name = ''
    condition = {}

    if user.role_seq and user.role_seq.enabled:
        role = user.role_seq

    if role and role.function_seq and role.function_seq.enabled:
        func = role.function_seq

    if func:
        func_name = func.name
        condition = func.condition or {}

    if not isinstance(condition, dict):
        condition = {}

    is_admin = (func_name == 'ALL')

    return user, func_name, condition, is_admin


# CRUDとOCRのアクセス権限確認
class DynamicPermissionMixin(View):
    resource_name = None
    require_ocr = False
    method_action_map = METHOD_ACTION_MAP

    # リクエストの操作権限確認
    def dispatch(self, request, *args, **kwargs):
        user, func_name, condition, is_admin = get_active_user_and_function(request)

        if not user:
            if request.path.startswith('/api/'):
                return JsonResponse({
                    'status': 'error',
                    'message': 'ログインが必要です。'
                }, status=401)

            return redirect('smartcity:login')

        self.current_user = user
        self.function_condition = condition
        self.is_admin = is_admin

        if is_admin:
            return super().dispatch(request, *args, **kwargs)

        if self.require_ocr and not condition.get('ocr', False):
            return self._deny(request, '身分証OCR機能の権限がありません。')

        if self.resource_name:
            request_method = request.method

            if request_method is None:
                return self._deny(request)

            required_action = self.method_action_map.get(request_method)

            if required_action is None:
                return self._deny(request)

            raw_permissions = condition.get('permissions', {})

            if not isinstance(raw_permissions, dict):
                raw_permissions = {}

            allowed_actions = raw_permissions.get(self.resource_name, [])

            if not isinstance(allowed_actions, list):
                allowed_actions = []

            if required_action not in allowed_actions:
                return self._deny(
                    request,
                    f'権限がありません。({self.resource_name}:{required_action})'
                )

        return super().dispatch(request, *args, **kwargs)

    # 権限なし場合のレスポンス返し
    def _deny(self, request, message='アクセス権限がありません。'):
        if request.path.startswith('/api/'):
            return JsonResponse({
                'status': 'error',
                'message': message
            }, status=403)

        return redirect('smartcity:dashboard')