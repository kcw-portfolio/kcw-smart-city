import json
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from ..models import OrganizationGroup, User, UserRole

from .common import is_duplicate_active, AdminUserMixin


class UserManagePageView(AdminUserMixin):
    resource_name = 'user'

    # ユーザー管理画面表示
    def get(self, request):
        users = User.objects.select_related('group_seq', 'role_seq').filter(enabled=True).order_by('-seq')
        groups = OrganizationGroup.objects.filter(enabled=True).order_by('seq')
        roles = UserRole.objects.filter(enabled=True).order_by('seq')

        context = {
            'users': users,
            'groups': groups,
            'roles': roles,
        }
        return render(request, 'users.html', context)


class UserListCreateDeleteView(AdminUserMixin):
    resource_name = 'user'

    # ユーザー登録・ユーザー情報登録
    def post(self, request):
        if not self.is_admin:
            return self._deny_write(request)

        try:
            body = json.loads(request.body.decode('utf-8'))
            email = body.get('email', '').strip()
            password = body.get('password', '').strip()
            name = body.get('name', '').strip()

            if not email or not password or not name:
                return JsonResponse({'status': 'error', 'message': '必須項目を入力してください。'}, status=400)

            if is_duplicate_active(User, email=email, include_disabled=True):
                return JsonResponse({'status': 'error', 'message': '既に登録されているメールアドレスです。'}, status=400)

            group_seq = body.get('group_seq') or None
            role_seq = body.get('role_seq') or None

            user = User(
                email=email,
                name=name,
                phone=body.get('phone', '').strip() or None,
                address=body.get('address', '').strip() or None,
                group_seq_id=int(group_seq) if group_seq else None,
                role_seq_id=int(role_seq) if role_seq else None,
                created_by=getattr(self.current_user, 'seq', None),
            )
            user.set_password(password)
            if user.role_seq_id and not UserRole.objects.filter(seq=user.role_seq_id, enabled=True, function_seq__enabled=True).exists():
                raise ValueError('role_seq')
            if user.group_seq_id and not OrganizationGroup.objects.filter(seq=user.group_seq_id, enabled=True).exists():
                raise ValueError('group_seq')
            user.full_clean()
            user.save()

            return JsonResponse({'status': 'success', 'seq': user.seq}, status=201)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)

    # ユーザー多数削除・ユーザー一括削除
    def delete(self, request):
        if not self.is_admin:
            return self._deny_write(request)

        try:
            body = json.loads(request.body.decode('utf-8'))
            seq_list = body.get('seq', [])
            if not isinstance(seq_list, list) or any(type(seq) is not int for seq in seq_list):
                raise ValueError('seq')
            my_seq = getattr(self.current_user, 'seq', None)

            # 自身のアカウント削除不可
            seq_list_result = []
            for item_seq in seq_list:
                if not (item_seq != my_seq):
                    continue
                seq_list_result.append(item_seq)
            seq_list = seq_list_result

            count = User.objects.filter(seq__in=seq_list, enabled=True).update(
                enabled=False, updated=timezone.now(), updated_by=my_seq
            )
            return JsonResponse({'status': 'success', 'deleted_count': count}, status=200)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)


class UserDetailUpdateDeleteView(AdminUserMixin):
    resource_name = 'user'

    # ユーザー詳細・ユーザーの詳細情報
    def get(self, request, seq):
        user = User.objects.filter(seq=seq, enabled=True).first()
        if not user:
            return JsonResponse({'status': 'error', 'message': '対象ユーザーが見つかりません。'}, status=404)

        data = {
            'seq': user.seq,
            'email': user.email,
            'name': user.name,
            'phone': user.phone or '',
            'address': user.address or '',
            'group_seq': getattr(user, 'group_seq_id', '') or '',
            'role_seq': getattr(user, 'role_seq_id', '') or '',
        }
        return JsonResponse({'status': 'success', 'data': data}, status=200)

    # ユーザー情報修正・ユーザー情報更新
    def put(self, request, seq):
        if not self.is_admin:
            return self._deny_write(request)

        user = User.objects.filter(seq=seq, enabled=True).first()
        if not user:
            return JsonResponse({'status': 'error', 'message': '対象ユーザーが見つかりません。'}, status=404)

        try:
            body = json.loads(request.body.decode('utf-8'))
            if 'email' in body:
                email = body['email'].strip()
                if not email:
                    return JsonResponse({'status': 'error', 'message': 'メールアドレスは必須項目です。'}, status=400)
                if is_duplicate_active(User, exclude_seq=seq, email=email, include_disabled=True):
                    return JsonResponse({'status': 'error', 'message': '既に登録されているメールアドレスです。'}, status=400)
                user.email = email

            if 'name' in body:
                user.name = body['name'].strip()
            if 'phone' in body:
                user.phone = body['phone'].strip() or None
            if 'address' in body:
                user.address = body['address'].strip() or None
            if 'group_seq' in body:
                setattr(user, 'group_seq_id', int(body['group_seq']) if body['group_seq'] else None)
            if 'role_seq' in body:
                setattr(user, 'role_seq_id', int(body['role_seq']) if body['role_seq'] else None)
            if body.get('password', '').strip():
                user.set_password(body['password'].strip())

            if user.seq == self.current_user.seq:
                return JsonResponse({'status': 'error', 'message': '自身の情報は変更できません。'}, status=400)
            user.updated = timezone.now()
            user.updated_by = getattr(self.current_user, 'seq', None)
            if user.role_seq_id and not UserRole.objects.filter(seq=user.role_seq_id, enabled=True, function_seq__enabled=True).exists():
                raise ValueError('role_seq')
            if user.group_seq_id and not OrganizationGroup.objects.filter(seq=user.group_seq_id, enabled=True).exists():
                raise ValueError('group_seq')
            user.full_clean()
            user.save()
            return JsonResponse({'status': 'success', 'seq': user.seq}, status=200)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)

    # ユーザー単一削除・ユーザー削除
    def delete(self, request, seq):
        if not self.is_admin:
            return self._deny_write(request)

        if seq == getattr(self.current_user, 'seq', None):
            return JsonResponse({'status': 'error', 'message': 'ログイン中の自身のアカウントは削除できません。'}, status=400)

        user = User.objects.filter(seq=seq, enabled=True).first()
        if not user:
            return JsonResponse({'status': 'error', 'message': '対象ユーザーが見つかりません。'}, status=404)

        user.enabled = False
        user.updated = timezone.now()
        user.updated_by = getattr(self.current_user, 'seq', None)
        user.save()
        return JsonResponse({'status': 'success', 'seq': user.seq}, status=200)


