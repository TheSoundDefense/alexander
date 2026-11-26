from interactions import Embed

from coreclasses.Action import ShopAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from enums.items import Shop, ItemType
from enums.messages import CardType
from enums.world import Terrain
from info.shops import shopInventory, shopCurrency, card_shop, fishing_shop_untradeables, shopUniqueList, \
    shopLimitedList, shopUntradeablesList
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.message_utils import error_embed, ReturnField, PlayerMessage, format_list_with_and, unreachable_code_embed, \
    clean_and_split


def shop_backend(userid: str, shop: Shop, item: str, quantity: int = 1):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()
    inventory = shopInventory[shop]
    currency = shopCurrency[shop]

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    # Don't let the player access shops if they're bankrupt
    if player.bankrupt:
        return error_embed(f"You defaulted on your box fees last turn! Your access to all shops has been revoked "
                           f"until you can successfully pay your box fees.")

    # If it's the Item Market or Card Market, make sure the player is in a city or town
    if shop in [Shop.Item, Shop.Card] and currentPlayer.currentTile.terrain not in [Terrain.City, Terrain.Town]:
        return error_embed("There's no store here! You need to be in a city to buy from the Item Market.")

    # Convert cards to the correct item
    card = ''
    if shop == Shop.Card:
        card = item
        item = 'trading-card'

    # Make sure the selected item is a real item
    if item not in ItemCatalog:
        return error_embed(f"We could not find an item with the ID {item}. Please select from the dropdown.")

    # Get the item's specs
    specs = ItemCatalog[item]

    # Don't accept 0 or negative quantities
    if quantity <= 0:
        return error_embed(f"Oh, what a riot. You'll buy {quantity} {specs.displayName}s, is it? It's so funny, "
                           f"I forgot to laugh. Come back with a positive integer, next time!")

    # Make sure the selected item is actually sold at the selected shop
    if not (item in inventory or card in inventory):
        return error_embed(f"The {shop.value} does not sell {specs.displayName}s. Please select from the dropdown.")

    # Make sure the player has access to the selected shop
    if shop == Shop.Item and currentPlayer.labAssistantLevel < 2:
        return error_embed("You must have a lab assistant level of 2 or above to access the Item Market.")
    if shop == Shop.Card and currentPlayer.teamBreakLevel < 2:
        return error_embed("You must have a Team Break level of 2 or above to access the Card Market.")
    if shop == Shop.Ace and currentPlayer.aceTrainerLevel < 3:
        return error_embed("You must have an Ace Trainer level of 3 or above to shop at ACE Battleware.")

    # If it's an item that can only be bought once, make sure it's their first time buying it
    if shop in shopUniqueList and item in shopUniqueList[shop]:
        if shop in currentPlayer.uniqueShopBuys and item in currentPlayer.uniqueShopBuys[shop]:
            return error_embed(f"You're limited to buying just one {specs.displayName} at the {shop.value} -- "
                               f"and you've already bought yours!")

        # And make sure they're not buying more than one right now
        if quantity > 1:
            return error_embed(f"You're limited to buying just one {specs.displayName} at the {shop.value}.")

    # If it's otherwise an item that you can only buy a limited number of from that shop, enforce that limit
    if shop in shopLimitedList and item in shopLimitedList[shop]:
        alreadyBought = 0
        if shop in currentPlayer.limitedShopBuys and item in currentPlayer.limitedShopBuys[shop]:
            alreadyBought = currentPlayer.limitedShopBuys[shop][item]
        if alreadyBought + quantity > shopLimitedList[shop][item]:
            return error_embed(f"You're limited to buying just {shopLimitedList[shop][item]} {specs.displayName}s "
                               f"at the {shop.value}. You've already bought {alreadyBought}, so you can't buy "
                               f"{quantity} more.")

    # If the player bought an ex card, make sure they're a high enough break level
    if shop == Shop.Card and not card.split(' | ')[0].endswith(' BREAK') and currentPlayer.teamBreakLevel < 4:
        return error_embed(f"You must be at least Team Break level 4 to purchase ex cards.")

    # Figure out the cost
    if shop == Shop.Card:
        cost = quantity * inventory[card]
        if not card.split(' | ')[0].endswith(' BREAK'):
            cost += 500 * currentPlayer.exCardsBought
    else:
        cost = quantity * inventory[item]


    # Figure out the discount (MAKE SURE TO LOOK THROUGH THE PROFESSION PROGRESSION TABLE FOR BONUSES)
    discount, _ = currentPlayer.calculateDiscount(item, quantity)
    discountedCost = int(cost * (100 - discount)/100)

    # Make sure the player has enough of the shop-dependent currency to buy the selected item(s)
    if discountedCost > currentPlayer.currency[currency]:
        return error_embed(f"You don't have enough money! {quantity} {specs.displayName}{'s' if quantity > 1 else ''} "
                           f"cost{'s' if quantity == 1 else ''} {cost} {currency.value} "
                           f"{'(' + str(discountedCost) + ' ' + currency  + 'after discounts) ' if discount else ''}"
                           f"at the {shop.value}. You have {currentPlayer.currency[currency]} {currency.value}.")

    # Create the item being bought
    itemObj = Item(name=item, quantity=quantity, card=card)
    if discount or (shop in shopUntradeablesList and item in shopUntradeablesList[shop]):
        itemObj.untradeableQuantity = quantity

    # Create a ShopAction and add it to the player's queue
    action = ShopAction(item=itemObj,
                        shop=shop,
                        turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    # Create an embed to send back to the user
    card_string = ''
    if shop == Shop.Card:
        card_string = f" ({card})"
    resembed = Embed(title="Thank you, please come again",
                     description=f"You're an independent trainer. A big, grown-up *independent* trainer who "
                                 f"does big, grown-up independent trainer things. Like going shopping and not "
                                 f"getting nervous in front of the check out counter.\n\n"
                                 f"That's what you'll say. Is it true?\n\n"
                                 f"You bought {quantity} {specs.displayName}{'s' if quantity > 1 else ''}{card_string} "
                                 f"for {discountedCost} {currency.value}.",
                     color=CardType.Trainer)
    resembed.set_thumbnail("https://media.discordapp.net/attachments/1457436938456928431/1555968058202263634/"
                           "image.psd36.png?backend=b2&ex=6ac273ad&is=6ac1222d&hm=4c6a908063b7819f90c2a500036"
                           "dbdcfa9e9c3f98237d67389847c5b67dfabcc&=&format=webp&quality=lossless")

    return_fields = {ReturnField.Embeds: resembed}
    return return_fields


def shopInventory4autocomplete(shop: Shop, userid: str = None):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item, price in shopInventory[shop].items():
        discount, _ = currentPlayer.calculateDiscount(item, 1)
        price = price * (100 - discount)//100
        if shop == Shop.Card:
            itemName = item
            if not item.split(' | ')[0].endswith(' BREAK'):
                price += 500 * currentPlayer.exCardsBought
        else:
            itemName = ItemCatalog[item].displayName
        limit_string = ''
        if shop in shopUniqueList and item in shopUniqueList[shop]:
            alreadyBought = 0
            if shop in currentPlayer.uniqueShopBuys and item in currentPlayer.uniqueShopBuys[shop]:
                alreadyBought = 1
            limit_string = f" ({alreadyBought}/1 bought)"
        elif shop in shopLimitedList and item in shopLimitedList[shop]:
            alreadyBought = 0
            if shop in currentPlayer.limitedShopBuys and item in currentPlayer.limitedShopBuys[shop]:
                alreadyBought = currentPlayer.limitedShopBuys[shop][item]
            limit_string = f" ({alreadyBought}/{shopLimitedList[shop][item]} bought)"
        option = {'name': f"{itemName}: {price} {shopCurrency[shop].value}{limit_string}",
                  'value': item,
                  'match_words': clean_and_split(itemName + ' ' +  str(price) + ' ' + limit_string)}
        options.append(option)
    return options