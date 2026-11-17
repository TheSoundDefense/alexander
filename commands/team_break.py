from interactions import Embed

from coreclasses.Action import OpenPackAction, PromotionDuelAction, RefundGimmickAction, SellCardAction, \
    UltraExpeditionAction, ExecutivePerkAction, UBRewardAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Tile import Tile, WorldMap
from enums.actions import ActionType
from enums.battle import ResultReport
from enums.player import BreakPromotionReq
from info.pokemon import legendaries, subLegendaries, mythicals
from info.professions import breakTitle
from info.shops import basic_ex_cards
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.confirmation import createConfirmationMessage
from utils.item_utils import itemizeCards, addItem2List
from utils.message_utils import error_embed, CardType, ReturnField, clean_and_split, PlayerMessage
from utils.registry import PlayerRegistry


def is_illegal_gimmick(card: str) -> bool:
    cardName = card.split(' | ')[0]
    if cardName.endswith(' ex'):
        if any(pokemon in cardName for pokemon in legendaries):
            return True
        if any(pokemon in cardName for pokemon in subLegendaries):
            return True
        if any(pokemon in cardName for pokemon in mythicals):
            return True
        if any(card in cardName for card in basic_ex_cards):
            return True
        if cardName.startswith('Mega '):
            return True
    if cardName.endswith('-EX'):
        return True
    if cardName.endswith(' V'):
        return True
    if cardName.endswith(' VMAX'):
        return True
    if cardName.endswith(' VSTAR'):
        return True
    if cardName.endswith(' V-UNION'):
        return True
    if cardName.endswith('-GX'):
        return True
    if cardName.endswith(' FB'):
        return True
    if cardName.endswith(' G'):
        return True
    if cardName.endswith(' GL'):
        return True
    if cardName.endswith(' E4'):
        return True
    if cardName.endswith(' C'):
        return True
    if cardName.endswith(' LV.X'):
        return True
    if cardName.endswith(' Star'):
        return True
    if cardName.endswith(' δ'):
        return True
    if cardName.endswith(' LEGEND'):
        return True
    if cardName.startswith('Shining '):
        return True
    if cardName.startswith('Radiant '):
        return True

    return False


def open_pack_backend(userid: str, draft_code: str, quantity: int = 1):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    # Make sure the quantity makes sense
    if quantity < 1:
        return error_embed(f"I'm ever so sorry, I'm afraid you can't open {quantity} packs.")

    playerPacks = currentPlayer.getItem('booster-pack')
    if playerPacks:
        playerPacksQ = playerPacks.quantity
    else:
        playerPacksQ = 0
    if playerPacksQ < quantity:
        return error_embed(f"You don't have enough packs you can open! You only have {playerPacksQ} packs. "
                           f"Go duel some more to earn some packs.")

    cards = itemizeCards(draft_code)
    if isinstance(cards, dict):  # If it's an error embed
        return cards

    # Create and queue the action
    action = OpenPackAction(cards=cards, turn=gamestate.turn, quantity=quantity)
    player.queueAction(action)
    player.save()

    cardsList_string = '\n'.join(card.card for card in cards)
    if len(cardsList_string) > 3900:
        cardsList_string = cardsList_string[:3900] + ("...\n\n"
                                                      "...You got a lot of cards.")
    resembed = Embed(title="Snip",
                     description= (f"You opened {quantity} packs!\n"
                                   f"Marvel abounds. Look at all the new friends you've made!\n\n"
                                   f"{cardsList_string}\n\n"
                                   f"You have {playerPacksQ - quantity} pack(s) left to open."),
                     color=CardType.Explorer)

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields


