from random import randint, random

from interactions import Embed

from coreclasses.Action import SearchAction, SurveyAction
from coreclasses.GameState import GameState
from coreclasses.Item import ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Tile import Tile, WorldMap
from enums.actions import ActionType
from enums.messages import CardType, ReturnField
from enums.world import Terrain
from info.state_files import GAME_STATE_FILE
from info.world import SearchTable
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.easy_button import build_easy_button
from utils.locks import GetStateLock
from utils.message_utils import error_embed

class MissingSearchException(Exception):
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

def search_checks(userid: str, freeAction: bool):
    currentPlayer = CurrentPlayer.load(userid)

    checks = [
        ActionGuard.MidAction(exceptFor=ActionType.Search),
        ActionGuard.AppliesAction
    ]
    if not freeAction and not currentPlayer.freeSearchAvailable:
        checks.append(ActionGuard.ActionsRemaining)
    ok, err = execute_single_player_checks(userid, checks)
    if not ok:
        return ok, err

    if freeAction and not currentPlayer.freeExplores and not currentPlayer.freeSearchAvailable:
        return False, "You don't have any free explore actions!"

    return True, ''

# This function performs a single roll and returns an item.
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
def getSearchResult(terrain: Terrain,
                    chances: list[dict],
                    userid: str):
    # The number of rolls depends on the player's explorer rank.
    foundItems = []
    rolls = 2
    currentPlayer = CurrentPlayer.load(userid)
    explorerLevel = currentPlayer.explorerLevel
    if explorerLevel >= 3:
        rolls = 4
    if terrain != Terrain.EmptyDesert:
        for _ in range(rolls):
            item = rollSearchResult(chances=chances)
            foundItems.append(item)
    else:
        foundItems.append(None)

    # Roll for type shards.
    typeShard = rollSearchResult(chances=typeShardTable)

    wildPoints = randint(1, 6)

    return (foundItems, typeShard, wildPoints)

def getBonuses(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    explorerLevel = currentPlayer.explorerLevel
    bonusPoints = 0
    if explorerLevel >= 2:
        bonusPoints += 1
    if explorerLevel >= 3:
        bonusPoints += 1
    if explorerLevel >= 5:
        bonusPoints += 3
    if explorerLevel >= 6:
        bonusPoints += 1

    return bonusPoints

def search_backend(userid: str, freeAction: bool):
    # Look for an unresolved SearchAction. If one exists, send out the
    # buttons again.
    basePlayer = BasePlayer.load(userid)
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, SearchAction) and not action.resolved:
            return search_create_buttons(action.foundItems, action.actionId)

    ok, err = search_checks(userid, freeAction)
    if not ok:
        return error_embed(err)

    searchCoords = CurrentPlayer.load(userid).currentTile.getCoordsString()
    normalizedCoords = searchCoords.replace(",","__").replace("-","_")

    confText = ("Search actions cannot be undone. If you proceed, all of "
                "your actions up to this point will be locked in.\n\n"
                "Do you wish to proceed with this search?")
    confMessage = createConfirmationMessage("searchconfirmation",
                                            confText,
                                            normalizedCoords,
                                            "True" if freeAction else "False")
    return confMessage

def search_confirmed(userid: str, coords: str, freeAction: bool):
    ok, err = search_checks(userid, freeAction)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    searchTile = Tile.fromCoords(coords)
    if searchTile != currentPlayer.currentTile:
        return error_embed("You seem to have moved since you initiated this "
                           "search action. The action has been cancelled.")

    searchChances = SearchTable[searchTile.terrain]

    foundItems, typeShard, wildPoints = getSearchResult(searchTile.terrain,
                                                        searchChances,
                                                        userid)
    bonusPoints = getBonuses(userid)

    # If the player is standing on an undiscovered hidden biome, flip a
    # coin to see if they find it.
    hiddenCoords = f"{searchTile.getCoordsString()}-h"
    if hiddenCoords in WorldMap:
        gameState = GameState.load()
        if not gameState.isHiddenBiomeDiscovered(hiddenCoords):
            roll = random()
            if roll < 0.5:
                # The player failed the roll, so unset the hiddenCoords.
                hiddenCoords = ""
        else:
            hiddenCoords = ""
    else:
        hiddenCoords = ""

    # If the user is explorer level 2 or below, we can consider the action
    # resolved. Otherwise, it is unresolved, and the player needs to be
    # prompted to discard an item. (Unless they are in the Empty Desert
    # and found nothing.)
    resolved = currentPlayer.explorerLevel < 3 or foundItems[0] == None
    basePlayer = BasePlayer.load(userid)
    freeDuelSearch = currentPlayer.freeSearchAvailable
    if freeAction and freeDuelSearch:
        freeAction = False
    action = SearchAction(coords=coords,
                          foundItems=foundItems,
                          typeShard=typeShard,
                          lp=0,
                          wildPoints=wildPoints+bonusPoints,
                          turn=GameState.load().turn,
                          resolved=resolved,
                          freeAction=freeAction,
                          duelFree=freeDuelSearch,
                          hiddenCoords=hiddenCoords)
    basePlayer.queueAction(action)
    basePlayer.save()

    # If there are only two items found, we can move right to assigning
    # them. Otherwise, we need to prompt the player to discard an item.
    if resolved:
        lp = 0
        # If any of the found items are LP, separate them out.
        for foundItem in foundItems:
            if foundItem and foundItem.endswith("-lp"):
                foundLp = int(foundItem[:-3])
                lp += foundLp
        foundItems = [i for i in foundItems if (not i) or not i.endswith("-lp")]
        action.foundItems = foundItems
        action.lp = lp
        basePlayer.save()
        return search_finalize(userid=userid,
                               searchTile=searchTile,
                               foundItems=foundItems,
                               typeShard=typeShard,
                               lp=lp,
                               wildPoints=wildPoints,
                               hiddenCoords=hiddenCoords,
                               freeAction=freeAction)
    else:
        return search_create_buttons(foundItems, action.actionId)

