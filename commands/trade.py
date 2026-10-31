from interactions import Embed, spread_to_rows

from coreclasses.Action import TradeAction, TradeReceiveAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from coreclasses.Pokemon import Pokemon
from enums.actions import ActionType
from enums.items import ItemType
from enums.messages import CardType, ReturnField
from enums.player import Currency
from enums.pokemon import PkmnRegStatus
from enums.world import Terrain
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.easy_button import build_easy_button
from utils.message_utils import clean_and_split, error_embed, PlayerMessage

def trade_pokemon_checks(userid: str, recipientId: str, pkmnId: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err
    ok, err = execute_single_player_checks(recipientId, [])
    if not ok:
        return False, err
    ok, err = execute_single_player_checks(recipientId, [ActionGuard.MidAction(exceptFor=ActionType.TradeReceive)])
    if not ok:
        return False, ("The recipient is in the middle of something important! "
                       "Wait for them to finish their current action.")

    currentPlayer = CurrentPlayer.load(userid)
    try:
        pkmn = currentPlayer.getPokemon(pkmnId)
    except PokemonNotFoundException:
        return False, f"No Pokemon found with ID {pkmnId}."
    if currentPlayer.currentTile.terrain not in (Terrain.City, Terrain.Town):
        return False, ("You can only trade Pokemon if you are in "
                       "a city or town!")

    if pkmn.registration != PkmnRegStatus.Trade:
        return False, "This Pokemon has not been marked as a Trade Pokemon!"

    baseRecipient = BasePlayer.load(recipientId)
    if pkmn.originalTrainer == baseRecipient.playerName:
        return False, "A Pokemon cannot be traded back to its original trainer!"

    currentRecipient = CurrentPlayer.load(recipientId)
    if currentRecipient.currentTile.terrain not in (Terrain.City, Terrain.Town):
        return False, ("You can only trade Pokemon with people who are in "
                       "a city or town!")
    return True, ''

def trade_pokemon_backend(userid: str, recipientId: str, pkmnId: str):
    ok, err = trade_pokemon_checks(userid, recipientId, pkmnId)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = currentPlayer.getPokemon(pkmnId)
    currentRecipient = CurrentPlayer.load(recipientId)
    recipientName = f"{currentRecipient.playerName} ({currentRecipient.discordName})"
    pkmnDisplayName = pkmn.displayName
    normalizedPkmnId = pkmnId.replace("-","_")

    confText = (f"Are you sure you want to send {pkmnDisplayName} "
                f"to {recipientName}? This cannot be undone unless "
                f"{recipientName} rejects the trade.")
    confMessage = createConfirmationMessage("pokemontradeconfirmation",
                                            confText,
                                            recipientId,
                                            normalizedPkmnId)
    return confMessage

def trade_pokemon_confirmed(userid: str, recipientId: str, pkmnId: str):
    ok, err = trade_pokemon_checks(userid, recipientId, pkmnId)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = Pokemon.fromJson(currentPlayer.getPokemon(pkmnId).toJson())
    basePlayer = BasePlayer.load(userid)
    playerName = f"{basePlayer.playerName} ({basePlayer.discordName})"
    baseRecipient = BasePlayer.load(recipientId)
    recipientName = f"{baseRecipient.playerName} ({baseRecipient.discordName})"

    tradeAction = TradeAction(turn=GameState.load().turn,
                              recipientId=recipientId,
                              recipientName=recipientName,
                              pokemon=pkmn)
    basePlayer.queueAction(tradeAction)

    tradeReceiveAction = TradeReceiveAction(turn=GameState.load().turn,
                                            senderId=userid,
                                            senderName=playerName,
                                            pokemon=pkmn,
                                            resolved=False)
    baseRecipient.queueAction(tradeReceiveAction)

    basePlayer.save()
    baseRecipient.save()

    recipientMessage = receive_pokemon_backend(recipientId, tradeReceiveAction.actionId)
    recMessage = PlayerMessage(playerId=recipientId,
                               playerMessage=recipientMessage[ReturnField.Message],
                               playerComponents=recipientMessage[ReturnField.Components])
    playerEmbed = Embed(title=f"You sent {pkmn.displayName} to {recipientName}!",
                        description=(f"Here's hoping that {pkmn.displayName} becomes a "
                                     "valuable member of their team! What a nice thing for "
                                     "you to do. Pat yourself on the back."),
                        color=CardType.Trainer)

    return {
        ReturnField.Embeds: [playerEmbed],
        ReturnField.OtherPlayerMessages: [recMessage]
    }

def trade_item_checks(userid: str, recipientId: str, itemName: str, quantity: int):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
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

    itemTypes = ItemCatalog[itemName].types
    if ItemType.Untradeable in itemTypes:
        return False, "This is not an item that can be traded!"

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

def trade_card_checks(userid: str, recipientId: str, cardId: str, quantity: int):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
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
    ownedItem = currentPlayer.getCard(cardId)
    if not ownedItem or (ownedItem.quantity - ownedItem.untradeableQuantity) < quantity:
        return False, "You do not have enough of this item to trade!"
    return True, ''

def trade_card_backend(userid: str, recipientId: str, cardId: str, quantity: int):
    ok, err = trade_card_checks(userid, recipientId, cardId, quantity)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    currentRecipient = CurrentPlayer.load(recipientId)
    recipientName = f"{currentRecipient.playerName} ({currentRecipient.discordName})"
    cardDisplayName = currentPlayer.getCard(cardId).card
    normalizedCardId = cardId.replace("-","_")

    confText = (f"Are you sure you want to send {cardDisplayName} ({quantity}) "
                f"to {recipientName}? This cannot be undone.")
    confMessage = createConfirmationMessage("cardtradeconfirmation",
                                            confText,
                                            recipientId,
                                            normalizedCardId,
                                            str(quantity))
    return confMessage

def trade_card_confirmed(userid: str, recipientId: str, cardId: str, quantity: int):
    ok, err = trade_card_checks(userid, recipientId, cardId, quantity)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    basePlayer = BasePlayer.load(userid)
    playerName = f"{basePlayer.playerName} ({basePlayer.discordName})"
    baseRecipient = BasePlayer.load(recipientId)
    recipientName = f"{baseRecipient.playerName} ({baseRecipient.discordName})"
    tradeCard = Item.fromJson(currentPlayer.getCard(cardId).toJson())
    tradeCard.setQuantity(quantity)

    tradeAction = TradeAction(turn=GameState.load().turn,
                              recipientId=recipientId,
                              recipientName=recipientName,
                              item=tradeCard)
    basePlayer.queueAction(tradeAction)

    tradeReceiveAction = TradeReceiveAction(turn=GameState.load().turn,
                                            senderId=userid,
                                            senderName=playerName,
                                            item=tradeCard)
    baseRecipient.queueAction(tradeReceiveAction)

    basePlayer.save()
    baseRecipient.save()

    recPronoun = "it" if quantity == 1 else "them"
    recipientEmbed = Embed(title=f"You received {tradeCard.displayName} ({quantity})!",
                           description=(f"{playerName} sent you {tradeCard.displayName} "
                                        f"({quantity})! Use {recPronoun} well!"),
                           color=CardType.Trainer)
    recMessage = PlayerMessage(playerId=recipientId,
                               playerEmbeds=[recipientEmbed])
    playerPronoun = "that" if quantity == 1 else "those"
    playerEmbed = Embed(title=f"You sent {tradeCard.displayName} ({quantity})!",
                        description=(f"You sent your {tradeCard.displayName} ({quantity}) "
                                     f"to {recipientName}. Hope you didn't need {playerPronoun}!"),
                        color=CardType.Trainer)

    return {
        ReturnField.Embeds: [playerEmbed],
        ReturnField.OtherPlayerMessages: [recMessage]
    }

def trade_money_checks(userid: str, recipientId: str, lp: int):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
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

def receive_pokemon_checks(userid: str, actionId: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.AppliesAction])
    if not ok:
        return False, err
    basePlayer = BasePlayer.load(userid)
    try:
        receiveAction: TradeReceiveAction = [a for a in basePlayer.queuedActions
                                             if a.actionId == actionId][0]
    except IndexError:
        return False, (f"Trade with action ID {actionId} not found.")
    if receiveAction.resolved:
        return False, ("This trade is no longer active. You may have "
                       "already accepted or rejected it.")
    return True, ''