def executive_perk_backend(userid: str, draft_code: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    # Make sure they haven't already used this perk
    if currentPlayer.execPerkUsed:
        return error_embed("You've already used your Break Executive perk.")

    # Parse the cards
    cards = itemizeCards(draft_code, pack=False)
    if isinstance(cards, dict):  # If it's an error embed
        return cards

    # Make the cards untradeable
    for card in cards:
        card.untradeableQuantity = card.quantity

    # Make sure there's only one copy of each card
    for card in cards:
        if card.quantity != 1:
            return error_embed("You must select exactly one copy of every card.")

    # Make sure they've got the right number of cards (6)
    if len(cards) != 6:
        return error_embed(f"You selected {len(cards)} cards. You must select exactly 6.")

    # Create and queue the action
    action = ExecutivePerkAction(cards=cards, turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    cardsList_string = '\n'.join(card.card for card in cards)
    # Create an embed to show the user
    resembed = Embed(title=f"Here are your supplies, {breakTitle[player.teamBreakLevel]} {player.playerName}",
                     description= (f"As a privilege of your rank, you have been allowed to requisition "
                                   f"supplies from Team Break's ~~closet~~ armory.\n"
                                   f"You took the following:\n\n"
                                   f"{cardsList_string}\n\n"
                                   f"Your selection is being reviewed; if you took anything too valuable, you "
                                   f"may be asked to return it."),
                     color=CardType.Explorer)

    # Create an embed to report to the Break Admins what cards were gotten
    admembed = Embed(title=f"{breakTitle[player.teamBreakLevel]} {player.playerName} has used their Executive perk",
                     description= (f"As a privilege of their rank, {player.discordName} has been allowed "
                                   f"to requisition supplies from Team Break's ~~closet~~ armory.\n"
                                   f"They took the following:\n\n"
                                   f"{cardsList_string}"),
                     color=CardType.Explorer)
    card_urls = '\n'.join(card.cardInfoURL for card in cards)
    formattedAdminMessage = PlayerMessage(playerMessage=card_urls, playerEmbeds=[admembed])

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.BreakAdminMessages: [formattedAdminMessage]}

    return return_fields


def ultrabeast_reward_backend(userid: str, draft_code: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    # Make sure the reward is available
    if gamestate.ubProgress < 20:
        return error_embed(f"This isn't finished yet! You've just won {gamestate.ubProgress} of the 20 battles "
                           f"needed to get this reward.")

    # Make sure the ultra beast event's over
    if gamestate.turn < 17:
        return error_embed("The Ultra Beasts are still out there! Rewards will have to wait till later.")

    # Make sure they haven't already gotten this reward
    if currentPlayer.ubRewardUsed:
        return error_embed("You've already received your reward for fighting the Ultra Beasts.")

    # All Grunts get this reward
    if currentPlayer.teamBreakLevel < 4:
        return error_embed("You must be a Team Break Grunt to receive this reward.")

    # Parse the cards
    cards = itemizeCards(draft_code, pack=False)
    if isinstance(cards, dict):  # If it's an error embed
        return cards

    # Make sure there's only one copy of the card
    for card in cards:
        if card.quantity != 1:
            return error_embed("You must select exactly one copy of every card.")

    # Make sure they've got the right number of cards (1)
    if len(cards) != 1:
        return error_embed(f"You selected {len(cards)} cards. You must select exactly 1.")

    # Isolate the card and make it untradeable
    card = cards[0]
    card.untradeableQuantity = card.quantity

    # Create and queue the action
    action = UBRewardAction(card=card, turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    cardName = card.cardName
    if cardName.endswith('ex'):
        cardName = cardName[:-3]
    # Create an embed to show the user
    resembed = Embed(title=f"Just wanted to thank you, {player.playerName}",
                     description= (f"Wyatt takes you aside out of nowhere. With him is, to your surprise, a very "
                                   f"friendly-looking {cardName}.\n"
                                   f"He says he wants to thank you for your help with the Ultra Beasts. He met a "
                                   f"pokemon he thought you'd get on with, and figured he should introduce them.\n"
                                   f"He was right. You were dying to meet a Pokemon like {cardName}. "
                                   f"You and they are friends in record time.\n"
                                   f"...It's just a little creepy that he knew, is all. But that's alright."),
                     color=CardType.Explorer)
    resembed.set_thumbnail(card.cardImageURL)

    # Create an embed to report to the Break Admins what cards were gotten
    admembed = Embed(title=f"{player.playerName} ({player.discordName}) has received their Ultra Beast reward",
                     description= f"{player.discordName} has been given a {card.card} by Wyatt.",
                     color=CardType.Explorer)
    admembed.set_thumbnail(card.cardImageURL)
    formattedAdminMessage = PlayerMessage(playerEmbeds=[admembed])

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.BreakAdminMessages: [formattedAdminMessage]}

    return return_fields


def promotion_duel_backend(userid):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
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
    if any(action.actionType == ActionType.PromotionDuel for action in player.queuedActions):
        return error_embed(f"Cool it, Hot Wheels! You've already challenged an admin this turn. Don't try to hog "
                           f"their time, ya lousy {breakTitle[breakLevel]}.")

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


def refund_gimmick_cards_backend(userid: str, card1: str, card2: str, card3: str, card4: str) -> dict:
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)
    
    basePlayer = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()
    cards = [card1, card2, card3, card4]
    cardObjs = []
    for card in cards:
        cardObj = Item(name='trading-card', quantity=1, card=card)
        cardObjs = addItem2List(cardObjs, cardObj)

    # Make sure the player owns all these cards
    for card in cardObjs:
        playerQuant = currentPlayer.getCard(card.code).quantity
        if playerQuant < card.quantity:
            return error_embed(f"You tried to turn in {card.quantity} copies of {card.card}, "
                               f"but you only have {playerQuant}.")

    # Make sure these cards are all valid for turn-ins
    for card in cards:
        if not is_illegal_gimmick(card):
            return error_embed(f"{card} is not eligible to be turned in for an extra pack.")

    # Apply the action
    action = RefundGimmickAction(cards=cards,
                                 turn=gamestate.turn)
    basePlayer.queueAction(action)
    basePlayer.save()

    # Create an embed to report back to the user
    packsNow = 1
    playerPacks = currentPlayer.getItem('booster-pack')
    if playerPacks:
        packsNow += playerPacks.quantity
    resembed = Embed(title="Gather round, everyone",
                     description=f"You tell a story of great legends of the past and present. Pokemon so powerful, "
                                 f"their very presence shook the land itself. There's only a few children and "
                                 f"Pokemon listening at first, but as the story develops, so does your audience. "
                                 f"By the time you're finished, a sizeable crowd is listening to you, eager to "
                                 f"get to know you.\n\n"
                                 f"You traded in:\n"
                                 f"{'\n'.join(cards)}\n\n"
                                 f"You got a booster pack!\n"
                                 f"You now have {packsNow} booster packs.",
                     color=CardType.Trainer)
    resembed.set_thumbnail('https://media.discordapp.net/attachments/1457436938456928431/1561800249582948572/'
                           'image.psd38.png?ex=6ad7ab54&is=6ad659d4&hm=5b1da482f530186b9704d3d67ba63594751dee'
                           'e0b8b1a1a1876e84f1e7019521&=&format=webp&quality=lossless')

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields


def view_card_backend(card) -> dict:
    cardObj = Item(name='trading-card', quantity=1, card=card)
    return_fields = {ReturnField.Message: cardObj.cardImageURL}
    return return_fields


def sell_card_backend(userid: str, card: str, quantity: int = 1) -> dict:
    basePlayer = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    # Make sure the player actually owns this card
    ownedCard = [item for item in currentPlayer.inventory if item.card == card]
    if not ownedCard:
        return error_embed(f"You don't seem to have a card called {card} in your inventory")

    # Make sure the player has enough instances of this card
    ownedCard = ownedCard[0]
    if ownedCard.quantity - ownedCard.untradeableQuantity < quantity:
        return error_embed(f"You tried to sell {quantity} {'copy' if quantity == 1 else 'copies'} of {card}, "
                           f"but you only have {ownedCard.quantity} in your inventory"
                           f"{f", and {ownedCard.untradeableQuantity} of them are untradeable" 
                           if ownedCard.untradeableQuantity else ''}.")

    # Apply the action to the player
    action = SellCardAction(card=card, quantity=quantity, turn=gamestate.turn)
    basePlayer.queueAction(action)
    basePlayer.save()

    # Create an embed to send back to the user
    embed = Embed(title="Card sold successfully",
                  description=f"You sold {quantity} {'copy' if quantity == 1 else 'copies'} of {card}. "
                              f"Just like that, you're {quantity*10} LP richer.",
                  color=CardType.Trainer)

    return_fields = {ReturnField.Embeds: embed}
    return return_fields


def ultra_expedition_checks(userid):
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction,
                                                    ActionGuard.ActionsRemaining,
                                                    ActionGuard.IllegalInSummer])
    if not ok:
        return False, err

    # Make sure the player is in the right spot
    if not currentPlayer.currentTile.getCoordsString() in gamestate.ubLocations:
        return False, "You look around for any oddities...\nEverything's normal here."

    # Make sure the player has one movement left
    if currentPlayer.totalMovement < 1:
        return False, "You don't have enough movement. Jumping into the Ultra Wormhole requires one movement."

    # Make sure the event is active
    if not (13 <= GameState.load().turn <= 16):
        return False, "Wormhole? What wormhole? There's no Ultra Beast event active."

    return True, ""


