from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.views import View

from ..models import User, LoginLog


# ログイン
class LoginPageView(View):

    # ログイン画面
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('smartcity:dashboard')

        return render(request, 'login.html')

    # 認証情報確認
    def post(self, request):
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, email=email, password=password)

        if not isinstance(user, User) or not user.enabled:
            return render(request, 'login.html', {
                'error': 'メールアドレスまたはパスワードが正しくありません。',
                'email': email,
            })

        user_ip = request.META.get('REMOTE_ADDR')

        if not user_ip:
            user_ip = None

        # ログイン履歴の記録
        LoginLog.objects.create(
            user_seq=user.seq,
            user_ip=user_ip
        )

        login(request, user)

        return redirect('smartcity:dashboard')


# ログアウト
class LogoutView(View):

    # ログアウト・ログイン画面移動
    def post(self, request):
        logout(request)

        return redirect('smartcity:login')