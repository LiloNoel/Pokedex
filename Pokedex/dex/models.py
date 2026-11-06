from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator

User = get_user_model()


class Type(models.Model):
    """Types Pokémon (ex: Feu, Eau, Psy)"""
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class Move(models.Model):
    """Attaques utilisables en combat"""
    name = models.CharField(max_length=100)
    type = models.ForeignKey(Type, on_delete=models.CASCADE, related_name="moves")
    power = models.PositiveIntegerField(null=True, blank=True)
    accuracy = models.PositiveIntegerField(null=True, blank=True)
    pp = models.PositiveIntegerField()

    def __str__(self):
        return self.name


class PokemonSpecies(models.Model):
    """
    Données de base issues du Pokédex (ex: Mew, Pikachu).
    Adapté à la structure JSON de PokéAPI.
    """
    pokedex_id = models.IntegerField(primary_key=True)  # Limité à 1-251 lors du script d'import
    name = models.CharField(max_length=100)
    height = models.IntegerField(help_text="Hauteur en décimètres")
    weight = models.IntegerField(help_text="Poids en hectogrammes")
    base_experience = models.IntegerField()
    types = models.ManyToManyField(Type, related_name="pokemon_species")
    
    # Statistiques de base (Base Stats)
    hp_base = models.PositiveIntegerField(default=100)
    attack_base = models.PositiveIntegerField(default=100)
    defense_base = models.PositiveIntegerField(default=100)
    special_attack_base = models.PositiveIntegerField(default=100)
    special_defense_base = models.PositiveIntegerField(default=100)
    speed_base = models.PositiveIntegerField(default=100)

    class Meta:
        ordering = ['pokedex_id']
        verbose_name_plural = "Pokemon Species"

    def __str__(self):
        return f"#{self.pokedex_id} {self.name.capitalize()}"
