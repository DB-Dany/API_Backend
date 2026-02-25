from django.urls import path
from .views import (
    BasketView,
    BasketItemDeleteView,
    OrderConfirmView,
    OrderListView,
    OrderDetailView,
    SupplierOrdersView,
    OrderStatusUpdateView,
)

urlpatterns = [
    path("basket/", BasketView.as_view()),
    path("basket/items/<int:item_id>/", BasketItemDeleteView.as_view()),

    path("confirm/", OrderConfirmView.as_view()),

    path("", OrderListView.as_view()),
    path("<int:pk>/", OrderDetailView.as_view()),

    path("supplier/", SupplierOrdersView.as_view()),

    path("<int:order_id>/status/", OrderStatusUpdateView.as_view()),
]