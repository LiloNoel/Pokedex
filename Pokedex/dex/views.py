from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
import random
import requests

from .forms import BattleForm, TeamForm, TeamMemberForm
from .models import Battle, BattlePokemon, Team, TeamMember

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


def _copy_team_to_battle(battle, team, side):
    BattlePokemon.objects.bulk_create(
        [
            BattlePokemon(
                battle=battle,
                side=side,
                pokemon=member.pokemon,
                position=member.position,
                hp_remaining=member.pokemon.hp_base,
            )
            for member in team.members.select_related("pokemon").order_by("position")
        ]
    )


def battles(request):
    if request.method == "POST":
        form = BattleForm(request.POST)
        if form.is_valid():
            battle = form.save(commit=False)
            battle.status = Battle.Status.IN_PROGRESS
            battle.started_at = timezone.now()
            battle.save()
            _copy_team_to_battle(
                battle,
                battle.team_one,
                Battle.Winner.TEAM_ONE,
            )
            _copy_team_to_battle(
                battle,
                battle.team_two,
                Battle.Winner.TEAM_TWO,
            )
            messages.success(request, "Le combat a commencé !")
            return redirect("battle_detail", battle_id=battle.pk)
    else:
        form = BattleForm()

    return render(
        request,
        "battles.html",
        {
            "form": form,
            "battles": Battle.objects.select_related("team_one", "team_two"),
        },
    )


def battle_detail(request, battle_id):
    battle = get_object_or_404(
        Battle.objects.select_related("team_one", "team_two"),
        pk=battle_id,
    )
    participants = BattlePokemon.objects.filter(battle=battle).select_related(
        "pokemon"
    )
    team_one = list(participants.filter(side=Battle.Winner.TEAM_ONE))
    team_two = list(participants.filter(side=Battle.Winner.TEAM_TWO))
    active_one = next((pokemon for pokemon in team_one if pokemon.hp_remaining), None)
    active_two = next((pokemon for pokemon in team_two if pokemon.hp_remaining), None)
    shown_one = active_one or (team_one[-1] if team_one else None)
    shown_two = active_two or (team_two[-1] if team_two else None)
    return render(
        request,
        "battle_detail.html",
        {
            "battle": battle,
            "team_one": team_one,
            "team_two": team_two,
            "active_one": active_one,
            "active_two": active_two,
            "shown_one": shown_one,
            "shown_two": shown_two,
        },
    )

def _apply_battle_attack(attacker, defender):
    base = max(
        1,
        attacker.pokemon.attack_base // 2 - defender.pokemon.defense_base // 4,
    )
    damage = max(1, int(base * random.uniform(0.85, 1.0)))
    critical = random.random() < 0.1
    if critical:
        damage = int(damage * 1.5)
    defender.hp_remaining = max(0, defender.hp_remaining - damage)
    defender.save(update_fields=["hp_remaining"])
    return damage, critical


def _finish_battle_if_needed(battle, attacking_side, defending_side):
    if not BattlePokemon.objects.filter(
        battle=battle,
        side=defending_side,
        hp_remaining__gt=0,
    ).exists():
        battle.status = Battle.Status.FINISHED
        battle.winner = attacking_side
        battle.finished_at = timezone.now()
        battle.save(update_fields=["status", "winner", "finished_at"])
        return True
    return False


@require_POST
@transaction.atomic
@require_POST
@transaction.atomic
def battle_attack(request, battle_id):
    battle = get_object_or_404(Battle.objects.select_for_update(), pk=battle_id)
    if battle.status != Battle.Status.IN_PROGRESS:
        messages.error(request, "Ce combat n’est pas en cours.")
        return redirect("battle_detail", battle_id=battle.pk)

    attacking_side = battle.current_turn
    defending_side = (
        Battle.Winner.TEAM_TWO
        if attacking_side == Battle.Winner.TEAM_ONE
        else Battle.Winner.TEAM_ONE
    )
    attacker = (
        BattlePokemon.objects.filter(
            battle=battle,
            side=attacking_side,
            hp_remaining__gt=0,
        )
        .select_related("pokemon")
        .first()
    )
    defender = (
        BattlePokemon.objects.filter(
            battle=battle,
            side=defending_side,
            hp_remaining__gt=0,
        )
        .select_related("pokemon")
        .first()
    )
    if attacker is None or defender is None:
        messages.error(request, "Le combat ne contient pas de Pokémon actifs.")
        return redirect("battle_detail", battle_id=battle.pk)

    damage, critical = _apply_battle_attack(attacker, defender)
    critical_text = " Coup critique !" if critical else ""
    messages.info(
        request,
        f"{attacker.pokemon.name.capitalize()} inflige {damage} dégâts "
        f"à {defender.pokemon.name.capitalize()}.{critical_text}",
    )

    finished = _finish_battle_if_needed(battle, attacking_side, defending_side)
    if finished:
        messages.success(request, "Le combat est terminé.")
    elif battle.mode == Battle.Mode.PLAYER_VS_AI:
        ai_attacker = (
            BattlePokemon.objects.filter(
                battle=battle,
                side=Battle.Winner.TEAM_TWO,
                hp_remaining__gt=0,
            )
            .select_related("pokemon")
            .first()
        )
        player_defender = (
            BattlePokemon.objects.filter(
                battle=battle,
                side=Battle.Winner.TEAM_ONE,
                hp_remaining__gt=0,
            )
            .select_related("pokemon")
            .first()
        )
        if ai_attacker is not None and player_defender is not None:
            ai_damage, ai_critical = _apply_battle_attack(ai_attacker, player_defender)
            ai_critical_text = " Coup critique !" if ai_critical else ""
            messages.info(
                request,
                f"{ai_attacker.pokemon.name.capitalize()} riposte et inflige "
                f"{ai_damage} dégâts à {player_defender.pokemon.name.capitalize()}."
                f"{ai_critical_text}",
            )
            if _finish_battle_if_needed(
                battle,
                Battle.Winner.TEAM_TWO,
                Battle.Winner.TEAM_ONE,
            ):
                messages.success(request, "Le combat est terminé.")
            else:
                battle.current_turn = Battle.Winner.TEAM_ONE
                battle.save(update_fields=["current_turn"])
    else:
        battle.current_turn = defending_side
        battle.save(update_fields=["current_turn"])

        response = redirect("battle_detail", battle_id=battle.pk)
        response["Location"] += "#arena"
        return response
   