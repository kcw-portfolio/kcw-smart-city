from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

# 共通情報カラム
class BaseAuditModel(models.Model):
    enabled = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(null=True, blank=True)
    created_by = models.IntegerField(null=True, blank=True)
    updated_by = models.IntegerField(null=True, blank=True)
    remark = models.TextField(null=True, blank=True)

    class Meta:
        abstract = True

# 権限により制限される機能テーブル
class RoleFunction(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    condition = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = 'role_function'

# 権限テーブル
class UserRole(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    function_seq = models.ForeignKey(RoleFunction, on_delete=models.SET_NULL, null=True, blank=True, db_column='function_seq')

    class Meta:
        db_table = 'user_role'

# 組織グループ管理テーブル
class OrganizationGroup(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=30, null=True, blank=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    event_condition = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = 'organization_group'

# Django認証
class CustomUserManager(BaseUserManager):

    # 使用者作成
    def create_user(self, email, name, password=None, **extra_fields):
        if not email:
            raise ValueError('メールアドレスは必須です。')
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

# 使用者情報テーブル
class User(AbstractBaseUser, BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    email = models.EmailField(unique=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    password = models.CharField(max_length=255)
    phone = models.CharField(max_length=30, null=True, blank=True)
    name = models.CharField(max_length=100)
    role_seq = models.ForeignKey(UserRole, on_delete=models.SET_NULL, null=True, blank=True, db_column='role_seq')
    group_seq = models.ForeignKey(OrganizationGroup, on_delete=models.SET_NULL, null=True, blank=True, db_column='group_seq')

    # LoginLogテーブルで履歴を管理する
    last_login = None

    # Django認証用
    objects = CustomUserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    # 使用者有効状態確認
    @property
    def is_active(self):
        return self.enabled

    class Meta:
        db_table = 'user'

# 機器管理テーブル（MQTT対象）
class MqttDevice(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    latitude = models.FloatField()
    longitude = models.FloatField()
    device_code = models.CharField(max_length=100, unique=True, null=True, blank=True)
    device_type = models.CharField(max_length=50, null=True, blank=True)
    url = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'mqtt_device'

# 機器構成センサー管理テーブル（MQTT対象）
class DeviceSensor(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    device_seq = models.ForeignKey(MqttDevice, on_delete=models.CASCADE, related_name='sensors', db_column='device_seq')
    value = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = 'device_sensor'

# 事件警告管理テーブル
class EventAlert(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    type = models.CharField(max_length=100)
    sensor_seq = models.ForeignKey(DeviceSensor, on_delete=models.CASCADE, related_name='alerts', db_column='sensor_seq')
    urgency = models.CharField(max_length=50)
    message = models.TextField(null=True, blank=True)
    condition = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = 'event_alert'

# 身分証OCRリクエスト画像・添付ファイル管理テーブル
class IncidentEventFile(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    saved_name = models.CharField(max_length=255)
    origin_name = models.CharField(max_length=255)
    saved_position = models.CharField(max_length=500)
    file_type = models.CharField(max_length=50)

    class Meta:
        db_table = 'incident_event_file'

# OCR APIのレスポンス結果記録テーブル
class IdDetectionResult(models.Model):
    seq = models.AutoField(primary_key=True)
    incident_event_file_seq = models.ForeignKey(IncidentEventFile, on_delete=models.SET_NULL, null=True, blank=True, db_column='incident_event_file_seq')
    type = models.CharField(max_length=50, null=True, blank=True)
    response = models.JSONField(null=True, blank=True)
    result = models.CharField(max_length=20, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(null=True, blank=True)
    created_by = models.IntegerField(null=True, blank=True)
    updated_by = models.IntegerField(null=True, blank=True)
    remark = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'id_detection_result'

# 事件管理テーブル（消防・身分証検知など統合）
class IncidentEvent(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    event_type = models.CharField(max_length=50, null=True, blank=True)
    event_number = models.CharField(max_length=100, null=True, blank=True)
    event_title = models.CharField(max_length=255, null=True, blank=True)
    event_content = models.TextField()
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=20, default='RECEIVED')
    id_detection_result_seq = models.ForeignKey(IdDetectionResult, on_delete=models.SET_NULL, null=True, blank=True, db_column='id_detection_result_seq')
    files = models.ManyToManyField(IncidentEventFile, through='IncidentEventFileMap', related_name='incident_events')

    class Meta:
        db_table = 'incident_event'

# 事件ファイル関連付け中間テーブル（N-N）
class IncidentEventFileMap(models.Model):
    seq = models.AutoField(primary_key=True)
    incident_event_seq = models.ForeignKey(IncidentEvent, on_delete=models.CASCADE, db_column='incident_event_seq')
    incident_event_file_seq = models.ForeignKey(IncidentEventFile, on_delete=models.CASCADE, db_column='incident_event_file_seq')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'incident_event_file_map'
        unique_together = ('incident_event_seq', 'incident_event_file_seq')

# 基本設定テーブル
class BasicSetting(BaseAuditModel):
    seq = models.AutoField(primary_key=True)
    condition = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = 'basic_setting'

# 警告履歴テーブル
class AlertLog(models.Model):
    seq = models.AutoField(primary_key=True)
    type = models.CharField(max_length=100)
    sensor_seq = models.IntegerField()
    urgency = models.CharField(max_length=50)
    message = models.TextField(null=True, blank=True)
    condition = models.JSONField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    created_by = models.IntegerField(null=True, blank=True)
    remark = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'alert_log'

# ログイン履歴テーブル
class LoginLog(models.Model):
    seq = models.AutoField(primary_key=True)
    user_seq = models.IntegerField()
    login_time = models.DateTimeField(auto_now_add=True)
    user_ip = models.CharField(max_length=45, null=True, blank=True)
    remark = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'login_log'