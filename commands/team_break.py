from interactions import Embed

from coreclasses.Action import OpenPackAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item
from coreclasses.Player import BasePlayer, CurrentPlayer
from utils.message_utils import error_embed, CardType, ReturnField

def open_pack_backend(userid: str, draft_code: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    if currentPlayer.packsToOpen <= 0:
        return error_embed("You don't have any packs you can open! Go duel some more to earn some packs.")

    # Create the cards based on the draft code exported from the simulation website
    if draft_code.startswith('// PokemonCard.io Draft List'):  # for if exported as "Text"
        cards = draft_code.split('\n')[1:]  # split string into cards, remove initial formatting
        cards = [card.split(' ') for card in cards]
        cards = [Item(name='trading-card', quantity=int(card[0]), card=' | '.join([' '.join(card[1:-1]), card[-1]])) for card in cards]
    elif draft_code.startswith('["Exported from https://pokemoncard.io"'):
        return error_embed("Please use the `Text` export method.")
    # # Commented out because this other export method doesn't give card names and I can't figure out an easy way to scrape them
    #     cards = draft_code.split('","')[1:]  # split string into cards, remove initial formatting
    #     cards[-1] = cards[-1][:-2]  # remove some formatting from the end of the last card
    #     cards = [Item(name='tcg-card', quantity=1, code=card) for card in cards]
    else:
        return error_embed("The draft you entered did not match an accepted format. Please make "
                           "sure to copy exactly from the Export Draft pop-up.")
    # TODO: catch parsing errors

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


    imageURL = f"https://images.pokemoncard.io/images/{code.split('-')[0]}/{code}_hiresopt.jpg"

    infoURL = f"https://pokemoncard.io/card/{card.lower.replace(' | ', '-').replace(' ', '-')}"
