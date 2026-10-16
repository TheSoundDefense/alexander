from coreclasses.Player import CurrentPlayer
from coreclasses.Item import Item
from utils.message_utils import error_embed, set_typed_items_to_string
from enums.messages import CardType, ReturnField
from enums.items import ItemType
from utils.action_guards import ActionGuard, execute_single_player_checks
from interactions import Embed

# Command: /inventory
# For a player to see their current inventory, including all items they have and their quantities.

#1. Check to see if the player has a character registered.
def inventory_display(userid):
    ok, err = execute_single_player_checks(userid, checks=[])  
    if not ok: 
        return error_embed(err)

    #2. Get the player's data
    player = CurrentPlayer.load(userid)
    playerInventory = player.inventory

        #2.1 Creation of sets for query. These can be used to either include or exclude certain category of items
    heldItemSet = set((ItemType.HeldItem, ItemType.AceStarter, ItemType.DamageBooster, ItemType.WeatherStone, ItemType.Plate))
    miscellaneousSet = set((ItemType.Evolution, ItemType.IncompletePlate, ItemType.Fossil, ItemType.Fragment))
    keyItemsSet = set((ItemType.KeyItem, ItemType.Plushie))
    craftingSet = set((ItemType.Crafting, ItemType.TMCrafting))

    typeShardSet = set()
    typeShardSet.add(ItemType.TypeShard)

    aceStarterSet = set()
    aceStarterSet.add(ItemType.AceStarter)

    consumablesSet = set()
    consumablesSet.add(ItemType.Consumable)

    pokeballSet = set()
    pokeballSet.add(ItemType.PokeBall) # no need for the other types of pokeballs, since they share this type

    TMSet = set()
    TMSet.add(ItemType.TM)

        #2.2 Creation of sets used for excluding
    consumableAndAceStarterSet = set((ItemType.Consumable, ItemType.AceStarter)) # For Excluding
    typeShardAndPokéballSet = set((ItemType.TypeShard, ItemType.PokeBall)) # For excluding

    
    #3. Create the embed for displaying the player's inventory
    inventoryEmbed = Embed(
        title=f"__***Inventory***__",
        description=f"What you carry with you!",
        color = CardType.Trainer)

    inventoryEmbed.set_thumbnail(url="https://archives.bulbagarden.net/media/upload/7/76/Professor_Birch_Bag.png")
    inventoryEmbed.add_field(name="__Type Shards:__", value=set_typed_items_to_string(playerInventory, typeShardSet), inline=False)
    inventoryEmbed.add_field(name="__Crafting Materials:__", value=set_typed_items_to_string(playerInventory, craftingSet, typeShardAndPokéballSet), inline=False)
    inventoryEmbed.add_field(name="__Held Items:__", value=set_typed_items_to_string(playerInventory, heldItemSet, consumableAndAceStarterSet), inline=True)
    inventoryEmbed.add_field(name="__Ace & Starter Items:__", value=set_typed_items_to_string(playerInventory, aceStarterSet), inline=True)
    inventoryEmbed.add_field(name="__Consumables:__", value=set_typed_items_to_string(playerInventory, consumablesSet), inline=True)
    inventoryEmbed.add_field(name="__Pokeballs:__", value=set_typed_items_to_string(playerInventory, pokeballSet), inline=False)
    inventoryEmbed.add_field(name="__TMs:__", value=set_typed_items_to_string(playerInventory, TMSet), inline=False)
    inventoryEmbed.add_field(name="__Miscellaneous:__", value=set_typed_items_to_string(playerInventory, miscellaneousSet), inline=False)
    inventoryEmbed.add_field(name="__Key Items:__", value=set_typed_items_to_string(playerInventory, keyItemsSet), inline=False)
    
    embedsList = [inventoryEmbed]
    
    returnField = {
            ReturnField.Embeds: embedsList
        }
    return returnField    


def mycards_backend(userid) -> dict:
    currentPlayer = CurrentPlayer.load(userid)
    cards = [item for item in currentPlayer.inventory if item.name == 'trading-card']
    cardStrings = [f"{card.quantity} {card.cardName} {card.code}" for card in cards]
    embedCardsList = []
    embedStrings = []
    characters = 0
    for card in cardStrings:
        embedStrings.append(card)
        characters += len(card)
        if characters > 3600:
            embedCardsList.append(embedStrings)
            if card != cardStrings[-1]:
                embedStrings = []
                characters = 0
    embedCardsList.append(embedStrings)
    cardEmbed = Embed(
        title="Your Cards:",
        description='\n'.join(embedCardsList[0]),
        color=CardType.Trainer)
    cardEmbed.set_thumbnail("https://thumb.wikimedia.org/wikipedia/en/thumb/3/36/"
                            "Pokemon_Trading_Card_Game_cardback.png/250px-Pokemon_Trading_Card_Game_cardback.png?"
                            "utm_source=en.wikipedia.org&utm_campaign=parser&utm_content=thumbnail")
    embeds = [cardEmbed]
    for stringsList in embedCardsList[1:]:
        embed = Embed(
            description='\n'.join(stringsList),
            color=CardType.Trainer)
        embeds.append(embed)

    return_fields = {ReturnField.Embeds: embeds}
    return return_fields


    




