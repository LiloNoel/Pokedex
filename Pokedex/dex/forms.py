from django import forms
from django.db.models import Count

from .models import Battle, PokemonSpecies, Team


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ["name"]
        labels = {"name": "Nom de l’équipe"}
        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": "Ex. Équipe Kanto", "maxlength": 50}
            )
        }


class TeamMemberForm(forms.Form):
    pokemon = forms.ModelChoiceField(
        queryset=PokemonSpecies.objects.none(),
        label="Choisir un Pokémon",
        empty_label="Sélectionner un Pokémon",
    )

    def __init__(self, team, *args, **kwargs):
        super().__init__(*args, **kwargs)
        existing_ids = team.members.values_list("pokemon_id", flat=True)
        self.fields["pokemon"].queryset = PokemonSpecies.objects.exclude(
            pk__in=existing_ids
        )


class BattleForm(forms.ModelForm):
    class Meta:
        model = Battle
        fields = ["team_one", "team_two", "mode"]
        labels = {
            "team_one": "Équipe du joueur",
            "team_two": "Équipe adverse",
            "mode": "Mode de combat",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        full_teams = Team.objects.annotate(
            member_count=Count("members")
        ).filter(member_count=5)
        self.fields["team_one"].queryset = full_teams
        self.fields["team_two"].queryset = full_teams

    def clean(self):
        cleaned_data = super().clean()
        team_one = cleaned_data.get("team_one")
        team_two = cleaned_data.get("team_two")
        if team_one and team_two and team_one == team_two:
            self.add_error("team_two", "Choisis une autre équipe.")
        return cleaned_data
