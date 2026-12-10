from PIL import Image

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

# イメージファイルのサイズと形式確認
def check_image(uploaded_file):
    if uploaded_file.size > 5 * 1024 * 1024:
        raise ValueError('画像は5MB以下にしてください。')
    with Image.open(uploaded_file) as image:
        image_format = image.format
        image.verify()
    uploaded_file.seek(0)
    if image_format not in ('JPEG', 'PNG', 'GIF', 'WEBP'):
        raise ValueError('イメージ形式が正しくありません。')
    return {'JPEG': '.jpg', 'PNG': '.png', 'GIF': '.gif', 'WEBP': '.webp'}[image_format]