def receive_pokemon_backend(userid: str, actionId: str):
    ok, err = receive_pokemon_checks(userid, actionId)
    if not ok:
        return error_embed(err)

    basePlayer = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    receiveAction: TradeReceiveAction = [a for a in basePlayer.queuedActions
                                         if a.actionId == actionId][0]
    playerTypes = currentPlayer.types
    pkmn = receiveAction.pokemon
    pokemonTypes = pkmn.getAllTypes()
    canBattle = False
    for energyType in pokemonTypes:
        if energyType in playerTypes:
            canBattle = True
            break
    normalizedActionId = actionId.replace("-","_")

    typeString = ""
    if not canBattle:
        addTypeString = ""
        if len(playerTypes) == 1:
            addTypeString = (" If you want to accept it as a Battle "
                             "Pokemon, declare your second specialization "
                             "with the `add_second_specialization` command, then "
                             "ask the sender to send this Pokemon again.")
        typeString = ("Because you do not share any types with this "
                      "Pokemon, you can only accept it as a Utility "
                      f"Pokemon.{addTypeString}\n\n")
    recMessage = (f"You've received a {pkmn.speciesName} from "
                  f"{receiveAction.senderName}!\n\n{typeString}"
                  "Would you like to accept this Pokemon?")

    buttons = []
    if canBattle:
        buttons.append(build_easy_button("pokemontradeaccept",
                                         "Accept as Battle Pokemon",
                                         normalizedActionId,
                                         PkmnRegStatus.Battle.value))
    buttons.append(build_easy_button("pokemontradeaccept",
                                     "Accept as Utility Pokemon",
                                     normalizedActionId,
                                     PkmnRegStatus.Utility.value))
    buttons.append(build_easy_button("pokemontradereject",
                                     "Reject trade",
                                     normalizedActionId))

    return {
        ReturnField.Message: recMessage,
        ReturnField.Components: spread_to_rows(*buttons)
    }

