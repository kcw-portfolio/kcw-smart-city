import json
from django.db import transaction, connection
import os
import uuid
from django.http import JsonResponse
from django.http.multipartparser import MultiPartParser
from django.shortcuts import render
from django.utils import timezone

from django.conf import settings
from ..models import IncidentEventFile, IncidentEventFileMap, IncidentEvent
from ..permissions import DynamicPermissionMixin

from .devices import check_coordinate
from .common import check_image

# 事件管理
class EventManagePageView(DynamicPermissionMixin):
    resource_name = 'event'

    # 事件管理画面表示
    def get(self, request):
        events = IncidentEvent.objects.filter(enabled=True).order_by('-seq')
        return render(request, 'events.html', {'events': events})


class EventListCreateDeleteView(DynamicPermissionMixin):
    resource_name = 'event'

    # 事件一覧取得
    def get(self, request):
        events = IncidentEvent.objects.filter(enabled=True).order_by('-seq')
        data = []
        for event in events:
            data.append({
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
        return JsonResponse({'status': 'success', 'data': data}, status=200)

    # 事件情報登録
    def post(self, request):
        saved_paths = []
        try:
            with transaction.atomic():
                if request.content_type and 'multipart/form-data' in request.content_type:
                    data = request.POST
                    uploaded_files = request.FILES.getlist('images')
                else:
                    data = json.loads(request.body.decode('utf-8'))
                    uploaded_files = []

                if len(uploaded_files) > 2:
                    return JsonResponse({'status': 'error', 'message': '現場イメージは最大2枚まで添付できます。'}, status=400)

                event_type = str(data.get('event_type', '')).strip()
                event_title = str(data.get('event_title', '')).strip()
                event_content = str(data.get('event_content', '')).strip()
                lat_raw = str(data.get('latitude', '')).strip()
                lng_raw = str(data.get('longitude', '')).strip()

                if event_type not in ('PATROL', 'FIRE', 'TRAFFIC') or not event_title or len(event_title) > 255 or not event_content:
                    return JsonResponse({'status': 'error', 'message': '件名と内容は必須項目です。'}, status=400)

                if bool(lat_raw) != bool(lng_raw):
                    raise ValueError('緯度と経度は両方入力してください。')
                image_exts = []
                for uploaded_file in uploaded_files:
                    image_exts.append(check_image(uploaded_file))
                user_seq = getattr(self.current_user, 'seq', None)

                prefix = 'EVT'
                group = getattr(self.current_user, 'group_seq', None)
                if group and getattr(group, 'event_condition', None):
                    grp_cond = group.event_condition
                    if isinstance(grp_cond, dict) and grp_cond.get('prefix'):
                        prefix = grp_cond['prefix']

                year_str = timezone.now().strftime('%Y')
                # PostgreSQLで事件番号の採番を直列化
                with connection.cursor() as cursor:
                    cursor.execute('LOCK TABLE incident_event IN SHARE ROW EXCLUSIVE MODE')
                next_num = IncidentEvent.objects.count() + 1
                event_number = f"{prefix}-{year_str}-{next_num:04d}"
                while IncidentEvent.objects.filter(event_number=event_number).exists():
                    next_num += 1
                    event_number = f"{prefix}-{year_str}-{next_num:04d}"

                event = IncidentEvent.objects.create(
                    event_type=event_type,
                    event_number=event_number,
                    event_title=event_title,
                    event_content=event_content,
                    latitude=check_coordinate(lat_raw, 90) if lat_raw else None,
                    longitude=check_coordinate(lng_raw, 180) if lng_raw else None,
                    status='RECEIVED',
                    created_by=user_seq,
                )

                if uploaded_files:
                    save_dir = os.path.join(settings.MEDIA_ROOT, 'events')
                    os.makedirs(save_dir, exist_ok=True)

                    for uploaded_file, extension in zip(uploaded_files, image_exts):
                        saved_name = f"{uuid.uuid4().hex}{extension}"
                        full_path = os.path.join(save_dir, saved_name)

                        saved_paths.append(full_path)
                        with open(full_path, 'wb+') as dest:
                            for chunk in uploaded_file.chunks():
                                dest.write(chunk)

                        rel_url = f"{settings.MEDIA_URL}events/{saved_name}"
                        ev_file = IncidentEventFile.objects.create(
                            saved_name=saved_name,
                            origin_name=uploaded_file.name,
                            saved_position=rel_url,
                            file_type=uploaded_file.content_type or 'image',
                            created_by=user_seq,
                        )
                        IncidentEventFileMap.objects.create(
                            incident_event_seq=event,
                            incident_event_file_seq=ev_file,
                        )

                return JsonResponse({
                    'status': 'success',
                    'seq': event.seq,
                    'event_number': event.event_number,
                }, status=201)
        except Exception:
            for path in saved_paths:
                if os.path.exists(path):
                    os.remove(path)
            return JsonResponse({'status': 'error', 'message': '事件情報の保存に失敗しました。'}, status=400)

    # 事件一括削除
    def delete(self, request):
        try:
            body = json.loads(request.body.decode('utf-8'))
            seq_list = body.get('seq', [])
            if not isinstance(seq_list, list) or not seq_list:
                raise ValueError('削除対象を選択してください。')
            for seq in seq_list:
                if type(seq) is not int or seq <= 0:
                    raise ValueError('事件番号が正しくありません。')
            user_seq = getattr(self.current_user, 'seq', None)

            count = IncidentEvent.objects.filter(seq__in=seq_list, enabled=True).update(
                enabled=False, updated=timezone.now(), updated_by=user_seq
            )
            return JsonResponse({'status': 'success', 'deleted_count': count}, status=200)
        except (ValueError, TypeError, OSError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)


class EventDetailUpdateDeleteView(DynamicPermissionMixin):
    resource_name = 'event'

    # 事件の詳細情報取得
    def get(self, request, seq):
        incident_event = IncidentEvent.objects.filter(seq=seq, enabled=True).first()
        if not incident_event:
            return JsonResponse({'status': 'error', 'message': '対象事件が見つかりません。'}, status=404)

        file_maps = IncidentEventFileMap.objects.select_related('incident_event_file_seq').filter(
            incident_event_seq=incident_event,
            incident_event_file_seq__enabled=True
        )
        attached_files = []
        for file_map in file_maps:
            attached_files.append({
                'seq': file_map.incident_event_file_seq.seq,
                'name': file_map.incident_event_file_seq.origin_name,
                'url': file_map.incident_event_file_seq.saved_position,
            })

        data = {
            'seq': incident_event.seq,
            'event_number': incident_event.event_number or '',
            'event_type': incident_event.event_type or '',
            'event_title': incident_event.event_title or '',
            'event_content': incident_event.event_content,
            'remark': incident_event.remark or '',
            'latitude': incident_event.latitude,
            'longitude': incident_event.longitude,
            'status': incident_event.status,
            'created': incident_event.created.strftime('%Y-%m-%d %H:%M'),
            'files': attached_files,
        }
        return JsonResponse({'status': 'success', 'data': data}, status=200)

    # 事件情報更新
    def put(self, request, seq):
        incident_event = IncidentEvent.objects.filter(seq=seq, enabled=True).first()
        if not incident_event:
            return JsonResponse({'status': 'error', 'message': '対象事件が見つかりません。'}, status=404)

        saved_paths = []
        try:
            with transaction.atomic():
                if request.content_type and 'multipart/form-data' in request.content_type:
                    parser = MultiPartParser(request.META, request, request.upload_handlers)
                    data, files = parser.parse()
                    new_images = files.getlist('images')
                    delete_file_seqs = []
                    for item in data.getlist('delete_file_seqs'):
                        if not (item):
                            continue
                        delete_file_seqs.append(int(item))
                else:
                    data = json.loads(request.body.decode('utf-8'))
                    new_images = []
                    delete_file_seqs = []
                    for item in data.get('delete_file_seqs', []):
                        delete_file_seqs.append(int(item))

                user_seq = getattr(self.current_user, 'seq', None)
                now = timezone.now()

                image_exts = []
                for uploaded_file in new_images:
                    image_exts.append(check_image(uploaded_file))
                incident_event = IncidentEvent.objects.select_for_update().get(seq=incident_event.seq, enabled=True)
                # イメージ個数計算
                active_maps = IncidentEventFileMap.objects.select_related('incident_event_file_seq').filter(
                    incident_event_seq=incident_event,
                    incident_event_file_seq__enabled=True
                )
                remaining_count = active_maps.exclude(incident_event_file_seq__seq__in=delete_file_seqs).count()

                if remaining_count + len(new_images) > 2:
                    return JsonResponse({'status': 'error', 'message': '現場イメージは合計最大2枚まで設定できます。'}, status=400)

                if 'latitude' in data or 'longitude' in data:
                    lat_raw = str(data.get('latitude', '')).strip()
                    lng_raw = str(data.get('longitude', '')).strip()

                    if bool(lat_raw) != bool(lng_raw):
                        return JsonResponse({'status': 'error', 'message': '緯度と経度は入力するか、両方空欄にしてください。'}, status=400)

                    incident_event.latitude = check_coordinate(lat_raw, 90) if lat_raw else None
                    incident_event.longitude = check_coordinate(lng_raw, 180) if lng_raw else None

                # 既存ファイル削除
                if delete_file_seqs:
                    # 削除対象を当該事件の関連ファイルに限定
                    event_file_seqs = active_maps.filter(
                        incident_event_file_seq__seq__in=delete_file_seqs
                    ).values_list('incident_event_file_seq__seq', flat=True)

                    IncidentEventFile.objects.filter(seq__in=event_file_seqs, enabled=True).update(
                        enabled=False, updated=now, updated_by=user_seq
                    )

                # テキスト情報アップデート
                if 'event_type' in data:
                    incident_event.event_type = str(data.get('event_type', '')).strip()
                if 'status' in data:
                    incident_event.status = str(data.get('status', '')).strip()
                if 'event_title' in data:
                    incident_event.event_title = str(data.get('event_title', '')).strip()
                if 'event_content' in data:
                    incident_event.event_content = str(data.get('event_content', '')).strip()
                if 'remark' in data:
                    incident_event.remark = str(data.get('remark', '')).strip()

                if incident_event.event_type not in ('PATROL', 'FIRE', 'TRAFFIC') or not incident_event.event_title or len(incident_event.event_title) > 255 or not incident_event.event_content or incident_event.status not in ('RECEIVED', 'IN_PROGRESS', 'CLOSED'):
                    raise ValueError('事件情報が正しくありません。')
                incident_event.updated = now
                incident_event.updated_by = user_seq
                incident_event.save()

                # 新しいイメージ保存
                if new_images:
                    save_dir = os.path.join(settings.MEDIA_ROOT, 'events')
                    os.makedirs(save_dir, exist_ok=True)

                    for uploaded_file, extension in zip(new_images, image_exts):
                        saved_name = f"{uuid.uuid4().hex}{extension}"
                        full_path = os.path.join(save_dir, saved_name)

                        saved_paths.append(full_path)
                        with open(full_path, 'wb+') as dest:
                            for chunk in uploaded_file.chunks():
                                dest.write(chunk)

                        rel_url = f"{settings.MEDIA_URL}events/{saved_name}"
                        ev_file = IncidentEventFile.objects.create(
                            saved_name=saved_name,
                            origin_name=uploaded_file.name,
                            saved_position=rel_url,
                            file_type=uploaded_file.content_type or 'image',
                            created_by=user_seq,
                        )
                        IncidentEventFileMap.objects.create(
                            incident_event_seq=incident_event,
                            incident_event_file_seq=ev_file,
                        )

                return JsonResponse({'status': 'success', 'seq': incident_event.seq}, status=200)
        except Exception:
            for path in saved_paths:
                if os.path.exists(path):
                    os.remove(path)
            return JsonResponse({'status': 'error', 'message': '事件情報の保存に失敗しました。'}, status=400)

    # 事件削除
    def delete(self, request, seq):
        incident_event = IncidentEvent.objects.filter(seq=seq, enabled=True).first()
        if not incident_event:
            return JsonResponse({'status': 'error', 'message': '対象事件が見つかりません。'}, status=404)

        incident_event.enabled = False
        incident_event.updated = timezone.now()
        incident_event.updated_by = getattr(self.current_user, 'seq', None)
        incident_event.save()
        return JsonResponse({'status': 'success', 'seq': incident_event.seq}, status=200)
