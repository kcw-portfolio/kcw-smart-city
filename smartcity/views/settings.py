import json

from django.shortcuts import render
from django.http import JsonResponse
from django.utils import timezone

from ..models import BasicSetting
from ..permissions import DynamicPermissionMixin
from .devices import check_coordinate


# 基本設定画面
class SettingManagePageView(DynamicPermissionMixin):
    resource_name = 'setting'

    def get(self, request):
        setting = BasicSetting.objects.filter(enabled=True).order_by('-seq').first()
        cond = setting.condition if setting else {}

        if not isinstance(cond, dict):
            cond = {}

        return render(request, 'settings.html', {
            'setting': setting,
            'cond': cond,
        })


# 基本設定更新
class SettingUpdateView(DynamicPermissionMixin):
    resource_name = 'setting'
    method_action_map = {'POST': 'U'}

    def post(self, request):
        try:
            body = json.loads(request.body)
            system_name = body.get('system_name', '').strip()
            raw_lat = body.get('default_lat')
            raw_lng = body.get('default_lng')
            zoom_raw = str(body.get('default_zoom', '')).strip()
            remark = body.get('remark', '').strip()

            if not system_name or len(system_name) > 100:
                raise ValueError('表示名を確認してください。')

            lat_str = '' if raw_lat is None else str(raw_lat).strip()
            lng_str = '' if raw_lng is None else str(raw_lng).strip()

            if bool(lat_str) != bool(lng_str):
                raise ValueError('緯度と経度を入力してください。')

            default_lat = None
            default_lng = None

            if lat_str:
                default_lat = check_coordinate(lat_str, 90)
                default_lng = check_coordinate(lng_str, 180)

            default_zoom = int(zoom_raw)

            if not 1 <= default_zoom <= 19:
                raise ValueError('ズームは1〜19を指定してください。')

            setting = BasicSetting.objects.filter(enabled=True).order_by('-seq').first()

            if not setting:
                setting = BasicSetting(created_by=self.current_user.seq)

            condition = setting.condition or {}

            if not isinstance(condition, dict):
                condition = {}

            condition.update({
                'system_name': system_name,
                'default_lat': default_lat,
                'default_lng': default_lng,
                'default_zoom': default_zoom,
            })

            setting.condition = condition
            setting.remark = remark or None
            setting.updated = timezone.now()
            setting.updated_by = self.current_user.seq
            setting.save()

        except (ValueError, TypeError, AttributeError) as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e),
            }, status=400)

        return JsonResponse({
            'status': 'success',
            'seq': setting.seq,
        })