def receive_pokemon_confirmed(userid: str, actionId: str, regStatus: str):
    ok, err = receive_pokemon_checks(userid, actionId)
    if not ok:
        return error_embed(err)
    
    basePlayer = BasePlayer.load(userid)
    receiveAction: TradeReceiveAction = [a for a in basePlayer.queuedActions
                                         if a.actionId == actionId][0]
    regStatus = PkmnRegStatus(regStatus)

    # Assign the registration status, and resolve the action.
    pkmn = receiveAction.pokemon
    pkmn.registration = regStatus
    receiveAction.resolved = True
    basePlayer.save()

    embed = Embed(title=f"You accepted a {pkmn.speciesName}!",
                  description=(f"Thanks to {receiveAction.senderName}, you are "
                               f"now the proud owner of a {pkmn.speciesName}. "
                               "May they serve you well on your journey through "
                               "the land of Laurum!"),
                  color=CardType.Trainer)
    return {ReturnField.Embeds: [embed]}

def receive_pokemon_rejected(userid: str, actionId: str):
    ok, err = receive_pokemon_checks(userid, actionId)
    if not ok:
        return error_embed(err)

    basePlayer = BasePlayer.load(userid)
    receiveAction: TradeReceiveAction = [a for a in basePlayer.queuedActions
                                         if a.actionId == actionId][0]
    senderId = receiveAction.senderId
    pkmn = receiveAction.pokemon

    # Remove the action from this player.
    basePlayer.queuedActions = [a for a in basePlayer.queuedActions
                                if a.actionId != actionId]
    # Remove this action from the sender.
    baseSender = BasePlayer.load(senderId)
    baseSender.queuedActions = [a for a in baseSender.queuedActions
                                if not isinstance(a, TradeAction)
                                or not a.pokemon
                                or a.pokemon.id != pkmn.id]
    basePlayer.save()
    baseSender.save()

    # Send a message to the sender.
    senderEmbed = Embed(title="Your trade was rejected.",
                        description=(f"{basePlayer.playerName} has decided not "
                                     f"to accept your generous gift of a {pkmn.speciesName}. "
                                     "It has been returned to you."),
                        color=CardType.Trainer)
    senderMessage = PlayerMessage(playerId=senderId,
                                  playerEmbeds=[senderEmbed])

    # Send a message to this player.
    playerMessage = "You have rejected this trade."
    return {
        ReturnField.Message: playerMessage,
        ReturnField.OtherPlayerMessages: [senderMessage]
    }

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

def tradeablecards4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item in currentPlayer.inventory:
        if item.name != "trading-card":
            continue
        tradeableQuantity = item.quantity - item.untradeableQuantity
        if tradeableQuantity <= 0:
            continue
        itemName = f"{item.displayName} ({tradeableQuantity})"
        value = item.code
        match_words = clean_and_split(item.displayName)
        options.append({
            "name": itemName,
            "value": value,
            "match_words": match_words
        })
    return options

def tradeablepkmn4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for pkmn in currentPlayer.tradePokemon:
        pkmnInfo = pkmn.detailsString
        name = pkmnInfo
        value = pkmn.id
        match_words = clean_and_split(pkmnInfo)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options

def receivedtrades4autocomplete(userid: str):
    basePlayer = BasePlayer.load(userid)
    options = []
    for action in basePlayer.queuedActions:
        if not isinstance(action, TradeReceiveAction):
            continue
        if not action.pokemon:
            continue
        if action.resolved:
            continue
        pkmn = action.pokemon
        sender = action.senderName
        name = f"{pkmn.displayName} (from {sender})"
        value = action.actionId
        match_words = clean_and_split(name)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options
