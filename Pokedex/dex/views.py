from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
import requests

from .forms import TeamForm, TeamMemberForm
from .models import Battle, Team, TeamMember

# Create your views here.
def second_gen(request):
    pokemons = []

    url = "https://pokeapi.co/api/v2/pokemon?limit=251"
    response = requests.get(url).json()

    for i in range(1, 252):
        pokemons.append(
            {
                "id": i,
                "name": response["results"][i-1]["name"],
                "sprite": f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/{i}.png"
            }
        )

    return render(request, 'index.html', {"pokemons": pokemons})

def details(request, index):
    url = f"https://pokeapi.co/api/v2/pokemon/{index}"
    response = requests.get(url).json()

    return render(request, "details.html", {"pokemon": response})


def teams(request):
    if request.method == "POST":
        form = TeamForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "L’équipe a été créée.")
        else:
            messages.error(request, "Le nom de l’équipe est invalide.")
        return redirect("teams")

    all_teams = Team.objects.prefetch_related("members__pokemon")
    team_list = [
        {
            "team": team,
            "members": list(team.members.all()),
            "add_form": TeamMemberForm(team),
        }
        for team in all_teams
    ]
    return render(
        request,
        "teams.html",
        {"teams": team_list, "create_form": TeamForm()},
    )


@require_POST
def add_team_member(request, team_id):
    team = get_object_or_404(Team, pk=team_id)
    if team.members.count() >= 5:
        messages.error(request, "Une équipe ne peut pas dépasser cinq Pokémon.")
        return redirect("teams")

    form = TeamMemberForm(team, request.POST)
    if not form.is_valid():
        messages.error(request, "Choisis un Pokémon qui n’est pas déjà dans l’équipe.")
        return redirect("teams")

    occupied_positions = set(team.members.values_list("position", flat=True))
    position = next(
        position for position in range(1, 6) if position not in occupied_positions
    )
    TeamMember.objects.create(
        team=team,
        pokemon=form.cleaned_data["pokemon"],
        position=position,
    )
    messages.success(request, "Le Pokémon a été ajouté à l’équipe.")
    return redirect("teams")


@require_POST
def remove_team_member(request, team_id, member_id):
    team = get_object_or_404(Team, pk=team_id)
    member = get_object_or_404(TeamMember, pk=member_id, team=team)
    removed_position = member.position
    member.delete()

    for following_member in team.members.filter(
        position__gt=removed_position
    ).order_by("position"):
        following_member.position -= 1
        following_member.save(update_fields=["position"])

    messages.success(request, "Le Pokémon a été retiré de l’équipe.")
    return redirect("teams")


@require_POST
def delete_team(request, team_id):
    team = get_object_or_404(Team, pk=team_id)
    if (
        Battle.objects.filter(team_one=team).exists()
        or Battle.objects.filter(team_two=team).exists()
    ):
        messages.error(
            request,
            "Cette équipe ne peut pas être supprimée : elle a participé à un combat.",
        )
    else:
        team.delete()
        messages.success(request, "L’équipe a été supprimée.")
    return redirect("teams")