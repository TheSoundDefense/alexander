"""Special functions that need to run on startup."""

import json
from pathlib import Path

from coreclasses.Action import RedeemVoucherAction, TaskAction
from coreclasses.Craft import CraftsCatalog, Craft
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog, ItemSpecs, TMCatalog, TMSpecs
from coreclasses.Player import BasePlayer, BasePlayerCache, CurrentPlayerCache
from coreclasses.Pokemon import Species, SpeciesMap, TieredMove
from coreclasses.Tile import Tile, WorldMap
from enums.items import ItemType
from enums.player import Currency
from enums.world import Terrain
from info.pokemon import legendaries, subLegendaries, mythicals, ultraBeasts, HeartScaleMoves
from hooks.profession_prize_hook import ProfessionPrizeHook
from hooks.shinx_rookie_move_hook import ShinxRookieMoveHook
from info.pokemon import MoveNameMap
from info.shops import item_shop, item_shop_list, wilds_shop, wilds_shop_list, card_shop, basic_ex_cards, fishing_shop, \
    bug_shop, fossil_shop, fishing_shop_onlyOne, bug_shop_onlyOne, fossil_shop_onlyOne, ace_shop
from info.state_files import ALL_STATE_FILES
from info.world import AltCatchRates, AltInvestigateSearchTable, AltSurveyChances, CatchRates, EventFishingChances, FishingChances, SearchTable, SurveyChances
from utils.hooks import registerHook
from utils.locks import GetFileLock
from utils.registry import PlayerRegistry
from utils.state_io import read_state_json, StateCache

def removeExtraBike():
    registry = PlayerRegistry.load()
    for userid, _ in registry:
        player = BasePlayer.load(userid)
        player.queuedActions = [a for a in player.queuedActions
                                if not isinstance(a, RedeemVoucherAction)]
        player.removeItem(Item(name="bike-voucher", quantity=1))
        player.save()

def awardTaskMoney():
    registry = PlayerRegistry.load()
    for userid, _ in registry:
        player = BasePlayer.load(userid)
        actionHistory = player.readActionHistory()
        money = 0
        for action in actionHistory:
            if isinstance(action, TaskAction) and action.turn <= 3:
                money += 500
        player.currency[Currency.LeaguePoints] += money
        player.save()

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

def registerHooks():
    registerHook(ProfessionPrizeHook)
    registerHook(ShinxRookieMoveHook)

def loadWorldData():
    loadPokedex()
    loadWorldMap()
    loadItemCatalog()
    loadSurveyData()
    loadSearchTable()
    loadCatchRates()
    loadMoveNameMap()
    loadTMCatalog()
    loadCrafts()
    loadHeartScaleMoves()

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
        itemData['lpCost'] = int(itemData['lpCost'])
        itemData['wildPointCost'] = int(itemData['wildPointCost'])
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

    bonusSearchTableFile = Path("gamedata") / "search_table_bonus.json"
    with GetFileLock(str(bonusSearchTableFile)):
        with open(bonusSearchTableFile, "r") as f:
            bonusSearchTable = json.load(f)

    for biomeStr, chances in bonusSearchTable.items():
        biome = Terrain(biomeStr)
        AltInvestigateSearchTable[biome] = chances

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

def loadTMCatalog():
    TMsFile = Path("gamedata") / "tm_catalog.json"
    with GetFileLock(str(TMsFile)):
        with open(TMsFile, "r") as f:
            tms = json.load(f)
    for moveName, tmData in tms.items():
        TMCatalog[moveName] = TMSpecs.fromJson(tmData)

def loadCrafts():
    craftFile = Path("gamedata") / "crafting_recipes.json"
    with GetFileLock(str(craftFile)):
        with open(craftFile, "r") as f:
            craftList = json.load(f)
    for recipe_name, recipe_data in craftList.items():
        if ItemType.TMCrafting in ItemCatalog[recipe_name].types:
            tier = [int(c) for c in recipe_name if c.isdigit()][0]
            for moveName, TMspecs in TMCatalog.items():
                if TMspecs.tier == tier:
                    recipe_data['move'] = moveName
                    recipe_data['name'] = TMspecs.name
                    recipe_data['ingredients'] = [f"t{tier}-tm-disc", TMspecs.type.lower() + '-shard']
                    CraftsCatalog[TMspecs.name] = Craft.fromJson(recipe_data)
        else:
            CraftsCatalog[recipe_name] = Craft.fromJson(recipe_data)

def loadHeartScaleMoves():
    tieredMovesFile = Path("gamedata") / "tiered_moves.json"
    with GetFileLock(str(tieredMovesFile)):
        with open(tieredMovesFile, "r") as f:
            tieredMoves = json.load(f)
    for moveName, moveData in tieredMoves.items():
        HeartScaleMoves[moveName] = TieredMove.fromJson(moveData)

def populateShops():
    for item in item_shop_list:
        item_shop[item] = ItemCatalog[item].lpCost
    for item in wilds_shop_list:
        if '-shard' in item:
            wilds_shop[item] = 5
        else:
            wilds_shop[item] = ItemCatalog[item].wildPointCost
    cardFile = Path("gamedata") / "card_data.json"
    with GetFileLock(str(cardFile)):
        with open(cardFile, "r") as f:
            cardFile = json.load(f)
    for code, name in cardFile.items():
        if name.endswith('-EX'):
            continue
        if any(pokemon in name for pokemon in legendaries):
            continue
        if any(pokemon in name for pokemon in subLegendaries):
            continue
        if any(pokemon in name for pokemon in mythicals):
            continue
        if any(card in name for card in basic_ex_cards):
            continue
        if 'Mega ' in name:
            continue
        if name.endswith(' BREAK'):
            card_shop[f"{name} | {code}"] = 1000
        elif not name.endswith(' BREAK'):
            card_shop[f"{name} | {code}"] = 2500
    eventsFile = Path("gamedata") / "event_rewards.json"
    with GetFileLock(str(eventsFile)):
        with open(eventsFile, "r") as f:
            eventsFile = json.load(f)
    for item, itemInfo in eventsFile['fishing'].items():
        fishing_shop[item] = itemInfo['purchaseCost']
        if 'maximum' in itemInfo:
            fishing_shop_onlyOne.append(item)
    for item, itemInfo in eventsFile['bug'].items():
        bug_shop[item] = itemInfo['purchaseCost']
        if 'maximum' in itemInfo:
            bug_shop_onlyOne.append(item)
    for item, itemInfo in eventsFile['fossil'].items():
        if 'purchaseCost' in itemInfo:
            fossil_shop[item] = itemInfo['purchaseCost']
        if 'maximum' in itemInfo:
            fishing_shop_onlyOne.append(item)
    ace_shop['heart-scale'] = 1500
