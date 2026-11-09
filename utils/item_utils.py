from coreclasses.Item import Item
from utils.message_utils import error_embed


def addItem2List(itemList: list[Item], item: Item):
    items = [Item.fromJson(i.toJson()) for i in itemList]
    for ownedItem in items:
        if ownedItem.name == item.name and ownedItem.card == item.card:
            ownedItem.quantity += item.quantity
            ownedItem.untradeableQuantity += item.untradeableQuantity
            return items
    item = Item.fromJson(item.toJson())
    items.append(item)
    return items


def itemizeCards(draft_code: str, pack: bool = True):
    # Create the cards based on the draft code exported from the simulation website
    if draft_code.startswith('["Exported from https://pokemoncard.io"'):
        return error_embed("Please use the `Text` export method.")
    elif draft_code.startswith('// PokemonCard.io Draft List'):
        if not pack:
            return error_embed("This is not the correct format (Draft). Please make sure to follow all the steps "
                               "exactly. If you're not sure where you went wrong, please send this message to Grey.")
        cards = draft_code.split('\n')[1:]  # split string into cards, remove initial formatting
    elif draft_code.startswith('// PokemonCard.io Deck List'):
        if pack:
            return error_embed("This is not the correct format (Deck). Please make sure to follow all the steps "
                               "exactly. If you're not sure where you went wrong, please send this message to Grey.")
        cards = draft_code.split('\n')[1:]  # split string into cards, remove initial formatting
    # elif '-' in draft_code.split('\n', 1)[0]:  # Come up with a safer way to tell if the first line has a card
    #     cards = draft_code.split('\n')
    else:
        return error_embed("The draft you entered did not match an accepted format. Please make "
                           "sure to copy exactly from the Export pop-up.")
    cards = [card.split(' ') for card in cards]
    cards = [Item(name='trading-card', quantity=int(card[0]), card=' | '.join([' '.join(card[1:-1]), card[-1]])) for card in cards]
    if any(card.card.count('|') != 1 for card in cards):
        return error_embed("This is not the correct format (|). Please make sure to follow all the steps "
                           "exactly. If you're not sure where you went wrong, please send this message to Grey.")
    return cards
    # TODO: catch parsing errors