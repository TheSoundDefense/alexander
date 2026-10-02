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


def itemizeCards(draft_code):
    # Create the cards based on the draft code exported from the simulation website
    if draft_code.startswith('["Exported from https://pokemoncard.io"'):
        return error_embed("Please use the `Text` export method.")
    # # Commented out because this other export method doesn't give card names and I can't figure out an easy way to scrape them
    #     cards = draft_code.split('","')[1:]  # split string into cards, remove initial formatting
    #     cards[-1] = cards[-1][:-2]  # remove some formatting from the end of the last card
    #     cards = [Item(name='tcg-card', quantity=1, code=card) for card in cards]
    elif draft_code.startswith('// PokemonCard.io Draft List'):  # for if exported as "Text"
        cards = draft_code.split('\n')[1:]  # split string into cards, remove initial formatting
    elif '-' in draft_code.split('\n', 1)[0]:  # Come up with a safer way to tell if the first line has a card
        cards = draft_code.split('\n')
    else:
        return error_embed("The draft you entered did not match an accepted format. Please make "
                           "sure to copy exactly from the Export Draft pop-up.")
    cards = [card.split(' ') for card in cards]
    cards = [Item(name='trading-card', quantity=int(card[0]), card=' | '.join([' '.join(card[1:-1]), card[-1]])) for card in cards]

    return cards
    # TODO: catch parsing errors