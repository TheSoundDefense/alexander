from interactions import Embed

from coreclasses.Action import TradeAction, TradeReceiveAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from enums.messages import CardType, ReturnField
from enums.player import Currency
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.easy_button import build_easy_button
from utils.message_utils import clean_and_split, error_embed, PlayerMessage

def trade_pokemon_checks(userid: str, recipientId: str, pkmnId: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return False, err
    ok, err = execute_single_player_checks(recipientId, [])
    if not ok:
        return False, err
    ok, err = execute_single_player_checks(recipientId, [ActionGuard.MidAction()])
    if not ok:
        return False, ("The recipient is in the middle of something important! "
                       "Wait for them to finish their current action.")

    currentPlayer = CurrentPlayer.load(userid)
    try:
        pkmn = currentPlayer.getPokemon(pkmnId)
    except PokemonNotFoundException:
        return False, f"No Pokemon found with ID {pkmnId}."
    return True, ''

def trade_pokemon_backend(userid: str, recipientId: str, pkmnId: str):
    ok, err = trade_pokemon_checks(userid, recipientId, pkmnId)
    if not ok:
        return error_embed(err)

def trade_pokemon_confirmed(userid: str, recipientId: str, pkmnId: str):
    ok, err = trade_pokemon_checks(userid, recipientId, pkmnId)
    if not ok:
        return error_embed(err)

def trade_item_checks(userid: str, recipientId: str, itemName: str, quantity: int):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return False, err
    ok, err = execute_single_player_checks(recipientId, [])
    if not ok:
        return False, err
    ok, err = execute_single_player_checks(recipientId, [ActionGuard.MidAction()])
    if not ok:
        return False, ("The recipient is in the middle of something important! "
                       "Wait for them to finish their current action.")

    if quantity < 1:
        return False, "You need to trade at least one of something!"

    currentPlayer = CurrentPlayer.load(userid)
    ownedItem = currentPlayer.getItem(itemName)
    if not ownedItem or (ownedItem.quantity - ownedItem.untradeableQuantity) < quantity:
        return False, "You do not have enough of this item to trade!"
    return True, ''

def trade_item_backend(userid: str, recipientId: str, itemName: str, quantity: int):
    ok, err = trade_item_checks(userid, recipientId, itemName, quantity)
    if not ok:
        return error_embed(err)

    currentRecipient = CurrentPlayer.load(recipientId)
    recipientName = f"{currentRecipient.playerName} ({currentRecipient.discordName})"
    itemDisplayName = ItemCatalog[itemName].displayName
    normalizedItemName = itemName.replace("-","_")

    confText = (f"Are you sure you want to send {itemDisplayName} ({quantity}) "
                f"to {recipientName}? This cannot be undone.")
    confMessage = createConfirmationMessage("itemtradeconfirmation",
                                            confText,
                                            recipientId,
                                            normalizedItemName,
                                            str(quantity))
    return confMessage

def trade_item_confirmed(userid: str, recipientId: str, itemName: str, quantity: int):
    ok, err = trade_item_checks(userid, recipientId, itemName, quantity)
    if not ok:
        return error_embed(err)

    basePlayer = BasePlayer.load(userid)
    playerName = f"{basePlayer.playerName} ({basePlayer.discordName})"
    baseRecipient = BasePlayer.load(recipientId)
    recipientName = f"{baseRecipient.playerName} ({baseRecipient.discordName})"
    tradeItem = Item(itemName, quantity)

    tradeAction = TradeAction(turn=GameState.load().turn,
                              recipientId=recipientId,
                              recipientName=recipientName,
                              item=tradeItem)
    basePlayer.queueAction(tradeAction)

    tradeReceiveAction = TradeReceiveAction(turn=GameState.load().turn,
                                            senderId=userid,
                                            senderName=playerName,
                                            item=tradeItem)
    baseRecipient.queueAction(tradeReceiveAction)

    basePlayer.save()
    baseRecipient.save()

    recPronoun = "it" if quantity == 1 else "them"
    recipientEmbed = Embed(title=f"You received {tradeItem.displayName} ({quantity})!",
                           description=(f"{playerName} sent you {tradeItem.displayName} "
                                        f"({quantity})! Use {recPronoun} well!"),
                           color=CardType.Trainer)
    recMessage = PlayerMessage(playerId=recipientId,
                               playerEmbeds=[recipientEmbed])
    playerPronoun = "that" if quantity == 1 else "those"
    playerEmbed = Embed(title=f"You sent {tradeItem.displayName} ({quantity})!",
                        description=(f"You sent your {tradeItem.displayName} ({quantity}) "
                                     f"to {recipientName}. Hope you didn't need {playerPronoun}!"),
                        color=CardType.Trainer)

    return {
        ReturnField.Embeds: [playerEmbed],
        ReturnField.OtherPlayerMessages: [recMessage]
    }

def trade_money_checks(userid: str, recipientId: str, lp: int):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return False, err
    ok, err = execute_single_player_checks(recipientId, [])
    if not ok:
        return False, err
    ok, err = execute_single_player_checks(recipientId, [ActionGuard.MidAction()])
    if not ok:
        return False, ("The recipient is in the middle of something important! "
                       "Wait for them to finish their current action.")

    if lp < 1:
        return False, "You need to trade at least one LP!"

    currentPlayer = CurrentPlayer.load(userid)
    if currentPlayer.currency[Currency.LeaguePoints] < lp:
        return False, "You don't have that much money to trade!"

    return True, ''

def trade_money_backend(userid: str, recipientId: str, lp: int):
    ok, err = trade_money_checks(userid, recipientId, lp)
    if not ok:
        return error_embed(err)

    currentRecipient = CurrentPlayer.load(recipientId)
    recipientName = f"{currentRecipient.playerName} ({currentRecipient.discordName})"

    confText = (f"Are you sure you want to send {lp} LP "
                f"to {recipientName}? This cannot be undone.")
    confMessage = createConfirmationMessage("moneytradeconfirmation",
                                            confText,
                                            recipientId,
                                            str(lp))
    return confMessage

def trade_money_confirmed(userid: str, recipientId: str, lp: int):
    ok, err = trade_money_checks(userid, recipientId, lp)
    if not ok:
        return error_embed(err)

    basePlayer = BasePlayer.load(userid)
    playerName = f"{basePlayer.playerName} ({basePlayer.discordName})"
    baseRecipient = BasePlayer.load(recipientId)
    recipientName = f"{baseRecipient.playerName} ({baseRecipient.discordName})"

    tradeAction = TradeAction(turn=GameState.load().turn,
                              recipientId=recipientId,
                              recipientName=recipientName,
                              lp=lp)
    basePlayer.queueAction(tradeAction)

    tradeReceiveAction = TradeReceiveAction(turn=GameState.load().turn,
                                            senderId=userid,
                                            senderName=playerName,
                                            lp=lp)
    baseRecipient.queueAction(tradeReceiveAction)

    basePlayer.save()
    baseRecipient.save()

    recipientEmbed = Embed(title=f"You received {lp} LP!",
                           description=(f"{playerName} sent you {lp} LP! "
                                        "Don't spend it all in one place! "
                                        "Or do, if that's your thing."),
                           color=CardType.Trainer)
    recMessage = PlayerMessage(playerId=recipientId,
                               playerEmbeds=[recipientEmbed])
    playerEmbed = Embed(title=f"You sent {lp} LP!",
                        description=(f"You sent {lp} LP to {recipientName}. "
                                     "How charitable of you!"),
                        color=CardType.Trainer)

    return {
        ReturnField.Embeds: [playerEmbed],
        ReturnField.OtherPlayerMessages: [recMessage]
    }

def receive_pokemon_backend(userid: str):
    pass

def receive_pokemon_confirmed(userid: str):
    pass

def receive_pokemon_rejected(userid: str):
    pass

def tradeableitems4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item in currentPlayer.inventory:
        if item.name == "trading-card":
            continue
        tradeableQuantity = item.quantity - item.untradeableQuantity
        if tradeableQuantity <= 0:
            continue
        itemName = f"{item.displayName} ({tradeableQuantity})"
        value = item.name
        match_words = clean_and_split(item.displayName)
        options.append({
            "name": itemName,
            "value": value,
            "match_words": match_words
        })
    return options
