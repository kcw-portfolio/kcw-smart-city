from ..permissions import DynamicPermissionMixin


# 管理者の変更権限確認
class AdminUserMixin(DynamicPermissionMixin):
    resource_name = 'user'

    def _deny_write(self, request):
        return self._deny(request, '管理者権限が必要です。')


# 重複情報確認
def is_duplicate_active(model_cls, exclude_seq=None, include_disabled=False, **filters):
    query_result = model_cls.objects.filter(**filters)

    if not include_disabled:
        query_result = query_result.filter(enabled=True)

    if exclude_seq is not None:
        query_result = query_result.exclude(seq=exclude_seq)

    return query_result.exists()