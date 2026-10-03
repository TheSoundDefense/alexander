from interactions import Embed

from coreclasses.Action import CraftAction
from coreclasses.Craft import Craft, CraftsCatalog, InsufficientMaterialsException
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from enums.items import ItemType
from enums.messages import ReturnField, CardType
from enums.player import Currency
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.compare import matchFound
from utils.item_utils import addItem2List
from utils.message_utils import clean_and_split, error_embed, items2string


def craft_backend(userid: str, item1: str, item2: str, item3: str, item4: str = None,
                  refunded_mat: str = None, supportShardsPreferred: bool = False):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    checks = [
        ActionGuard.ActionsRemaining,
        ActionGuard.MidAction()
    ]
    ok, err = execute_single_player_checks(userid, checks)
    if not ok:
        return error_embed(err)

    # Make sure all the crafts indicated are actually valid crafts
    crafts = [craft for craft in [item1, item2, item3, item4] if craft]
    for craft in crafts:
        if craft not in CraftsCatalog:
            return error_embed(f"{craft} is not a valid craftable item. Please make sure to select from the dropdown.")

    # Make sure they actually chose to craft something
    if not crafts:
        return error_embed("What, so you're not even gonna craft anything...?")

    # Get craft objects for each craft
    crafts = [Craft.load(craft) for craft in crafts if craft]

    # If they entered 4 items, make sure the pokedex completion is high enough
    if len(crafts) > 3 and gamestate.getPokedexCount() < 280:
        return error_embed(f"You can only make three items per crafting action!")

    # If a partner knows this TM's move, they don't need lab levels, and don't pay a shard
    donatedMoves = {}
    for craft in crafts:
        if ItemType.TMCrafting in craft.specs.types:
            for pokemon in currentPlayer.battleParty:
                if craft.move in pokemon.moves:
                    donatedMoves[craft.name] = pokemon

    # Make sure the player's lab assistant level is high enough to craft all these items
    for craft in crafts:
        if currentPlayer.labAssistantLevel < craft.minLabLevel:
            if craft.name in donatedMoves:
                continue
            return error_embed(f"You cannot craft a {craft.displayName}. Crafting this item requires a minimum "
                               f"lab assistant level of {craft.minLabLevel}, whereas your lab assistant level is "
                               f"{currentPlayer.labAssistantLevel}.")

    # Gather all the required mats
    mats = []
    for craft in crafts:
        try:
            addedMats = craft.finalIngredients(mats_spent=mats, player=currentPlayer, moveKnown=craft.name in donatedMoves,
                                           supportShardsPreferred=supportShardsPreferred)
        except InsufficientMaterialsException as e:
            return error_embed(str(e))
        for mat in addedMats:
            mats = addItem2List(mats, mat)

        # if ItemType.TMCrafting in craft.specs.types:
        #     # If the move is known, no type shard is needed
        #     if craft.name in donatedMoves:
        #         for mat in craft.itemizedIngredients:
        #             if ItemType.TypeShard not in mat.types:
        #                 addItem2List(mats, mat)
        #     # Substitute type shards with support shards or vice versa depending on need and preference
        #     else:
        #         for mat in craft.itemizedIngredients:
        #             if ItemType.TypeShard in mat.types:
        #                 # Figure out how many support shards and type shards the player has left
        #                 playerSptShards = currentPlayer.getItem('support-shard')
        #                 playerSptShards = playerSptShards.quantity if playerSptShards else 0
        #                 matsSptShards = [item for item in mats if item.name == 'support-shard']
        #                 matsSptShards = matsSptShards[0] if matsSptShards else 0
        #                 SptShards = playerSptShards - matsSptShards
        #                 playerTypeShards = currentPlayer.getItem(mat.name)
        #                 playerTypeShards = playerTypeShards.quantity if playerTypeShards else 0
        #                 matsTypeShards = [item for item in mats if item.name == mat.name]
        #                 matsTypeShards = matsTypeShards[0] if matsTypeShards else 0
        #                 TypeShards = playerTypeShards - matsTypeShards
        #                 # Do the aforementioned shard substitutions
        #                 if supportShardsPreferred:
        #                     if SptShards <= 0:
        #                         if TypeShards <= 0:
        #                             return error_embed(f"You've run out of both Support Shards and {mat.displayName}s "
        #                                                f"and cannot craft {craft.displayName}.")
        #                         addItem2List(mats, mat)
        #                     else:
        #                         addItem2List(mats, Item(name='support-shard', quantity=1))
        #                 else:
        #                     if TypeShards <= 0:
        #                         if SptShards <= 0:
        #                             return error_embed(f"You've run out of both {mat.displayName}s and Support Shards "
        #                                                f"and cannot craft {craft.displayName}.")
        #                         addItem2List(mats, Item(name='support-shard', quantity=1))
        #                     else:
        #                         addItem2List(mats, mat)
        # # For other, simpler crafts
        # else:
        #     for mat in craft.itemizedIngredients:
        #         addItem2List(mats, mat)

    # Make sure the player actually owns all these mats
    for mat in mats:
        producedMat = sum(1 for craft in crafts if craft.name == mat.name)
        usedMat = mat.quantity - producedMat
        ownedMat = currentPlayer.getItem(mat.name)
        ownedMat = ownedMat.quantity if ownedMat else 0
        if ownedMat - usedMat < 0:
            return error_embed(f"You don't have enough {mat.displayName} to craft this.")

    # If there's a mat refund request, make sure the player has a high enough lab level for mat refunds
    if refunded_mat:
        if currentPlayer.labAssistantLevel < 5:
            return error_embed("You must be lab assistant level 5 or higher to have "
                               "one of your crafting materials refunded.")


        # Make sure the refunded mat is a real mat
        if refunded_mat not in ItemCatalog:
            return error_embed(f"You asked to have a {refunded_mat} refunded, but that item isn't present in our "
                               f"items catalog. Please make sure to use the dropdown.")

        # If the refunded mat is a support shard but there's no support shard in the mats list, check to see if
        # a type shard can be subbed out for a support shard
        if refunded_mat == 'support-shard' and 'support-shard' not in [mat.name for mat in mats]:
            supportTMs = [craft for craft in crafts
                          if ItemType.TM in craft.specs.types and craft.TMspecs.support]
            if not supportTMs:
                return error_embed(f"You asked for a Support Shard to be refunded, but none of the items you're "
                                   f"trying to make can be made using Support Shards.")
            refunded_mat = [[mat for mat in tm.ingredients if 'shard' in mat][0] for tm in supportTMs][0]  # refunds the first support TM's type shard

        # Make sure the refunded mat is actually in the mats list
        if refunded_mat not in [mat.name for mat in mats]:
            return error_embed(f"You asked to have a {ItemCatalog[refunded_mat].displayName} refunded, but that "
                               f"item isn't used to craft any of the items you entered.")

        # The refunded mat can't be a pokeball or TM disk
        if matchFound(ItemCatalog[refunded_mat].types, [ItemType.PokeBall, ItemType.TMCrafting]):
            return error_embed(f"Pokeballs and TM Disks cannot be refunded.")

        # Remove one from the refunded material's quantity. Take it off the mats list if this removed the last one
        for mat in mats:
            if mat.name == refunded_mat:
                mat.quantity -= 1
                if mat.quantity == 0:
                    mats.remove(mat)
                break

    # If the player is lab level 5 or 6, they get pokeballs and empty TMs halfway refunded.
    # At lab level 7+, only ultra balls get refunded
    refund = 0
    if 5 <= currentPlayer.labAssistantLevel < 7:
        for mat in mats:
            if matchFound(mat.types, [ItemType.PokeBall, ItemType.TMCrafting]):
                refund += mat.quantity * mat.lpCost//2
    elif currentPlayer.labAssistantLevel >= 7:
        for mat in mats:
            if mat.name == 'ultra-ball':
                refund += mat.quantity * mat.lpCost//2

    # Figure out how much it costs to craft this (for pokeballs)
    cost = sum(craft.lpCost for craft in crafts)

    # Make sure they have enough money for all this
    if currentPlayer.currency[Currency.LeaguePoints] < cost - refund:
        return error_embed(f"All this crafting would cost you {cost-refund} LP in total, and you only have "
                           f"{currentPlayer.currency[Currency.LeaguePoints]} LP.")

    # Create the action
    action = CraftAction(turn=gamestate.turn,
                         created=[craft.name for craft in crafts],
                         used=mats,
                         cost=cost-refund)
    player.queueAction(action)
    player.save()

    # Create an embed to report back to the player
    cost_string = ''
    if not refund:
        cost_string = f"This cost you {cost} LP.\n"
    elif cost and refund:
        if cost-refund >= 0:
            cost_string = f"This cost you {cost-refund} LP net (after a {refund} LP refund).\n"
        else:
            cost_string = f"You got a {refund-cost} LP net refund (after paying {cost} LP in crafting fees).\n"
    elif refund and not cost:
        cost_string = f"You got a {refund} LP refund!\n"
    resembed = Embed(title="It's like magic! But actually, it's complicated science",
                     description=f"You put your crafting skills to the test, and it turns out your labmates taught "
                                 f"you well. You managed to craft:\n\n"
                                 f"{'\n'.join([craft.displayName for craft in crafts])}\n\n"
                                 f"{cost_string}"
                                 f"The following materials have been removed from your inventory:\n\n"
                                 f"{items2string(mats)}",
                     color=CardType.Trainer)
    resembed.set_thumbnail('https://media.discordapp.net/attachments/1457436938456928431/1555325480092311662/'
                           'image.psd35.png?backend=b2&ex=6ac01d3b&is=6abecbbb&hm=41b63f0dfaad4339ba46f82bc9a'
                           '8d2941c89e4c7e70503820633dbef56911c22&=&format=webp&quality=lossless')

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields


