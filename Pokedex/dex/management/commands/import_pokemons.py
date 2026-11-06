import requests
from django.core.management.base import BaseCommand
from dex.models import PokemonSpecies, Type, Move

class Command(BaseCommand):
    help = "Importe les 251 premiers Pokémon, leurs types et leurs attaques depuis PokéAPI"

    def handle(self, *args, **kwargs):
        self.stdout.write("Début de l'importation complète (Types, Attaques, Pokémon)...")

        for pokedex_id in range(1, 252):
            url = f"https://pokeapi.co/api/v2/pokemon/{pokedex_id}"
            response = requests.get(url)
            
            if response.status_code != 200:
                self.stdout.write(self.style.WARNING(f"Impossible de récupérer le Pokémon #{pokedex_id}"))
                continue

            data = response.json()

            # 1. Extraction des stats de base
            stats = {stat['stat']['name']: stat['base_stat'] for stat in data['stats']}

            # 2. Création / Mise à jour de l'espèce Pokémon
            pokemon, created = PokemonSpecies.objects.update_or_create(
                pokedex_id=data['id'],
                defaults={
                    'name': data['name'],
                    'height': data['height'],
                    'weight': data['weight'],
                    'base_experience': data['base_experience'],
                    'hp_base': stats.get('hp', 100),
                    'attack_base': stats.get('attack', 100),
                    'defense_base': stats.get('defense', 100),
                    'special_attack_base': stats.get('special-attack', 100),
                    'special_defense_base': stats.get('special-defense', 100),
                    'speed_base': stats.get('speed', 100),
                }
            )

            # 3. Traitement des Types (au vol)
            pokemon.types.clear()
            for type_data in data['types']:
                type_name = type_data['type']['name']
                type_obj, _ = Type.objects.get_or_create(name=type_name)
                pokemon.types.add(type_obj)

            # 4. Traitement des Attaques / Moves (au vol)
            # Limité aux 10 premières attaques apprises par montée de niveau/CT pour éviter de surcharger l'API
            moves_data = data['moves'][:10]
            for move_item in moves_data:
                move_name = move_item['move']['name']
                move_url = move_item['move']['url']

                # Vérifie si la capacité existe déjà en base pour éviter des requêtes inutiles
                move_obj = Move.objects.filter(name=move_name).first()

                if not move_obj:
                    # Récupération des détails de l'attaque depuis son URL PokéAPI
                    move_resp = requests.get(move_url)
                    if move_resp.status_code == 200:
                        move_details = move_resp.json()
                        move_type_name = move_details['type']['name']
                        move_type_obj, _ = Type.objects.get_or_create(name=move_type_name)

                        move_obj = Move.objects.create(
                            name=move_name,
                            type=move_type_obj,
                            power=move_details.get('power'),      # Peut être None (ex: attaques de statut)
                            accuracy=move_details.get('accuracy'), # Peut être None (ex: Swift / Météores)
                            pp=move_details.get('pp', 10) or 10
                        )

            self.stdout.write(f"Importé : #{pokemon.pokedex_id} {pokemon.name.capitalize()} ({pokemon.types.count()} types)")

        self.stdout.write(self.style.SUCCESS("Importation des 251 Pokémon et de leurs attaques terminée avec succès !"))