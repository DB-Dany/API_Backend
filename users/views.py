from django.conf import settings
from django.contrib.auth import get_user_model, authenticate
from django.core.mail import send_mail

from rest_framework import generics, permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RegisterSerializer, UserSerializer, ContactSerializer
from .models import Contact

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """
    POST /api/user/register

    Регистрирует пользователя и отправляет письмо о регистрации.
    В dev-режиме (console backend) письмо выводится в консоль.
    """
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def perform_create(self, serializer):
        user = serializer.save()

        send_mail(
            subject="Регистрация в сервисе закупок",
            message="Вы успешно зарегистрировались в сервисе.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,  # в учебном проекте лучше не падать из-за почты
        )


class LoginView(APIView):
    """
    POST /api/user/login
    Тело запроса: {"email": "...", "password": "..."}
    Возвращает токен DRF TokenAuthentication.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        if not email or not password:
            return Response(
                {"error": "email and password required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            u = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {"error": "invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        user = authenticate(request, username=u.username, password=password)

        if not user or not user.is_active:
            return Response(
                {"error": "invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        token, _ = Token.objects.get_or_create(user=user)

        return Response({"token": token.key, "user_id": user.id}, status=status.HTTP_200_OK)


class MeView(generics.RetrieveAPIView):
    """
    GET /api/user/me
    Возвращает данные текущего пользователя.
    """
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ContactListCreateView(generics.ListCreateAPIView):
    """
    Контакты (адреса доставки):

    GET  /api/user/contacts  - список контактов текущего пользователя
    POST /api/user/contacts  - добавление нового контакта
    """
    serializer_class = ContactSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Contact.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ContactDeleteView(generics.DestroyAPIView):
    """
    DELETE /api/user/contacts/<id>
    Удаление контакта текущего пользователя.
    """
    serializer_class = ContactSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Contact.objects.filter(user=self.request.user)