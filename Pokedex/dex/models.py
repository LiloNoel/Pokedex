from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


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


class Team(models.Model):
    name = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self):
        return self.name

    @property
    def is_full(self):
        return self.members.count() == 5


class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="members")
    pokemon = models.ForeignKey(
        PokemonSpecies,
        on_delete=models.PROTECT,
        related_name="team_memberships",
    )
    position = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["team", "position"],
                name="unique_team_member_position",
            ),
            models.UniqueConstraint(
                fields=["team", "pokemon"],
                name="unique_pokemon_per_team",
            ),
            models.CheckConstraint(
                condition=models.Q(position__gte=1, position__lte=5),
                name="team_member_position_1_to_5",
            ),
        ]

    def __str__(self):
        return f"{self.team.name} - {self.pokemon.name} (#{self.position})"


class Battle(models.Model):
    class Mode(models.TextChoices):
        PLAYER_VS_PLAYER = "pvp", "Joueur contre joueur"
        PLAYER_VS_AI = "ai", "Joueur contre IA"

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        IN_PROGRESS = "in_progress", "En cours"
        FINISHED = "finished", "Terminé"
        CANCELLED = "cancelled", "Annulé"

    class Winner(models.TextChoices):
        TEAM_ONE = "team_one", "Équipe 1"
        TEAM_TWO = "team_two", "Équipe 2"

    team_one = models.ForeignKey(
        Team,
        on_delete=models.PROTECT,
        related_name="battles_as_team_one",
    )
    team_two = models.ForeignKey(
        Team,
        on_delete=models.PROTECT,
        related_name="battles_as_team_two",
    )
    mode = models.CharField(max_length=3, choices=Mode.choices)
    status = models.CharField(
        max_length=11,
        choices=Status.choices,
        default=Status.PENDING,
    )
    current_turn = models.CharField(
        max_length=8,
        choices=Winner.choices,
        default=Winner.TEAM_ONE,
    )
    winner = models.CharField(
        max_length=8,
        choices=Winner.choices,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(team_one=models.F("team_two")),
                name="battle_teams_must_be_different",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status="finished",
                        winner__in=["team_one", "team_two"],
                        winner__isnull=False,
                    )
                    | (
                        ~models.Q(status="finished")
                        & models.Q(winner__isnull=True)
                    )
                ),
                name="battle_winner_matches_status",
            ),
        ]

    def __str__(self):
        return f"{self.team_one} vs {self.team_two}"


class BattlePokemon(models.Model):
    battle = models.ForeignKey(
        Battle,
        on_delete=models.CASCADE,
        related_name="participants",
    )
    side = models.CharField(max_length=8, choices=Battle.Winner.choices)
    pokemon = models.ForeignKey(
        PokemonSpecies,
        on_delete=models.PROTECT,
        related_name="battle_appearances",
    )
    position = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    hp_remaining = models.PositiveIntegerField()

    class Meta:
        ordering = ["side", "position"]
        constraints = [
            models.UniqueConstraint(
                fields=["battle", "side", "position"],
                name="unique_battle_side_position",
            ),
            models.CheckConstraint(
                condition=models.Q(position__gte=1, position__lte=5),
                name="battle_pokemon_position_1_to_5",
            ),
        ]

    def __str__(self):
        return f"{self.pokemon.name} ({self.hp_remaining} HP)"
