from django.urls import path

from . import views

urlpatterns = [
    path("", views.second_gen, name="second_gen"),
    path("detail/<int:index>/", views.details, name="detail")
]