def ultra_expedition_backend(userid: str) -> dict:
    ok, err = ultra_expedition_checks(userid)
    if not ok:
        return error_embed(err)

    challengeCoords = CurrentPlayer.load(userid).currentTile.getCoordsString()
    normalizedCoords = challengeCoords.replace(",","__").replace("-","_")

    confText = ("Reality lays rent before you. Will you enter the wound's maw, severing all connection to "
                "this world until you can find your way back?")
    message = createConfirmationMessage("ultraexpeditionconfirmation",
                                        confText,
                                        normalizedCoords)

    return message

def ultra_expedition_confirmed(userid: str, challengeCoords: str):
    ok, err = ultra_expedition_checks(userid)
    if not ok:
        return error_embed(err)

    basePlayer = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # Figure out what tile the user is on
    tile = Tile.fromCoords(challengeCoords)
    if tile != currentPlayer.currentTile:
        return error_embed("You seem to have moved since attempting this "
                           "expedition action. The expedition has been "
                           "cancelled.")

    # Apply the action to the player
    action = UltraExpeditionAction(turn=gamestate.turn)
    basePlayer.queueAction(action)
    basePlayer.save()

    # Create an embed to send back to the user
    resembed = Embed(title="Oh my... what's this?",
                     description="It's like a tube, or a long funnel. It's like a crack in space.\n"
                                 "It looks *really* dangerous, but that's not about to "
                                 "stop you or your friends and partners.\n"
                                 "You step forward and land in a dense, untamed wilderness...\n\n"
                                 "You've entered the Ultra Jungle. The admins have been notified.",
                     color=CardType.Battle)
    resembed.set_thumbnail("https://media.discordapp.net/attachments/1457436938456928431/1568510141370736700/"
                           "image.psd41.png?ex=6af01467&is=6aeec2e7&hm=a1f63c9e6a6864fec1480a7ea8868b7fd09afa"
                           "b6ce8973935fa1b96f442a9725&=&format=webp&quality=lossless")

    # Create an announcement to be sent to the break admins
    adminembed = Embed(title="Ultra wormhole breached",
                       description=f"It's turn {gamestate.turn} and {basePlayer.playerName} ({basePlayer.discordName}) "
                                   f"has entered the Ultra Jungle. Their moves have been locked until they're "
                                   f"processed.",
                       color=CardType.Trainer)
    formattedAdminEmbed = PlayerMessage(playerEmbeds=[adminembed])

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.BreakAdminMessages: [formattedAdminEmbed]}
    return return_fields


