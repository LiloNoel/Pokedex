from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import timezone

from .models import Battle, PokemonSpecies, Team, TeamMember


class TeamModelTests(TestCase):
    def setUp(self):
        self.team = Team.objects.create(name="Kanto")

    def test_team_can_be_created_without_an_account(self):
        self.assertEqual(self.team.name, "Kanto")

    def create_pokemon(self, pokedex_id):
        return PokemonSpecies.objects.create(
            pokedex_id=pokedex_id,
            name=f"pokemon-{pokedex_id}",
            height=10,
            weight=100,
            base_experience=50,
        )

    def test_team_can_contain_five_distinct_pokemon_in_distinct_positions(self):
        for position in range(1, 6):
            TeamMember.objects.create(
                team=self.team,
                pokemon=self.create_pokemon(position),
                position=position,
            )

        self.assertTrue(self.team.is_full)

    def test_team_member_position_cannot_exceed_five(self):
        member = TeamMember(
            team=self.team,
            pokemon=self.create_pokemon(1),
            position=6,
        )

        with self.assertRaises(ValidationError):
            member.full_clean()

        with self.assertRaises(IntegrityError):
            TeamMember.objects.create(
                team=self.team,
                pokemon=member.pokemon,
                position=6,
            )

    def test_same_pokemon_cannot_be_added_twice_to_a_team(self):
        pokemon = self.create_pokemon(1)
        TeamMember.objects.create(team=self.team, pokemon=pokemon, position=1)

        with self.assertRaises(IntegrityError):
            TeamMember.objects.create(team=self.team, pokemon=pokemon, position=2)


class TeamViewTests(TestCase):
    def setUp(self):
        self.team = Team.objects.create(name="Kanto")
        self.pokemon = PokemonSpecies.objects.create(
            pokedex_id=1,
            name="bulbasaur",
            height=7,
            weight=69,
            base_experience=64,
        )

    def test_team_page_lists_teams_and_create_form(self):
        response = self.client.get("/dex/teams/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kanto")
        self.assertContains(response, "Créer une équipe")

    def test_can_create_team_without_an_account(self):
        response = self.client.post("/dex/teams/", {"name": "Johto"})

        self.assertRedirects(response, "/dex/teams/")
        self.assertTrue(Team.objects.filter(name="Johto").exists())

    def test_can_add_and_remove_pokemon(self):
        pokemons = [self.pokemon]
        for pokedex_id in (2, 3):
            pokemons.append(
                PokemonSpecies.objects.create(
                    pokedex_id=pokedex_id,
                    name=f"pokemon-{pokedex_id}",
                    height=10,
                    weight=100,
                    base_experience=50,
                )
            )

        for pokemon in pokemons:
            response = self.client.post(
                f"/dex/teams/{self.team.pk}/members/add/",
                {"pokemon": pokemon.pk},
            )
            self.assertRedirects(response, "/dex/teams/")

        member = TeamMember.objects.get(team=self.team, pokemon=pokemons[1])
        response = self.client.post(
            f"/dex/teams/{self.team.pk}/members/{member.pk}/remove/"
        )
        self.assertRedirects(response, "/dex/teams/")
        self.assertFalse(TeamMember.objects.filter(pk=member.pk).exists())
        self.assertEqual(
            list(
                self.team.members.order_by("position").values_list(
                    "position", flat=True
                )
            ),
            [1, 2],
        )

    def test_cannot_add_more_than_five_pokemon(self):
        TeamMember.objects.create(team=self.team, pokemon=self.pokemon, position=1)
        for pokedex_id in range(2, 7):
            pokemon = PokemonSpecies.objects.create(
                pokedex_id=pokedex_id,
                name=f"pokemon-{pokedex_id}",
                height=10,
                weight=100,
                base_experience=50,
            )
            if pokedex_id <= 5:
                TeamMember.objects.create(
                    team=self.team,
                    pokemon=pokemon,
                    position=pokedex_id,
                )

        response = self.client.post(
            f"/dex/teams/{self.team.pk}/members/add/",
            {"pokemon": 6},
            follow=True,
        )

        self.assertEqual(TeamMember.objects.filter(team=self.team).count(), 5)
        self.assertContains(response, "ne peut pas dépasser cinq Pokémon")

    def test_can_delete_team_without_battles(self):
        response = self.client.post(f"/dex/teams/{self.team.pk}/delete/")

        self.assertRedirects(response, "/dex/teams/")
        self.assertFalse(Team.objects.filter(pk=self.team.pk).exists())

    def test_cannot_delete_team_used_in_a_battle(self):
        opponent = Team.objects.create(name="Johto")
        Battle.objects.create(
            team_one=self.team,
            team_two=opponent,
            mode=Battle.Mode.PLAYER_VS_PLAYER,
        )

        response = self.client.post(
            f"/dex/teams/{self.team.pk}/delete/",
            follow=True,
        )

        self.assertTrue(Team.objects.filter(pk=self.team.pk).exists())
        self.assertContains(response, "a participé à un combat")


class BattleModelTests(TestCase):
    def setUp(self):
        self.team_one = Team.objects.create(name="Red")
        self.team_two = Team.objects.create(name="Blue")

    def test_battle_starts_pending_without_a_winner(self):
        battle = Battle.objects.create(
            team_one=self.team_one,
            team_two=self.team_two,
            mode=Battle.Mode.PLAYER_VS_AI,
        )

        self.assertEqual(battle.status, Battle.Status.PENDING)
        self.assertIsNone(battle.winner)

    def test_battle_teams_must_be_different(self):
        with self.assertRaises(IntegrityError):
            Battle.objects.create(
                team_one=self.team_one,
                team_two=self.team_one,
                mode=Battle.Mode.PLAYER_VS_PLAYER,
            )

    def test_finished_battle_requires_a_winner(self):
        with self.assertRaises(IntegrityError):
            Battle.objects.create(
                team_one=self.team_one,
                team_two=self.team_two,
                mode=Battle.Mode.PLAYER_VS_PLAYER,
                status=Battle.Status.FINISHED,
            )

    def test_finished_battle_can_record_its_winner(self):
        battle = Battle.objects.create(
            team_one=self.team_one,
            team_two=self.team_two,
            mode=Battle.Mode.PLAYER_VS_PLAYER,
            status=Battle.Status.FINISHED,
            winner=Battle.Winner.TEAM_TWO,
            finished_at=timezone.now(),
        )

        self.assertEqual(battle.winner, Battle.Winner.TEAM_TWO)