class GroupListCreateDeleteView(AdminUserMixin):
    resource_name = 'user'

    # グループ登録・グループ情報登録
    def post(self, request):
        if not self.is_admin:
            return self._deny_write(request)

        try:
            body = json.loads(request.body.decode('utf-8'))
            name = body.get('name', '').strip()
            if not name:
                return JsonResponse({'status': 'error', 'message': 'グループ名を入力してください。'}, status=400)
            if is_duplicate_active(OrganizationGroup, name=name):
                return JsonResponse({'status': 'error', 'message': '既に登録されているグループ名です。'}, status=400)

            prefix = body.get('event_prefix', '').strip()
            event_cond = {'prefix': prefix, 'format': 'YYYY-NNNN'} if prefix else {}

            group = OrganizationGroup(
                name=name,
                phone=body.get('phone', '').strip() or None,
                address=body.get('address', '').strip() or None,
                event_condition=event_cond,
                remark=body.get('remark', '').strip() or None,
                created_by=getattr(self.current_user, 'seq', None),
            )
            group.full_clean()
            group.save()
            return JsonResponse({'status': 'success', 'seq': group.seq}, status=201)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)


class GroupDetailUpdateDeleteView(AdminUserMixin):
    resource_name = 'user'

    # グループ詳細・グループの詳細情報
    def get(self, request, seq):
        group = OrganizationGroup.objects.filter(seq=seq, enabled=True).first()
        if not group:
            return JsonResponse({'status': 'error', 'message': '対象グループが見つかりません。'}, status=404)

        cond = group.event_condition or {}
        data = {
            'seq': group.seq,
            'name': group.name,
            'phone': group.phone or '',
            'address': group.address or '',
            'event_prefix': cond.get('prefix', ''),
            'remark': group.remark or '',
        }
        return JsonResponse({'status': 'success', 'data': data}, status=200)

    # グループ情報修正・グループ情報更新
    def put(self, request, seq):
        if not self.is_admin:
            return self._deny_write(request)

        group = OrganizationGroup.objects.filter(seq=seq, enabled=True).first()
        if not group:
            return JsonResponse({'status': 'error', 'message': '対象グループが見つかりません。'}, status=404)

        try:
            body = json.loads(request.body.decode('utf-8'))
            if 'name' in body:
                name = body['name'].strip()
                if not name:
                    return JsonResponse({'status': 'error', 'message': 'グループ名を入力してください。'}, status=400)
                if is_duplicate_active(OrganizationGroup, exclude_seq=seq, name=name):
                    return JsonResponse({'status': 'error', 'message': '既に登録されているグループ名です。'}, status=400)
                group.name = name

            if 'phone' in body:
                group.phone = body['phone'].strip() or None
            if 'address' in body:
                group.address = body['address'].strip() or None
            if 'event_prefix' in body:
                prefix = body['event_prefix'].strip()
                setattr(group, 'event_condition', {'prefix': prefix, 'format': 'YYYY-NNNN'} if prefix else {})
            if 'remark' in body:
                group.remark = body['remark'].strip() or None

            group.updated = timezone.now()
            group.full_clean()
            group.updated_by = getattr(self.current_user, 'seq', None)
            group.save()
            return JsonResponse({'status': 'success', 'seq': group.seq}, status=200)
        except (ValueError, TypeError, AttributeError, ValidationError, IntegrityError) as exception:
            return JsonResponse({'status': 'error', 'message': '入力情報を確認してください。'}, status=400)

    # グループ削除
    def delete(self, request, seq):
        if not self.is_admin:
            return self._deny_write(request)

        group = OrganizationGroup.objects.filter(seq=seq, enabled=True).first()
        if not group:
            return JsonResponse({'status': 'error', 'message': '対象グループが見つかりません。'}, status=404)

        if User.objects.filter(group_seq=group, enabled=True).exists():
            return JsonResponse({'status': 'error', 'message': '使用中のグループです。'}, status=400)

        group.enabled = False
        group.updated = timezone.now()
        group.updated_by = getattr(self.current_user, 'seq', None)
        group.save()
        return JsonResponse({'status': 'success', 'seq': group.seq}, status=200)
