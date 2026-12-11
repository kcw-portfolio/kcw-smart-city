from django.urls import path
from . import views


app_name = 'smartcity'

urlpatterns = [
    # ログインとログアウト
    path('login/', views.LoginPageView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),

    # ダッシュボード
    path('', views.DashboardPageView.as_view(), name='dashboard'),

    # 機器管理
    path('devices/', views.DeviceManagePageView.as_view(), name='device_manage'),
    path('api/device', views.DeviceListCreateDeleteView.as_view(), name='api_device_list'),
    path('api/device/<int:seq>', views.DeviceDetailUpdateDeleteView.as_view(), name='api_device_detail'),

    # センサー管理
    path('api/sensor', views.SensorCreateDeleteView.as_view(), name='api_sensor_list'),
    path('api/sensor/<int:seq>', views.SensorDetailUpdateDeleteView.as_view(), name='api_sensor_detail'),

    # ユーザー・権限管理
    path('users/', views.UserManagePageView.as_view(), name='user_manage'),
    path('api/user', views.UserListCreateDeleteView.as_view(), name='api_user_list'),
    path('api/user/<int:seq>', views.UserDetailUpdateDeleteView.as_view(), name='api_user_detail'),
    path('api/group', views.GroupListCreateDeleteView.as_view(), name='api_group_list'),
    path('api/group/<int:seq>', views.GroupDetailUpdateDeleteView.as_view(), name='api_group_detail'),
    path('roles/', views.RoleManagePageView.as_view(), name='role_manage'),
    path('api/role', views.RoleListCreateDeleteView.as_view(), name='api_role_list'),
    path('api/role/<int:seq>', views.RoleDetailUpdateDeleteView.as_view(), name='api_role_detail'),
    path('api/function', views.FunctionListCreateDeleteView.as_view(), name='api_function_list'),
    path('api/function/<int:seq>', views.FunctionDetailUpdateDeleteView.as_view(), name='api_function_detail'),
    
    # 環境設定
    path('settings/', views.SettingManagePageView.as_view(), name='setting_manage'),
    path('api/setting', views.SettingUpdateView.as_view(), name='api_setting'),
    
    # 事件管理
    path('events/', views.EventManagePageView.as_view(), name='event_manage'),
    path('api/event', views.EventListCreateDeleteView.as_view(), name='api_event_list'),
    path('api/event/<int:seq>', views.EventDetailUpdateDeleteView.as_view(), name='api_event_detail'),
    
    # アラート管理
    path('alerts/', views.AlertManagePageView.as_view(), name='alert_manage'),
    path('api/alert', views.AlertRuleListCreateDeleteView.as_view(), name='api_alert_list'),
    path('api/alert/<int:seq>', views.AlertRuleDetailUpdateDeleteView.as_view(), name='api_alert_detail'),
    path('api/alert/broadcast', views.AlertBroadcastInternalView.as_view(), name='api_alert_broadcast'),
]
