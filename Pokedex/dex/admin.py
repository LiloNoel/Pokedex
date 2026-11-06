from django.contrib import admin

from .models import Type, PokemonSpecies, Move

# Register your models here.
admin.site.register(Type)
admin.site.register(PokemonSpecies)
admin.site.register(Move)