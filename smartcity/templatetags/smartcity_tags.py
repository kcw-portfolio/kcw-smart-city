from django import template

register = template.Library()

LABEL_MAP = {
    # センサー
    'TEMP': '温度',
    'SMOKE': '煙・火災',
    'GAS': 'ガス',
    'MOTION': '侵入検知',
    'EMERGENCY_BTN': '非常ボタン検知',
    # 機器
    'CCTV': 'CCTV',
    'SENSOR': '環境・火災',
    'EMERGENCY_BELL': '非常通報装置',
    # 事件
    'PATROL': '職務質問・不審者',
    'FIRE': '火災・救急通報',
    'TRAFFIC': '交通・機器異常',
    # 事件状態
    'RECEIVED': '受付済',
    'IN_PROGRESS': '対応中',
    'CLOSED': '完了',
    # アラート緊急度
    'CRITICAL': '緊急',
    'WARNING': '警告',
    # 権限
    'C': '登録',
    'R': '照会',
    'U': '修正',
    'D': '削除',
}

# 日本語変換
@register.filter(name='jp_label')
def jp_label(value):
    if not value:
        return '' if isinstance(value, (list, tuple)) else '-'
    if isinstance(value, (list, tuple)):
        labels = []
        for item in value:
            labels.append(LABEL_MAP.get(str(item), str(item)))
        return labels
    return LABEL_MAP.get(str(value), str(value))
