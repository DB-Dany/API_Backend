from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Contact
from shop.models import Shop

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """
    Регистрация пользователя.
    """
    password = serializers.CharField(write_only=True, min_length=6)
    username = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ("id", "last_name", "first_name", "email", "username", "password", "role")

    def create(self, validated_data):
        password = validated_data.pop("password")

        validated_data["email"] = (validated_data.get("email") or "").lower()

        username = validated_data.get("username") or validated_data["email"]

        user = User(**validated_data)
        user.username = username
        user.set_password(password)
        user.is_active = True
        user.save()

        if user.role == "supplier":
            Shop.objects.get_or_create(user=user, defaults={"name": user.email})

        return user


class UserSerializer(serializers.ModelSerializer):
    """
    Сериализатор профиля пользователя
    """
    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "role")


class ContactSerializer(serializers.ModelSerializer):
    """
    Сериализатор адреса/контакта доставки
    """
    class Meta:
        model = Contact
        fields = (
            "id",
            "last_name", "first_name", "middle_name",
            "email", "phone",
            "city", "street", "house",
            "building", "structure", "apartment",
        )