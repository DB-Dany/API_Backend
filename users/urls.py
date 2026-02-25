from django.urls import path

from .views import (
    RegisterView,
    LoginView,
    MeView,
    ContactListCreateView,
    ContactDeleteView,
)

urlpatterns = [
    path("register", RegisterView.as_view()),
    path("login", LoginView.as_view()),

    path("me", MeView.as_view()),

    path("contacts", ContactListCreateView.as_view()),
    path("contacts/<int:pk>", ContactDeleteView.as_view()),
]
