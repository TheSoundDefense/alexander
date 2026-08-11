"""Special functions that need to run on startup."""

from coreclasses.Combat import Move, MoveCatalog, MovesByTiers, PlayerMove
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, BasePlayerCache, CurrentPlayerCache
from coreclasses.Pokemon import Species, SpeciesMap
from coreclasses.Item import ItemCatalog, ItemSpecs, Item, Food, FoodCatalog, Craft, CraftsCatalog
from enums.player import Stat, ValuePoints
from utils.locks import GetFileLock
from utils.moves import getStarterMoves
from utils.registry import PlayerRegistry
from utils.state_io import read_state_json
from pathlib import Path
import json
import sys

def startup_cleanup():
    """Run any special, one-time cleanup tasks that must be
    done on startup.
    """
    gameState = GameState.load()

def initialize_caches():
    """Initialize the BasePlayerCache and the CurrentPlayerCache with
    all the Discord IDs of all the players.
    """
    # Obtain all Discord IDs for all players.
    registry = PlayerRegistry.load()
    playerIds = [discordID for discordID, _ in registry]
    # Place them in the caches. No need to populate them yet, we
    # just need the keys. They'll be populated on demand.
    BasePlayerCache.initializeKeys(playerIds)
    CurrentPlayerCache.initializeKeys(playerIds)
