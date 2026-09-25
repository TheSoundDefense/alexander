from interactions import Embed

from coreclasses.Action import OpenPackAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item
from coreclasses.Player import BasePlayer, CurrentPlayer
from utils.item_utils import itemizeCards
from utils.message_utils import error_embed, CardType, ReturnField


def open_pack_backend(userid: str, draft_code: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    if currentPlayer.packsToOpen <= 0:
        return error_embed("You don't have any packs you can open! Go duel some more to earn some packs.")

    cards = itemizeCards(draft_code)
    if isinstance(cards, dict):  # If it's an error embed
        return cards

    # Create and queue the action
    action = OpenPackAction(cards=cards, turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    resembed = Embed(title="Snip",
                     description= (f"Marvel abounds. Look at all the new friends you've made!\n\n"
                                   f"{'\n'.join(card.card for card in cards)}\n\n"
                                   f"You have {currentPlayer.packsToOpen - 1} pack(s) left to open."),
                     color=CardType.Explorer)

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields
