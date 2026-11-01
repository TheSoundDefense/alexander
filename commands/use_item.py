from interactions import Embed

from coreclasses.Action import UseConsumableAction, UseTMAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from enums.items import ItemType
from enums.messages import CardType, ReturnField
from info.pokemon import MoveNameMap
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.message_utils import clean_and_split, error_embed

def use_tm_checks(userid: str, tmName: str, pkmnId: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err

    currentPlayer = CurrentPlayer.load(userid)
    if not currentPlayer.getItem(tmName):
        return False, ("You don't have that TM! How did you even get here? "
                       "Stop trying to use items you don't have!")
    try:
        pkmn = currentPlayer.getPokemon(pkmnId)
    except PokemonNotFoundException:
        return False, f"No Pokemon with ID {pkmnId} was found."
    moveName = tmName.replace("-tm","")
    if not pkmn.canLearn(moveName) and not moveName == 'tera-blast':
        return False, (f"{pkmn.speciesName} can't learn this move! "
                       "Use this TM on a different Pokemon.")
    if moveName in pkmn.moves:
        return False, (f"{pkmn.displayName} already knows this move! "
                       "Use this TM on a different Pokemon.")
    # Tera Blast can only be taught to starters and aces
    if moveName == 'tera-blast' and (not pkmn.starter and not pkmn.ace):
        return False, ("The Tera Blast TM can only be taught to Starters and Ace Pokemon.")
    return True, ''

def use_tm_backend(userid: str, tmName: str, pkmnId: str):
    ok, err = use_tm_checks(userid, tmName, pkmnId)
    if not ok:
        return error_embed(err)

    tmItem = Item(name=tmName, quantity=1)
    pkmn = CurrentPlayer.load(userid).getPokemon(pkmnId)
    pkmnName = pkmn.displayName
    action = UseTMAction(turn=GameState.load().turn,
                         tm=tmItem,
                         pkmnId=pkmnId,
                         pkmnName=pkmnName)
    basePlayer = BasePlayer.load(userid)
    basePlayer.queueAction(action)
    basePlayer.save()

    moveName = MoveNameMap[tmName.replace("-tm","")]
    sprite = pkmn.spriteImageUrl
    embed = Embed(title="Machine set!",
                  description=f"{pkmnName} learned {moveName}!",
                  color=CardType.Trainer)
    embed.set_thumbnail(sprite)
    return {ReturnField.Embeds: [embed]}

def use_consumable_checks(userid: str, consumable: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err

    currentPlayer = CurrentPlayer.load(userid)
    if not currentPlayer.getItem(consumable):
        return False, ("You don't have that item! How did you even get here? "
                       "Stop trying to use items you don't have!")
    # If the player has already used this item this turn, or the previous
    # turn, don't allow it to be used now.
    turn = GameState.load().turn
    if turn in currentPlayer.consumedItems:
        for consumedItem in currentPlayer.consumedItems[turn]:
            if consumedItem.name == consumable:
                itemName = ItemCatalog[consumable].displayName
                article = "an" if itemName.lower()[0] in ["a","e","i","o","u"] else "a"
                return False, (f"You already used {article} {itemName} this turn! "
                            "You won't get any benefit from using another.")
    if turn-1 in currentPlayer.consumedItems:
        for consumedItem in currentPlayer.consumedItems[turn-1]:
            if consumedItem.name == consumable:
                itemName = ItemCatalog[consumable].displayName
                article = "an" if itemName.lower()[0] in ["a","e","i","o","u"] else "a"
                return False, (f"You already used {article} {itemName} last turn! "
                            "You won't get any benefit from using another.")
    return True, ''

def use_consumable_backend(userid: str, consumable: str):
    ok, err = use_consumable_checks(userid, consumable)
    if not ok:
        return error_embed(err)

    item = Item(name=consumable, quantity=1)
    turn = GameState.load().turn
    action = UseConsumableAction(turn=turn,
                                 consumable=item)
    basePlayer = BasePlayer.load(userid)
    basePlayer.queueAction(action)
    basePlayer.save()

    embed = Embed(title="Mmm... tastes like victory!",
                  description=(f"You have consumed one {item.displayName}. "
                               f"It will start taking effect on turn {turn+1}, "
                               f"and expire at the end of turn {turn+2}."))
    return {ReturnField.Embeds: [embed]}

def tms4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item in currentPlayer.inventory:
        if ItemType.TM not in item.types:
            continue
        name = item.displayName
        value = item.name
        match_words = clean_and_split(item.displayName)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options

def consumables4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item in currentPlayer.inventory:
        if ItemType.Consumable not in item.types:
            continue
        name = item.displayName
        value = item.name
        match_words = clean_and_split(item.displayName)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options
