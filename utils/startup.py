"""Special functions that need to run on startup."""

import json
from pathlib import Path

from coreclasses.GameState import GameState
from coreclasses.Item import ItemCatalog, ItemSpecs
from coreclasses.Player import BasePlayer, BasePlayerCache, CurrentPlayerCache
from coreclasses.Pokemon import Species, SpeciesMap
from coreclasses.Tile import Tile, WorldMap
from enums.world import Terrain
from info.state_files import ALL_STATE_FILES
from info.world import AltCatchRates, AltSurveyChances, CatchRates, EventFishingChances, FishingChances, MoveNameMap, SearchTable, SurveyChances
from utils.locks import GetFileLock
from utils.registry import PlayerRegistry
from utils.state_io import read_state_json, StateCache

def fixStarterDecks():
    registry = PlayerRegistry.load()
    for userid, _ in registry:
        player = BasePlayer.load(userid)
        for item in player.inventory:
            if item.name == "trading-card":
                item.untradeableQuantity = item.quantity
        player.save()

def startup_cleanup():
    """Run any special, one-time cleanup tasks that must be
    done on startup.
    """
    gameState = GameState.load()
    if not gameState.starterDecksFixed:
        fixStarterDecks()
        gameState.starterDecksFixed = True
        gameState.save()

def initialize_caches():
    """Initialize the BasePlayerCache and the CurrentPlayerCache with
    all the Discord IDs of all the players. Also initialize the state
    file cache with all the state files.
    """
    # Obtain all Discord IDs for all players.
    registry = PlayerRegistry.load()
    playerIds = [discordID for discordID, _ in registry]
    # Place them in the caches. No need to populate them yet, we
    # just need the keys. They'll be populated on demand.
    BasePlayerCache.initializeKeys(playerIds)
    CurrentPlayerCache.initializeKeys(playerIds)
    # Create all the state file paths.
    paths = [Path("gamestate") / filename for filename in ALL_STATE_FILES]
    StateCache.initializeKeys(paths)

def loadWorldData():
    loadPokedex()
    loadWorldMap()
    loadItemCatalog()
    loadSurveyData()
    loadSearchTable()
    loadCatchRates()
    loadMoveNameMap()

def loadPokedex():
    pokedexFile = Path("gamedata") / "pokedex.json"
    with GetFileLock(str(pokedexFile)):
        with open(pokedexFile, "r") as f:
            pokedex = json.load(f)

    for pokemon_name, pokemon_data in pokedex.items():
        SpeciesMap[pokemon_name] = Species.fromJson(pokemon_data)

def loadWorldMap():
    worldMapFile = Path("gamedata") / "tiles.json"
    with GetFileLock(str(worldMapFile)):
        with open(worldMapFile, "r") as f:
            worldMap = json.load(f)

    for coords, tileData in worldMap.items():
        WorldMap[coords] = Tile.fromJson(tileData)

def loadItemCatalog():
    itemCatalogFile = Path("gamedata") / "item_catalog.json"
    with GetFileLock(str(itemCatalogFile)):
        with open(itemCatalogFile, "r") as f:
            itemCatalog = json.load(f)

    for itemName, itemData in itemCatalog.items():
        ItemCatalog[itemName] = ItemSpecs.fromJson(itemData)

def loadSurveyData():
    surveyChancesFile = Path("gamedata") / "survey_chances.json"
    with GetFileLock(str(surveyChancesFile)):
        with open(surveyChancesFile, "r") as f:
            surveyChances = json.load(f)

    for biomeStr, chances in surveyChances.items():
        # Tangled Nest gets added to one dict or the other.
        if biomeStr == "Tangled Nest B":
            biome = Terrain.TangledNest
            AltSurveyChances[biome] = chances
            continue
        biome = Terrain(biomeStr)
        if biome != Terrain.TangledNest:
            AltSurveyChances[biome] = chances
        # Every other terrain gets added to both maps.
        SurveyChances[biome] = chances

    fishingChancesFile = Path("gamedata") / "fishing_chances.json"
    with GetFileLock(str(fishingChancesFile)):
        with open(fishingChancesFile, "r") as f:
            fishingChances = json.load(f)

    for biomeStr, chances in fishingChances.items():
        biome = Terrain(biomeStr)
        FishingChances[biome] = chances

    eventFishingChancesFile = Path("gamedata") / "event_fishing_chances.json"
    with GetFileLock(str(eventFishingChancesFile)):
        with open(eventFishingChancesFile, "r") as f:
            eventFishingChances = json.load(f)

    for biomeStr, chances in eventFishingChances.items():
        biome = Terrain(biomeStr)
        EventFishingChances[biome] = chances

def loadSearchTable():
    searchTableFile = Path("gamedata") / "search_table.json"
    with GetFileLock(str(searchTableFile)):
        with open(searchTableFile, "r") as f:
            searchTable = json.load(f)

    for biomeStr, chances in searchTable.items():
        biome = Terrain(biomeStr)
        SearchTable[biome] = chances

def loadCatchRates():
    catchRatesFile = Path("gamedata") / "catch_rates.json"
    with GetFileLock(str(catchRatesFile)):
        with open(catchRatesFile, "r") as f:
            catchRates = json.load(f)

    for biomeStr, rates in catchRates.items():
        # Tangled Nest gets added to one dict or the other.
        if biomeStr == "Tangled Nest B":
            biome = Terrain.TangledNest
            AltCatchRates[biome] = rates
            continue
        biome = Terrain(biomeStr)
        if biome != Terrain.TangledNest:
            AltCatchRates[biome] = rates
        # Every other terrain gets added to both maps.
        CatchRates[biome] = rates

def loadMoveNameMap():
    moveMapFile = Path("gamedata") / "move_name_map.json"
    with GetFileLock(str(moveMapFile)):
        with open(moveMapFile, "r") as f:
            moves = json.load(f)
    for rawName, displayName in moves.items():
        MoveNameMap[rawName] = displayName
