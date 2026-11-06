from django.shortcuts import render
import requests

# Create your views here.
def second_gen(request):
    pokemons = []

    url = "https://pokeapi.co/api/v2/pokemon?limit=251"
    request = requests.get(url)
    response = request.json()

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
    request = requests.get(url)
    response = request.json()

    return render(request, "details.html", {"pokemon": response})