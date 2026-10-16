from interactions import Embed

from coreclasses.Action import OpenPackAction, PromotionDuelAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item
from coreclasses.Player import BasePlayer, CurrentPlayer
from enums.actions import ActionType
from enums.battle import ResultReport
from enums.player import BreakPromotionReq
from info.professions import breakTitle
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.item_utils import itemizeCards
from utils.message_utils import error_embed, CardType, ReturnField, clean_and_split, PlayerMessage
from utils.registry import PlayerRegistry


def open_pack_backend(userid: str, draft_code: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    if not currentPlayer.getItem('booster-pack'):
        return error_embed("You don't have any packs you can open! Go duel some more to earn some packs.")

    cards = itemizeCards(draft_code)
    if isinstance(cards, dict):  # If it's an error embed
        return cards

    # Create and queue the action
    action = OpenPackAction(cards=cards, turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    playerPacks = currentPlayer.getItem('booster-pack')
    if playerPacks:
        playerPacks = playerPacks.quantity
    else:
        playerPacks = 0
    resembed = Embed(title="Snip",
                     description= (f"Marvel abounds. Look at all the new friends you've made!\n\n"
                                   f"{'\n'.join(card.card for card in cards)}\n\n"
                                   f"You have {playerPacks - 1} pack(s) left to open."),
                     color=CardType.Explorer)

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields


def promotion_duel_backend(userid):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return error_embed(err)

    # Make sure the user has enough packs to water
    breakLevel = currentPlayer.teamBreakLevel
    wager = breakLevel - 1
    promotionName = breakTitle[breakLevel + 1]
    playerPacks = currentPlayer.getItem('booster-pack')
    if playerPacks:
        playerPacks = playerPacks.quantity
    else:
        playerPacks = 0
    if playerPacks < wager:
        return error_embed(f"You don't have enough packs to wager on this promotion duel! Your promotion to "
                           f"{promotionName} requires that you put {wager} packs on the line, and you "
                           f"{"don't have a single one" if playerPacks == 0
                           else "only have " + str(playerPacks)}.")

    # Make sure the player is at least level 3
    if currentPlayer.teamBreakLevel < 3:
        return error_embed("You're not ready for an admin yet! Get to Team Break level 3 first.")

    # Make sure the player isn't already max level
    if breakLevel >= 8:
        return error_embed("You're already the boss, the fattest of cats! Just kick back, smoke your candy "
                           "cigar, and enjoy the chaos.")

    # Warn the player off if they have a pending challenge against this gym leader
    if any(action.actionType == ActionType.PromotionDuel and action.result == ResultReport.Unreported
           for action in player.queuedActions):
        return error_embed(f"Cool it, Hot Wheels! You've already challenged an admin. *Wait* for them to attend "
                           f"to you, ya lousy {breakTitle[breakLevel]}.")

    # Create a ChallengeAction and add it to the player's queue
    action = PromotionDuelAction(promotion=BreakPromotionReq(breakLevel + 1),
                                 result=ResultReport.Unreported,
                                 turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    # Create an embed to send back to the user
    resembed = Embed(title="The admins have their eyes on you",
                     description=f"You've caught an admin's attention -- now show them what you've got, and they "
                                 f"might just decide you deserve to be a {promotionName}.",
                     color=CardType.Trainer)
    resembed.set_thumbnail('https://www.startpage.com/av/proxy-image?piurl=https%3A%2F%2Fwww.pokemoncenter.com'
                           '%2Fimages%2FDAMRoot%2FHigh%2F10013%2FP10539_701E13600_06.jpg&sp=1791521954Tdf931db'
                           '9a217194577003234209094abffdfa1f7197aa75a09c4bd297ed2265c')

    # Make an embed to send to the Break admins
    trainer_string = f"{player.playerName} ({player.discordName})"
    leader_embed = Embed(title="Break challenge alert",
                         description=f"Break's over Breakies -- a new challenger approaches!\n"
                                     f"{trainer_string} wants to take you on for their promotion to "
                                     f"Break level {breakLevel + 1}: {promotionName}.",
                         color=CardType.Battle)
    leader_message = PlayerMessage(playerEmbeds=[leader_embed])

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.BreakAdminMessages: [leader_message]}

    return return_fields


def complete_promotion_duel_backend(challengeId: str, success: bool):
    actionId, userid = challengeId.split(' | ')
    player = BasePlayer.load(userid)

    # Check to make sure the user actually signed up for a promotion duel this turn
    if not any(action.actionType == ActionType.PromotionDuel for action in player.queuedActions):
        return error_embed(f"{player.playerName} hasn't requested a promotion duel this turn.")

    # Make sure the action actually exists in the player's action queue
    if not any(action.actionId == actionId for action in player.queuedActions):
        return error_embed(f"Error: the action corresponding to this promotion duel for "
                           f"{player.playerName}/{player.discordName} (actionId {actionId} was not found. "
                           f"Please contact a bot dev.")

    # Fetch the action from the actionqueue
    action = [action for action in player.queuedActions if action.actionId == actionId][0]

    # Flip the action's result depending on how the trainer did
    if success:
        action.result = ResultReport.Win
    else:
        action.result = ResultReport.Loss

    # Save the adjusted PromotionDuelAction
    player.save()

    # Make an embed for the admin
    if success:
        leader_embed = Embed(title="Result recorded",
                             description=f"You have promoted {player.playerName} ({player.discordName}) to "
                                         f"{breakTitle[action.promotion.value]}.",
                             color=CardType.Trainer)
    else:
        leader_embed = Embed(title="Result recorded",
                             description=f"{player.playerName} did not earn promotion to "
                                         f"{breakTitle[action.promotion.value]} this day.",
                             color=CardType.Trainer)

    # Make an embed for the challenger
    if success:
        challenger_embed = Embed(title=f"Hello, {breakTitle[action.promotion.value]} {player.playerName}",
                                 description=f"Congratulations! By challenging a Team Break admin and gaining their "
                                             f"approval, you've earned yourself a promotion.\n\n"
                                             f"You are now Team Break level {action.promotion.value}: "
                                             f"{breakTitle[action.promotion.value]}!",
                                 color=CardType.Trainer)
    else:
        challenger_embed = Embed(title="You lost",
                                 description=f"The Team Break admin you challenged was not impressed and decided "
                                             f"you weren't ready to be a {breakTitle[action.promotion.value]}. "
                                             f"Yet. Gather new friends and run it back!",
                                 color=CardType.Trainer)
    challenger_message = PlayerMessage(playerId=player.discordId, playerEmbeds=[challenger_embed])

    return_fields = {ReturnField.Embeds: leader_embed,
                     ReturnField.OtherPlayerMessages: [challenger_message]}

    return return_fields


def view_card_backend(card) -> dict:
    cardObj = Item(name='trading-card', quantity=1, card=card)
    return_fields = {ReturnField.Message: cardObj.cardImageURL}
    return return_fields


def breakchallengers4autocomplete() -> list[dict]:
    registry = PlayerRegistry.load()
    options = []
    processedOptions = []
    for userid, _ in registry:
        player = BasePlayer.load(userid)
        if not any(action.actionType == ActionType.PromotionDuel for action in player.queuedActions):
            continue
        for action in player.queuedActions:
            if action.actionType != ActionType.PromotionDuel:
                continue
            levelText = f"Promotion to Break level {action.promotion.value}: {breakTitle[action.promotion.value]}"
            name = f"{player.playerName} ({player.discordName}) - {levelText}"
            value = player.discordId
            if action.result == ResultReport.Unreported:
                options.append({
                    "name": name,
                    "value": action.actionId + ' | ' + value,
                    "match_words": [value] + clean_and_split(name)
                })
            else:  # Putting completed challenges at the bottom of the list
                processedOptions.append({
                    "name": name + " [processed]",
                    "value": action.actionId + ' | ' + value,
                    "match_words": [value] + clean_and_split(name) + ['processed']
                })
    return options + processedOptions


def ownedCards4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item in currentPlayer.inventory:
        if item.name != "trading-card":
            continue
        itemName = f"{item.displayName} ({item.quantity})"
        value = item.card
        match_words = clean_and_split(item.displayName)
        options.append({
            "name": itemName,
            "value": value,
            "match_words": match_words
        })
    return options