def complete_ultra_expedition_backend(userid: str, actionId: str, success: bool) -> dict:
        player = BasePlayer.load(userid)
        currentPlayer = CurrentPlayer.load(userid)
        gamestate = GameState.load()

        # Check to make sure the actionId actually matches an action on the user's card
        action = player.getActionById(actionId)
        if not action:
            return error_embed(f"Expedition not found:\n"
                               f"We couldn't find an action with ID {actionId} on {player.discordName}'s card.")

        # If they won, add to the victory tally
        if not action.resolved and success:
            gamestate.ubProgress += 1

        # Flip the action's result depending on how the trainer did
        action.resolved = True
        if success:
            action.result = ResultReport.Win
        else:
            action.result = ResultReport.Loss

        player.save()
        gamestate.save()

        # Make an embed for the admin
        if success:
            description = (f"And so {player.playerName} emerges victorious from the wormhole.\n"
                           f"Thank you for your hard work! This event is only possible thanks to you <3")
        else:
            description = (f"{player.playerName} made it out of the Ultra Jungle... barely, with "
                           f"their tail tucked between their legs.")
        leader_embed = Embed(title="Result recorded",
                             description=description,
                             color=CardType.Trainer)

        # Make an embed for the challenger
        cardsGained = 2
        if currentPlayer.teamBreakLevel >= 3:
            cardsGained = 3
        if success:
            description = ("It took hard work, luck, and maybe a little bit of trauma, but you beat off the Ultra "
                           "Beasts you found in the Ultra Jungle. Now you leave that terrible place victorious and "
                           "surrounded by new friends you found in the jungle!")
            progress_string = "\nSomehow, you feel something indescribable give way slightly..."
        else:
            description = ("You couldn't beat the Ultra Beast threat, but you did manage to make it out "
                           "mostly unharmed while protecting some new friends you found in the jungle.")
            progress_string = ''
        player_embed = Embed(title="And so you made it out of the Ultra Jungle",
                                 description=f"{description}\n"
                                             f"You got 250 LP!\n"
                                             f"You got {cardsGained} booster packs!"
                                             f"{progress_string}",
                                 color=CardType.Trainer)
        player_embed.set_thumbnail("https://media.discordapp.net/attachments/1457436938456928431/1568512686625529927/"
                                   "image.psd42.png?ex=6af016c6&is=6aeec546&hm=3a9c023fcc7d6adac5ffad6380f998a61409bb"
                                   "2463b08888a6c6d760a5c417d2&=&format=webp&quality=lossless")
        player_message = PlayerMessage(playerId=player.discordId, playerEmbeds=[player_embed])

        return_fields = {ReturnField.Embeds: leader_embed,
                         ReturnField.OtherPlayerMessages: [player_message]}

        return return_fields