def search_create_buttons(foundItems: list[str], actionId: str):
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
        itemButton = build_easy_button("searchitemselect",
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
    message = ("You found the following items in your search:\n"
               f"{itemString}\n\n"
               "You must discard one item. Which will you discard?")
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def search_remove_item(userid: str,
                       removedItem: str,
                       actionId: str):
    # Obtain the action matching the given actionId, and extract
    # information from it.
    basePlayer = BasePlayer.load(userid)
    try:
        searchAction = [a for a in basePlayer.queuedActions
                        if isinstance(a, SearchAction) and a.actionId == actionId][0]
    except IndexError:
        raise MissingSearchException(f"No SearchAction found with ID {actionId}.")
    searchCoords = searchAction.coords
    foundItems = searchAction.foundItems
    typeShard = searchAction.typeShard
    wildPoints = searchAction.wildPoints
    hiddenCoords = searchAction.hiddenCoords
    freeAction = searchAction.freeAction

    # Remove the removedItem from the foundItems, exactly once.
    finalFoundItems = []
    itemRemoved = False
    for item in foundItems:
        if not itemRemoved and item == removedItem:
            itemRemoved = True
        else:
            finalFoundItems.append(item)

    # If any of the found items are LP, separate them out.
    lp = 0
    for foundItem in finalFoundItems:
        if foundItem and foundItem.endswith("-lp"):
            foundLp = int(foundItem[:-3])
            lp += foundLp
    finalFoundItems = [i for i in finalFoundItems if (not i) or not i.endswith("-lp")]
    searchAction.lp = lp

    # Set the new item list in the action and resolve it.
    searchAction.foundItems = finalFoundItems
    searchAction.resolved = True
    basePlayer.save()

    # Send out the final message.
    searchTile = Tile.fromCoords(searchCoords)
    return search_finalize(userid=userid,
                           searchTile=searchTile,
                           foundItems=finalFoundItems,
                           typeShard=typeShard,
                           lp=lp,
                           wildPoints=wildPoints,
                           hiddenCoords=hiddenCoords,
                           freeAction=freeAction)

def search_finalize(userid: str,
                    searchTile: Tile,
                    foundItems: list[str],
                    typeShard: str,
                    lp: int,
                    wildPoints: int,
                    hiddenCoords: str,
                    freeAction: bool):
    # First off, if there are hidden coordinates listed here, mark
    # in the GameState that a hidden biome was discovered.
    if hiddenCoords:
        with GetStateLock(GAME_STATE_FILE):
            gameState = GameState.load()
            gameState.discoverHiddenBiome(hiddenCoords=hiddenCoords,
                                          userid=userid)
            gameState.save()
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

    bonusPoints = getBonuses(userid)
    bonusPointsMessage = ("." if bonusPoints == 0
                          else f", plus {bonusPoints} additional Wild Points for your explorer prowess!")
    freeActionMessage = ("" if not freeAction
                         else "\n\nDue to your skills as an explorer, this search did not cost you an action!")
    embedMessage = (f"While searching on {searchTile.getDisplayString()}, you found:\n\n"
                    f"{searchResultString}\n\n"
                    f"You gained 1 Bond level and {wildPoints} Wild Points{bonusPointsMessage}"
                    f"{freeActionMessage}")
    if hiddenCoords:
        hiddenTile = Tile.fromCoords(hiddenCoords).name
        hiddenMessage = ("\n\nAs you explored your surroundings, you found "
                         f"a secret area: the **{hiddenTile}**! As the discoverer "
                         "of this area, you may enter and exit it at no cost.")
        embedMessage += hiddenMessage
    successEmbed = Embed(title="Let's see what we dug up!",
                         description=embedMessage,
                         color=CardType.Explorer)
    successEmbed.set_thumbnail("https://static.wikia.nocookie.net/international-pokedex/images/2/24/Oran_Berry.png/revision/latest?cb=20190225125721")
    return {
        ReturnField.Embeds: [successEmbed]
    }
