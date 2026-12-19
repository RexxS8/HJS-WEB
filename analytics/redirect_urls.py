from django.urls import path

from . import redirect_views

app_name = "analytics_go"

urlpatterns = [
    path("product/<int:product_id>/<str:platform>/", redirect_views.redirect_product, name="product"),
    path("store/<str:platform>/", redirect_views.redirect_store, name="store"),
    path("social/<int:post_id>/", redirect_views.redirect_social_post, name="social"),
]
