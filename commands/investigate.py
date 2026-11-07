from random import randint, random

from interactions import Embed

from coreclasses.Action import InvestigateAction, SurveyAction
from coreclasses.GameState import GameState
from coreclasses.Item import ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import SpeciesMap
from coreclasses.Tile import Tile
from enums.actions import ActionType
from enums.messages import CardType, ReturnField
from enums.world import Terrain
from info.state_files import GAME_STATE_FILE
from info.world import AltCatchRates, AltInvestigateSearchTable, AltSurveyChances, CatchRates, FishingChances, SearchTable, SurveyChances, UniqueCatches
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.easy_button import build_easy_button
from utils.locks import GetStateLock
from utils.message_utils import error_embed

class MissingInvestigateException(Exception):
    pass

typeShardTable = [
    {"item": "normal-shard", "findRate": 0.05},
    {"item": "fighting-shard", "findRate": 0.05},
    {"item": "flying-shard", "findRate": 0.05},
    {"item": "poison-shard", "findRate": 0.05},
    {"item": "ground-shard", "findRate": 0.05},
    {"item": "rock-shard", "findRate": 0.05},
    {"item": "bug-shard", "findRate": 0.05},
    {"item": "ghost-shard", "findRate": 0.05},
    {"item": "steel-shard", "findRate": 0.05},
    {"item": "fire-shard", "findRate": 0.05},
    {"item": "water-shard", "findRate": 0.05},
    {"item": "grass-shard", "findRate": 0.05},
    {"item": "electric-shard", "findRate": 0.05},
    {"item": "psychic-shard", "findRate": 0.05},
    {"item": "ice-shard", "findRate": 0.05},
    {"item": "dragon-shard", "findRate": 0.05},
    {"item": "dark-shard", "findRate": 0.05},
    {"item": "fairy-shard", "findRate": 0.05},
    {"item": "support-shard", "findRate": 0.1},
]

def getCatchRate(species: str, biome: Terrain) -> int:
    if GameState.load().bugContestComplete:
        return AltCatchRates[biome][species]
    return CatchRates[biome][species]

# This function performs a single survey roll and returns a Pokemon or None.
def rollSurveyResult(terrain: Terrain, chances: list[dict], forceNew: bool = False) -> str | None:
    finalChances = []
    if forceNew:
        # We need to guarantee the user finds a new species, if there is one.
        gameState = GameState.load()
        for option in chances:
            if gameState.isNewPokemon(option["pokemon"]):
                finalChances.append(option)
        # If there's only one option, return it right away.
        if len(finalChances) == 1:
            return finalChances[0]["pokemon"]
        # If there are no new species here, try again for new species in
        # this biome specifically.
        if not finalChances:
            gameState = GameState.load()
            for option in chances:
                if gameState.isNewPokemonForBiome(option["pokemon"], terrain):
                    finalChances.append(option)
            # If there's only one option, return it right away.
            if len(finalChances) == 1:
                return finalChances[0]["pokemon"]
    # If there are no new species here, revert back to the original
    # roll table.
    if not finalChances:
        finalChances = chances

    totalChance = 0
    for chance in finalChances:
        totalChance += chance["chance"]

    roll = random()

    # EmptyDesert is the one terrain where nothing can be returned.
    if terrain == Terrain.EmptyDesert and roll > finalChances[0]["chance"]:
        return None

    roll *= totalChance
    runningChance = 0
    chosenPokemon = None
    for option in finalChances:
        runningChance += option["chance"]
        if roll < runningChance:
            chosenPokemon = option["pokemon"]
            break
    # If we don't have a chosen Pokemon at this point, it was likely a
    # precision-related error. Choose the last Pokemon.
    if not chosenPokemon:
        chosenPokemon = finalChances[-1]["pokemon"]

    return chosenPokemon

# The Safari Park is handled differently.
def getSafariChances():
    # Combine all discovered CR6 Pokemon into equal chances.
    gameState = GameState.load()
    safariChances = []
    catchRates = AltCatchRates if gameState.bugContestComplete else CatchRates
    for pokemon in gameState.pokedex:
        pokemonFound = False
        for rates in catchRates.values():
            if pokemon in rates and rates[pokemon] == 6:
                pokemonFound = True
                break
        if pokemonFound:
            safariChances.append({
                "pokemon": pokemon,
                "chance": 1
            })
            break
    return safariChances

# This function obtains the full survey result.
def getSurveyResult(surveyTile: Tile,
                    chances: list[dict],
                    userid: str,
                    forceNew: bool = False):
    # If the player has discovered a unique catch, remove all unique
    # catches from the survey chances.
    gameState = GameState.load()
    removeUniqueCatches = gameState.hasPlayerDiscoveredUniqueCatch(userid)
    # If someone else has discovered a unique catch, ensure nobody else
    # can discover it.
    foundUniqueCatches = list(gameState.uniqueCatchesFound.keys())
    chances = [c for c in chances if c["pokemon"] not in foundUniqueCatches]
    # The number of rolls depends on the player's explorer rank.
    surveyedPokemon = []
    rolls = 1
    currentPlayer = CurrentPlayer.load(userid)
    explorerLevel = currentPlayer.explorerLevel
    if explorerLevel >= 4:
        rolls = 3
    elif explorerLevel >= 2:
        rolls = 2
    if (not not currentPlayer.lastInvestigatedTile and
        surveyTile.terrain != currentPlayer.lastInvestigatedTile.terrain):
        rolls += 1
    for _ in range(rolls):
        if removeUniqueCatches:
            chances = [c for c in chances if not SpeciesMap[c["pokemon"]].uniqueCatch]
        pokemon = rollSurveyResult(terrain=surveyTile.terrain,
                                   chances=chances,
                                   forceNew=forceNew)
        surveyedPokemon.append(pokemon)
        # Only the first roll can be guaranteed.
        forceNew = False
        # If the player just found a unique catch, filter out any
        # remaining unique catches.
        if pokemon and SpeciesMap[pokemon].uniqueCatch:
            removeUniqueCatches = True

    return surveyedPokemon

# This function performs a single search roll and returns an item.
def rollSearchResult(chances: list[dict]) -> str:
    roll = random()

    runningChance = 0
    chosenItem = None
    for option in chances:
        runningChance += option["findRate"]
        if roll < runningChance:
            chosenItem = option["item"]
            break
    # If we don't have a chosen item at this point, it was likely a
    # precision-related error. Choose the last item.
    if not chosenItem:
        chosenItem = chances[-1]["item"]

    return chosenItem

# This function obtains the full search result and returns all the data
# needed for an Action.
def getSearchResult(searchTile: Tile,
                    chances: list[dict],
                    userid: str):
    # The number of rolls depends on the player's explorer rank.
    foundItems = []
    rolls = 2
    currentPlayer = CurrentPlayer.load(userid)
    explorerLevel = currentPlayer.explorerLevel
    if explorerLevel >= 3:
        rolls = 4
    if (not not currentPlayer.lastInvestigatedTile and
        searchTile != currentPlayer.lastInvestigatedTile):
        rolls += 1
    if searchTile.terrain != Terrain.EmptyDesert:
        for _ in range(rolls):
            item = rollSearchResult(chances=chances)
            foundItems.append(item)
    else:
        foundItems.append(None)

    # Roll for type shards.
    typeShard = rollSearchResult(chances=typeShardTable)

    wildPoints = randint(1, 6)

    return (foundItems, typeShard, wildPoints)

