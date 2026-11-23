from django.urls import path

from . import views

urlpatterns = [
    path("", views.second_gen, name="second_gen"),
    path("detail/<int:index>/", views.details, name="detail"),
    path("teams/", views.teams, name="teams"),
    path("teams/<int:team_id>/members/add/", views.add_team_member, name="add_team_member"),
    path(
        "teams/<int:team_id>/members/<int:member_id>/remove/",
        views.remove_team_member,
        name="remove_team_member",
    ),
    path("teams/<int:team_id>/delete/", views.delete_team, name="delete_team"),
]
