import json
from pathlib import Path
import sys

from coreclasses.Item import ItemCatalog, ItemSpecs, ExplorerCatalog
from coreclasses.Pokemon import EvolutionMethod, MoveCatalog, MoveData, Species, SpeciesMap, StarterPokemon
from coreclasses.Tile import CaveMap, Tile, WorldMap
from enums.pokemon import EnergyType, MoveSource, Sex
from utils.locks import GetFileLock

# This will map display names to ItemSpecs. We want this temporarily
# to process Pokemon evolution methods.
ReverseItemLookupMap: dict[str, ItemSpecs] = {}

def loadTiles():
    tilesFile = Path('gamedata') / 'tiles.json'
    with GetFileLock(tilesFile.name):
        with tilesFile.open("r", encoding="utf-8") as f:
            tilesJson = json.load(f)
    for tileObj in tilesJson["Tiles"]:
        newTile = Tile.fromJson(tileObj)
        coords = f"{newTile.row}:{newTile.column}"
        if coords in WorldMap:
            # If this ever happens, we are dealing with a cave.
            CaveMap[coords] = newTile
        else:
            WorldMap[coords] = newTile

def getEvolutionMethod(pokemonDict: dict) -> EvolutionMethod | None:
    level = pokemonDict["evoLevel"] if "evoLevel" in pokemonDict else -1
    item = pokemonDict["evoItem"] if "evoItem" in pokemonDict else ""
    method = pokemonDict["evoMethod"] if "evoMethod" in pokemonDict else ""
    if item == "Chamber of Emptiness":
        item = ""
        method = "Chamber of Emptiness"
    elif item == "Sachet":
        item = ReverseItemLookupMap["Satchet"].name
    elif item:
        item = ReverseItemLookupMap[item].name
    return EvolutionMethod(level=level,
                           item=item,
                           methodStr=method)

def loadPokedex():
    pokedexFile = Path('gamedata') / 'pokedex.json'
    with GetFileLock(pokedexFile.name):
        with pokedexFile.open("r", encoding="utf-8") as f:
            pokedexJson = json.load(f)
    for species, speciesData in pokedexJson.items():
        isStarter = species in StarterPokemon
        displayName = speciesData["name"]
        types = [EnergyType(type) for type in speciesData["types"]]
        abilities = speciesData["abilities"]
        biologicalData = {
            "baseStats": speciesData["baseStats"],
            "height": speciesData["height"],
            "weight": speciesData["weight"],
            "color": speciesData["color"],
            "eggGroups": speciesData["eggGroups"]
        }

        moves = {}
        for moveName, moveInfo in speciesData["moves"].items():
            moveData = moveInfo
            if not moveInfo["type"]:
                continue
            moveData["source"] = MoveSource(moveInfo["type"])
            # moveData will have "source" and maybe "level".
            moves[moveName] = moveData
            # Also add an entry to the MoveCatalog.
            level = moveData["level"] if "level" in moveData else 0
            moveCatalogEntry = MoveData(species=species,
                                        source=moveData["source"],
                                        level=level)
            if moveName not in MoveCatalog:
                MoveCatalog[moveName] = []
            MoveCatalog[moveName].append(moveCatalogEntry)

        # How did this Pokemon evolve?
        evolvedBy = getEvolutionMethod(speciesData)
        # Does this Pokemon evolve into anything else?
        evolutions = {}
        if "evos" in speciesData:
            for evo in speciesData["evos"]:
                evoData = pokedexJson[evo]
                evolutions[evo] = getEvolutionMethod(evoData)

        preEvolution = ""
        if "prevo" in speciesData:
            preEvolution = speciesData["prevo"]
        possibleGenders = [Sex.Female, Sex.Male]
        if "restrictGender" in speciesData:
            if speciesData["restrictGender"] == "F":
                possibleGenders = [Sex.Female]
            elif speciesData["restrictGender"] == "M":
                possibleGenders = [Sex.Male]
            else:
                possibleGenders = [Sex.NA]
        ride = 0
        if "ride" in speciesData:
            ride = speciesData["ride"]
        fly = 0
        if "fly" in speciesData:
            fly = speciesData["fly"]
        surf = 0
        if "surf" in speciesData:
            surf = speciesData["surf"]
        teleport = 0
        if "teleport" in speciesData:
            teleport = speciesData["teleport"]
        cave = 0
        if "cave" in speciesData:
            cave = speciesData["cave"]
        megaData = {
            "canMega": False,
            "megaNewTypes": []
        }
        if "canMega" in speciesData:
            megaData["canMega"] = True if speciesData["canMega"] == "True" else False
        if "megaNewTypes" in speciesData:
            megaData["megaNewTypes"] = speciesData["megaNewTypes"]
        
        speciesObj = Species(name=species,
                             displayName=displayName,
                             isStarter=isStarter,
                             types=types,
                             possibleGenders=possibleGenders,
                             biologicalData=biologicalData,
                             preEvolution=preEvolution,
                             evolutions=evolutions,
                             evolvedBy=evolvedBy,
                             abilities=abilities,
                             moves=moves,
                             ride=ride,
                             fly=fly,
                             surf=surf,
                             teleport=teleport,
                             cave=cave,
                             megaData=megaData)
        SpeciesMap[species] = speciesObj
    # Grab egg moves from pre-evolutions:
    # There are no third-stage Pokémon that are listed before
    # their prior form, so we don't need to do recursion.
    for pkmn in SpeciesMap.values(): # Species Object
        if pkmn.preEvolution: # String is not empty
            for movek, movev in SpeciesMap[pkmn.preEvolution].moves.items(): # .moves is a dict[movename, dict["source",str] | dict["level",int]]
                if movev["source"] == MoveSource.Egg: # Strings align
                    shouldAdd = True
                    for move2k, move2v in pkmn.moves.items(): # dict[movename, dict["source",str] | dict["level",int]]
                        if move2k == movek: # move names align
                            if move2v["source"] == MoveSource.TM:
                                move2v["source"] = MoveSource.Egg
                            shouldAdd = False
                    if shouldAdd:
                        pkmn.moves[movek] = movev # The copied reference is fine here since it is static data

def loadItems():
    catalogFile = Path("gamedata") / "item_catalog.json"
    with GetFileLock(catalogFile):
        with open(catalogFile, "r", encoding="utf8") as f:
            catalogJson = json.load(f)
    for itemName, itemData in catalogJson.items():
        max = sys.maxsize
        if "max" in itemData:
            max = itemData["max"]
        itemSpecs = ItemSpecs(name=itemName,
                              displayName=itemData["display_name"],
                              types=itemData["types"],
                              max=max,
                              price=itemData["price"])
        ItemCatalog[itemName] = itemSpecs
        ReverseItemLookupMap[itemData["display_name"]] = itemSpecs

def loadExplorer():
    catalogFile = Path("gamedata") / "explorer_catalog.json"
    with GetFileLock(catalogFile):
        with open(catalogFile, "r", encoding="utf-8") as f:
            catalogJson = json.load(f)
    for terrainName, terrainItems in catalogJson.items():
        ExplorerCatalog[terrainName] = terrainItems