def getBonusPoints(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    explorerLevel = currentPlayer.explorerLevel
    bonusPoints = 0
    if explorerLevel >= 2:
        bonusPoints += 1
    if explorerLevel >= 3:
        bonusPoints += 1
    if explorerLevel >= 6:
        bonusPoints += 1
    if explorerLevel >= 7:
        bonusPoints += 3
    return bonusPoints

def investigate_checks(userid: str):
    checks = [
        ActionGuard.ProfessionActionsRemaining,
        ActionGuard.ActionsRemaining,
        ActionGuard.MidAction(exceptFor=ActionType.Investigate),
        ActionGuard.AppliesAction
    ]
    ok, err = execute_single_player_checks(userid, checks)
    if not ok:
        return False, err

    currentPlayer = CurrentPlayer.load(userid)
    if currentPlayer.explorerLevel < 1:
        return False, "You must be at least explorer level 1 to Investigate!"

    currentBiome = currentPlayer.currentTile.terrain
    isWater = currentBiome in (Terrain.Coastal, Terrain.Ocean)
    if isWater and not GameState.load().getPokedexCount() >= 40:
        return False, ("You can't investigate in water until you get access to a fishing rod! "
                        "You and your compatriots will need to discover more Pokemon.")
    if currentBiome == Terrain.SafariPark:
        return False, "Investigating is not permitted in the Safari Park!"

    return True, ''

def investigate_backend(userid: str):
    # Look for an unresolved InvestigateAction. If one exists, send out the
    # buttons again.
    basePlayer = BasePlayer.load(userid)
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, InvestigateAction) and not action.resolved:
            return investigate_create_drop_buttons(action.foundItems, action.actionId)

    ok, err = investigate_checks(userid)
    if not ok:
         return error_embed(err)

    searchCoords = CurrentPlayer.load(userid).currentTile.getCoordsString()
    normalizedCoords = searchCoords.replace(",","__").replace("-","_")

    confText = ("Investigate actions cannot be undone. If you proceed, all of "
                "your actions up to this point will be locked in.\n\n"
                "**This action will not give you any Explorer progress.**\n\n"
                "Do you wish to proceed with this investigation?")
    confMessage = createConfirmationMessage("investigateconfirmation",
                                            confText,
                                            normalizedCoords)
    return confMessage

def investigate_confirmed(userid: str, coords: str):
    ok, err = investigate_checks(userid)
    if not ok:
        return error_embed(err)

    # We start with the search part, because the user may need to
    # drop an item.
    currentPlayer = CurrentPlayer.load(userid)
    investigateTile = Tile.fromCoords(coords)
    if investigateTile != currentPlayer.currentTile:
        return error_embed("You seem to have moved since you initiated this "
                           "investigate action. The action has been cancelled.")

    searchChances = SearchTable[investigateTile.terrain]

    foundItems, typeShard, wildPoints = getSearchResult(investigateTile,
                                                        searchChances,
                                                        userid)
    # If the player is explorer rank 5 or higher, they get a single
    # additional roll from a bonus table.
    if currentPlayer.explorerLevel >= 5:
        if investigateTile.terrain != Terrain.EmptyDesert:
            bonusChances = AltInvestigateSearchTable[investigateTile.terrain]
            extraItem = rollSearchResult(bonusChances)
            foundItems.append(extraItem)

    basePlayer = BasePlayer.load(userid)
    action = InvestigateAction(coords=coords,
                               surveyResults=[],
                               foundItems=foundItems,
                               typeShard=typeShard,
                               lp=0,
                               wildPoints=wildPoints,
                               turn=GameState.load().turn,
                               resolved=False)
    basePlayer.queueAction(action)
    basePlayer.save()

    # If the player is explorer level 2 or below, we can move right to
    # the survey portion. Otherwise, we need to prompt the player to
    # discard an item.
    if currentPlayer.explorerLevel < 3:
        return investigate_add_survey_results(userid=userid,
                                              investigateTile=investigateTile,
                                              actionId=action.actionId)
    else:
        return investigate_create_drop_buttons(foundItems, action.actionId)

