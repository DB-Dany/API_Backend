from django.urls import path
from .views import ProductListView, ProductDetailView, ShopStateView, ShopUpdateView

urlpatterns = [
    path("products/", ProductListView.as_view()),
    path("products/<int:pk>/", ProductDetailView.as_view()),
    path("state/", ShopStateView.as_view()),
    path("update/", ShopUpdateView.as_view()),
]