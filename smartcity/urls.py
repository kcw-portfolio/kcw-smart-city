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
]