def available_crafts4autocomplete(userid, args) -> list[dict]:
    player = CurrentPlayer.load(userid)
    options = [{'name': "None",
                   'value': '',
                   'match_words': ["None"]}]
    for name, recipe in CraftsCatalog.items():
        if player.labAssistantLevel < recipe.minLabLevel:
            continue
        quantities = {}
        mats_spent = []
        for arg in args:
            if arg and arg in CraftsCatalog:
                previousMats = CraftsCatalog[arg].finalIngredients(mats_spent=mats_spent, player=player)
                for ingredient in previousMats:
                    mats_spent = addItem2List(mats_spent, ingredient)
                mats_spent = addItem2List(mats_spent, Item(name=arg, quantity=-1))
        for ingredient in recipe.finalIngredients(mats_spent=mats_spent, player=player):
            quantitySpent = [mat for mat in mats_spent if mat.name == ingredient.name]
            quantitySpent = quantitySpent[0].quantity if quantitySpent else 0
            quantityOwned = player.getItem(ingredient.name)
            quantityOwned = quantityOwned.quantity if quantityOwned else 0
            quantities[ingredient.displayName] = {'owned': quantityOwned - quantitySpent,
                                                  'needed': ingredient.quantity}
        craftable_str = ''
        if all(ingredient['owned'] >= ingredient['needed'] for ingredient in quantities.values()):
            craftable_str = ' - CRAFTABLE'
        ingredients_str = ', '.join([f"{q['owned']}/{q['needed']} {ingredient}"
                                     for ingredient, q in quantities.items()])
        option = {'name': f"{recipe.displayName + craftable_str} - {ingredients_str}"[:99],
                  'value': name,
                  'match_words': clean_and_split(recipe.displayName + craftable_str + ingredients_str)}
        options.append(option)
    return options


