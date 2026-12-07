from django.urls import path
from . import views


app_name = 'smartcity'

urlpatterns = [
    # ログインとログアウト
    path('login/', views.LoginPageView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),

    # ダッシュボード
    path('', views.DashboardPageView.as_view(), name='dashboard'),
]