"""Special functions that need to run on startup."""

import json
from pathlib import Path

from coreclasses.GameState import GameState
from coreclasses.Item import ItemCatalog, ItemSpecs
from coreclasses.Player import BasePlayer, BasePlayerCache, CurrentPlayerCache
from coreclasses.Pokemon import Species, SpeciesMap
from coreclasses.Tile import Tile, WorldMap
from info.state_files import ALL_STATE_FILES
from utils.locks import GetFileLock
from utils.registry import PlayerRegistry
from utils.state_io import read_state_json, StateCache

def startup_cleanup():
    """Run any special, one-time cleanup tasks that must be
    done on startup.
    """
    gameState = GameState.load()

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
