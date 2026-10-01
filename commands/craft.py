from coreclasses.Craft import Craft, CraftsCatalog
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from utils.item_utils import addItem2List
from utils.message_utils import clean_and_split, error_embed


def craft_backend(userid: str, item1: str, item2: str, item3: str, item4: str = None,
                  refunded_mat: str = None):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # Make sure all the crafts indicated are actually valid crafts
    crafts = [craft for craft in [item1, item2, item3, item4] if craft]
    for craft in crafts:
        if craft not in CraftsCatalog:
            return error_embed(f"{craft} is not a valid craftable item. Please make sure to select from the dropdown.")

    # Get craft objects for each craft
    crafts = [Craft.load(craft) for craft in crafts if craft]

    # Make sure the player actually owns all these mats
    for item in craft.itemizedIngredients:
        if not player.getItem(item.name):
            return error_embed(f"You don't have enough {item.displayName} to craft a {craft.displayName}.")

    # Make sure the player's lab assistant level is high enough to craft all these mats

    # If there's a mat that needs to be refunded, make sure

    # Create the action




def available_crafts4autocomplete(userid) -> list[dict]:
    player = CurrentPlayer.load(userid)
    options = [{'name': "None",
                   'value': '',
                   'match_words': "None"}]
    for name, recipe in CraftsCatalog.items():
        if player.labAssistantLevel < recipe.minLabLevel:
            continue
        quantities = {}
        for ingredient in recipe.itemizedIngredients:
            quantities[ingredient.displayName] = {'owned': player.getItem(ingredient.name).quantity,
                                                  'needed': ingredient.quantity}
        craftable_str = ''
        if all(ingredient['owned'] >= ingredient['needed'] for ingredient in quantities.values()):
            craftable_str = 'CRAFTABLE'
        ingredients_str = ', '.join([f"{q['owned']}/{q['needed']} {ingredient}"
                                     for ingredient, q in quantities.items()])
        option = {'name': f"{recipe.displayName + craftable_str} - {ingredients_str}",
                  'value': name,
                  'match_words': clean_and_split(recipe.displayName + craftable_str + ingredients_str)}
        options.append(option)
    return options


def mats_in_this_craft4autocomplete(craft_name) -> list[dict]:
    recipe = Craft.load(craft_name)
    options = [{'name': "None",
                'value': "",
                'match_words': "None"}]
    options += [{'name': f"{mat.displayName} (1 of {mat.quantity})",
                'value': mat.name,
                'match_words': clean_and_split(f"{mat.displayName} {mat.quantity})")} for mat in recipe.itemizedIngredients]
    return options