def move_ultra_beasts_backend(oldCoords: str, newCoords: str) -> dict:
    gamestate = GameState.load()

    # Make sure the coordinates are valid
    if not newCoords in WorldMap:
        return error_embed(f"{newCoords} is not a valid set of coordinates.")

    gamestate.ubLocations.remove(oldCoords)
    gamestate.ubLocations.append(newCoords)
    gamestate.save()

    resembed = Embed(title="Ultra Beasts Moved",
                         description=f"Who can understand the workings of Ultra Wormholes? One way or another, the "
                                     f"wormhole at {Tile.fromCoords(oldCoords).getDisplayString()} "
                                     f"has moved to {Tile.fromCoords(newCoords).getDisplayString()}.",
                         color=CardType.Trainer)

    return_fields = {ReturnField.Embeds: resembed}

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


def ownedCards4autocomplete(userid: str, gimmicksOnly: bool = False):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item in currentPlayer.inventory:
        if item.name != "trading-card":
            continue
        if gimmicksOnly and not is_illegal_gimmick(item.card):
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

def ultraExpeditions4autocomplete() -> list[dict]:
    registry = PlayerRegistry.load()
    options = []
    processedOptions = []
    for userid, _ in registry:
        player = BasePlayer.load(userid)
        expeditionActions = [action for action in player.queuedActions if action.actionType == ActionType.UltraExpedition]
        if not expeditionActions:
            continue
        for i, action in enumerate(expeditionActions, 1):
            name = f"{player.playerName} ({player.discordName}) Expedition {i}"
            value = player.discordId
            if not action.resolved:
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

def ubLocations4autocomplete() -> list[dict]:
    options = [{'name': Tile.fromCoords(tile).getDisplayString(),
                'value': tile,
                'match_words': clean_and_split(Tile.fromCoords(tile).getDisplayString())}
               for tile in GameState.load().ubLocations]
    return options
