from coreclasses.Player import CurrentPlayer
from coreclasses.Item import Item
from utils.message_utils import error_embed, items_to_string, typed_items_to_string, set_typed_items_to_string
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

    typeShard = ItemType.TypeShard
    heldItemSet = set((ItemType.HeldItem, ItemType.AceStarter, ItemType.DamageBooster, ItemType.WeatherStone, ItemType.Plate))
    aceStarter = ItemType.AceStarter
    consumableSet = set((ItemType.Consumable, ItemType.Berry, ItemType.PinchBerry, ItemType.StatusCureBerry, ItemType.TypeResistBerry))
    pokeballSet = set((ItemType.PokeBall, ItemType.GreatTierBall, ItemType.UltraTierBall))
    craftingSet = set((ItemType.Crafting, ItemType.BerryCrafting, ItemType.PokeBallCrafting, ItemType.TMCrafting)) # Incomplete plate?
    miscellaneousSet = set((ItemType.Evolution, ItemType.IncompletePlate, ItemType.Fossil))

    #inventorySet = set((ItemType.HeldItem, ItemType.Untradeable))
    #inventoryTest = set_typed_items_to_string(playerInventory, inventorySet) # Either make a string for every broad category I want to display
    #allInventoryString = items_to_string(playerInventory)
    #typedItemString = typed_items_to_string(playerInventory, ItemType.Berry) # Either make a string for every broad category I want to display

    #3. Create the embed for displaying the player's inventory
    inventoryEmbed = Embed(
        title=f"Inventory",
        description=f"What you carry with you!",
        color = CardType.Trainer)

    inventoryEmbed.set_thumbnail(url="https://archives.bulbagarden.net/media/upload/7/76/Professor_Birch_Bag.png")
    inventoryEmbed.add_field(name="Type Shards", value=typed_items_to_string(playerInventory, typeShard), inline=False)
    inventoryEmbed.add_field(name="Held Items", value=set_typed_items_to_string(playerInventory, heldItemSet), inline=True)
    inventoryEmbed.add_field(name="Ace & Starter Items", value=typed_items_to_string(playerInventory, aceStarter), inline=True)
    inventoryEmbed.add_field(name="Consumables", value=set_typed_items_to_string(playerInventory, consumableSet), inline=True)
    inventoryEmbed.add_field(name="Pokeballs", value=set_typed_items_to_string(playerInventory, pokeballSet), inline=False)
    inventoryEmbed.add_field(name="Crafting Materials", value=set_typed_items_to_string(playerInventory, craftingSet), inline=False)
    inventoryEmbed.add_field(name="Miscellaneous", value=set_typed_items_to_string(playerInventory, miscellaneousSet), inline=False)

    #inventoryEmbed.add_field(name="All Items", value=allInventoryString, inline=True)
    #inventoryEmbed.add_field(name="Held And Untradeable", value=inventoryTest, inline=True)
    #inventoryEmbed.add_field(name="Ace & Starter Only", value=typedItemString, inline=True)
    
    embedsList = [inventoryEmbed]
    
    returnField = {
            ReturnField.Embeds: embedsList
        }
    return returnField    



    