def investigate_create_drop_buttons(foundItems: list[str],
                                    actionId: str):
    # Create a row of buttons representing an item that should be dropped.
    buttons = []
    normalizedActionId = actionId.replace("-","_")
    # Deduplicate items (and note which are duplicates).
    itemCount = {}
    for item in foundItems:
        if item not in itemCount:
            itemCount[item] = 1
        else:
            itemCount[item] += 1
    for item in itemCount:
        if item.endswith("-lp"):
            itemName = item.upper().replace("-"," ")
        else:
            itemName = ItemCatalog[item].displayName
        if itemCount[item] > 1:
            itemName += (" (1)")
        normalizedItem = item.replace("-","_")
        itemButton = build_easy_button("investigateitemselect",
                                       itemName,
                                       normalizedItem,
                                       normalizedActionId)
        buttons.append(itemButton)

    itemNames = []
    for item in foundItems:
        if item.endswith("-lp"):
            itemNames.append(item.upper().replace("-"," "))
        else:
            itemNames.append(ItemCatalog[item].displayName)
    itemString = "\n".join(itemNames)
    message = ("You found the following items in your investigation:\n"
               f"{itemString}\n\n"
               "You must discard one item. Which will you discard?")
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def investigate_remove_item(userid: str,
                            removedItem: str,
                            actionId: str):
    # Obtain the action matching the given actionId, and extract
    # information from it.
    basePlayer = BasePlayer.load(userid)
    try:
        investigateAction = [a for a in basePlayer.queuedActions
                             if isinstance(a, InvestigateAction)
                             and a.actionId == actionId][0]
    except IndexError:
        raise MissingInvestigateException(f"No InvestigateAction found with ID {actionId}.")
    investigateCoords = investigateAction.coords
    foundItems = investigateAction.foundItems

    # Remove the removedItem from the foundItems, exactly once.
    finalFoundItems = []
    itemRemoved = False
    for item in foundItems:
        if not itemRemoved and item == removedItem:
            itemRemoved = True
        else:
            finalFoundItems.append(item)

    # Set the new item list in the action.
    investigateAction.foundItems = finalFoundItems
    basePlayer.save()

    # Move to adding survey results.
    investigateTile = Tile.fromCoords(investigateCoords)
    return investigate_add_survey_results(userid=userid,
                                          investigateTile=investigateTile,
                                          actionId=actionId)

def investigate_add_survey_results(userid: str,
                                   investigateTile: Tile,
                                   actionId: str):
    # Obtain the action matching the given actionId, and extract
    # information from it.
    basePlayer = BasePlayer.load(userid)
    try:
        investigateAction = [a for a in basePlayer.queuedActions
                             if isinstance(a, InvestigateAction)
                             and a.actionId == actionId][0]
    except IndexError:
        raise MissingInvestigateException(f"No InvestigateAction found with ID {actionId}.")
    foundItems = investigateAction.foundItems
    typeShard = investigateAction.typeShard
    wildPoints = investigateAction.wildPoints

    # Fishing tiles pull from the fishing list.
    if investigateTile.terrain in [Terrain.Coastal, Terrain.Ocean]:
        surveyChances = FishingChances[investigateTile.terrain]
    else:
        surveyChances = SurveyChances[investigateTile.terrain]
        # The survey chances for Tangled Nest change after the bug catching
        # competition.
        gameState = GameState.load()
        if gameState.bugContestComplete:
            surveyChances = AltSurveyChances[investigateTile.terrain]
    # If the user is in the Safari Zone, the chances are acquired
    # differently.
    if investigateTile.terrain == Terrain.SafariPark:
        surveyChances = getSafariChances()
    # If the user is explorer rank 7 or higher, their first survey is
    # guaranteed to return a new Pokemon if one exists in this biome.
    currentPlayer = CurrentPlayer.load(userid)
    forceNew = False
    if currentPlayer.explorerLevel >= 7:
        forceNew = True
        for action in basePlayer.queuedActions:
            if (isinstance(action, SurveyAction) or isinstance(action, InvestigateAction)) and action.forceNew:
                forceNew = False

    bonusPoints = getBonusPoints(userid)

    surveyedPokemon = getSurveyResult(investigateTile,
                                      surveyChances,
                                      userid,
                                      forceNew)
    investigateAction.surveyResults = surveyedPokemon
    investigateAction.forceNew = forceNew
    investigateAction.wildPoints += bonusPoints

    lp = 0
    # If any of the found items are LP, separate them out.
    for foundItem in foundItems:
        if foundItem.endswith("-lp"):
            foundLp = int(foundItem[:-3])
            lp += foundLp
    foundItems = [i for i in foundItems if not i.endswith("-lp")]
    investigateAction.foundItems = foundItems
    investigateAction.lp = lp
    investigateAction.resolved = True
    basePlayer.save()

    return investigate_finalize(userid=userid,
                                investigateTile=investigateTile,
                                surveyedPokemon=surveyedPokemon,
                                foundItems=foundItems,
                                typeShard=typeShard,
                                lp=lp,
                                wildPoints=wildPoints)

