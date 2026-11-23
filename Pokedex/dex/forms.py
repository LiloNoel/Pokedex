from django import forms

from .models import PokemonSpecies, Team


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