def mats_in_this_craft4autocomplete(userid: str, args: list[str]) -> list[dict]:
    currentPlayer = CurrentPlayer.load(userid)
    recipes = [CraftsCatalog[arg] for arg in args if arg in CraftsCatalog]
    supportShardsPreferred = True if 'True' in args else False
    options = [{'name': "None",
                'value': "",
                'match_words': "None"}]
    mats = []
    for recipe in recipes:
        try:
            mats += [mat for mat in recipe.finalIngredients(mats_spent=mats, player=currentPlayer,
                                                            supportShardsPreferred=supportShardsPreferred)
                     if not matchFound(mat.types, [ItemType.TMCrafting, ItemType.PokeBall])]
        except InsufficientMaterialsException:
            pass
    for mat in mats:
        ownedMat = currentPlayer.getItem(mat.name)
        ownedMat = ownedMat.quantity if ownedMat else 0
        option = {'name': f"{mat.displayName} (1 of {ownedMat}/{mat.quantity})"[:99],
                  'value': mat.name,
                  'match_words': clean_and_split(f"{mat.displayName} {mat.quantity}")}
        options.append(option)
    # Make sure there's a support shard in there as an option if relevant
    if (any(ItemType.TM in recipe.specs.types and recipe.TMspecs.support for recipe in recipes)
            and not any(option['value'] == 'support-shard' for option in options)):
        options.append({'name': "Support Shard",
                        'value': "support-shard",
                        'match_words': ["Support", "Shard"]})
    if len(options) == 1:
        return [{'name': "None",
                 'value': "",
                 'match_words': "None"}]
    return options