def investigate_finalize(userid: str,
                         investigateTile: Tile,
                         surveyedPokemon: list[str],
                         foundItems: list[str],
                         typeShard: str,
                         lp: int,
                         wildPoints: int):
    searchResults = []
    for item in foundItems:
        if not item:
            searchResults.append("A water bottle. Maybe you should drink it and use the hydration to get out of here and go somewhere more worthwhile.")
        else:
            searchResults.append(ItemCatalog[item].displayName)
    searchResults.append(ItemCatalog[typeShard].displayName)
    searchResults.append("Oran Berry")
    if lp:
        searchResults.append(f"{lp} LP")
    searchResultString = "\n".join(searchResults)

    surveyResults = []
    surveyBiome = investigateTile.terrain
    # Filter out the unique catch, if there is one. That will be handled
    # differently.
    uniqueCatch = None
    for pokemon in surveyedPokemon:
        if not pokemon:
            continue
        if SpeciesMap[pokemon].uniqueCatch:
            uniqueCatch = pokemon
            break
    if uniqueCatch:
        surveyedPokemon = [p for p in surveyedPokemon if p != uniqueCatch]
    with GetStateLock(GAME_STATE_FILE):
        gameState = GameState.load()
        # If we're in the desert, do some filtering.
        if investigateTile.terrain == Terrain.EmptyDesert:
            if any([True for p in surveyedPokemon if not not p]):
                surveyedPokemon = [p for p in surveyedPokemon if not not p]
            else:
                surveyedPokemon = [None]
        for pokemon in surveyedPokemon:
            if not pokemon:
                surveyResults.append("Nothing. It's hard finding Pokemon in an empty desert.")
            else:
                surveyResult = (f"{SpeciesMap[pokemon].displayName} "
                                f" (Catch Rate: {getCatchRate(pokemon, surveyBiome)})")
                discoveryString = ""
                if gameState.isNewPokemon(pokemon):
                    discoveryString = " (new species!)"
                elif gameState.isNewPokemonForBiome(pokemon, investigateTile.terrain):
                    discoveryString = " (new species for this biome!)"
                if discoveryString:
                    gameState.queueDiscoveredPokemon(pokemon, investigateTile.terrain)
                    surveyResult += discoveryString
                surveyResults.append(surveyResult)
        gameState.save()
    surveyResultString = "\n".join(surveyResults)

    bonusPoints = getBonusPoints(userid)
    bonusPointsMessage = ("." if bonusPoints == 0
                          else f", plus {bonusPoints} additional Wild Points for your explorer prowess!")
    embedMessage = (f"While investigating on {investigateTile.getDisplayString()}, you found the following items:\n\n"
                    f"{searchResultString}\n\n"
                    f"You also spotted the following Pokemon:\n\n{surveyResultString}\n\n"
                    f"You gained 2 Bond levels and {wildPoints} Wild Points{bonusPointsMessage}")
    successEmbed = Embed(title="You turned this area upside down!",
                         description=embedMessage,
                         color=CardType.Explorer)
    successEmbed.set_thumbnail("https://static.wikia.nocookie.net/ultimatepopculture/images/3/37/RG_Pok%C3%A9dex.png")
    embeds = [successEmbed]

    # If there was a unique catch, add another message.
    if uniqueCatch:
        with GetStateLock(GAME_STATE_FILE):
            gameState = GameState.load()
            gameState.queueDiscoveredPokemon(uniqueCatch, investigateTile.terrain)
            gameState.discoverUniqueCatch(uniqueCatch, userid)
            gameState.save()
        uniqueMessage = UniqueCatches[uniqueCatch]
        uniqueEmbed = Embed(title="A mysterious encounter...",
                            description=uniqueMessage,
                            color=CardType.Explorer)
        embeds.append(uniqueEmbed)
    return {
        ReturnField.Embeds: embeds
    }
