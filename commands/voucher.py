from interactions import Embed

from coreclasses.Action import VoucherAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import CurrentPlayer, BasePlayer
from enums.items import VoucherType, ItemType
from enums.messages import CardType, ReturnField
from info.rewards import vouchers
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.message_utils import error_embed, clean_and_split, unreachable_code_embed, items2string


def voucher_backend(userid: str, voucher: str, reward: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # Perform basic checks.
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return error_embed(err)

    # Get the voucher object
    try:
        vouchEnum = VoucherType(voucher)
    except ValueError:
        return error_embed(f"{voucher} is not a valid voucher. Please contact a bot dev if this is mistaken.")
    voucherObj = vouchers[VoucherType(voucher)](quantity=1)

    # Make sure the chosen reward is one of the ones available for this voucher
    if reward not in voucherObj.redeemablePool:
        return error_embed(f"{ItemCatalog[voucher].displayName}s are not redeemable for a {reward}. Please "
                           f"make sure to select an option from the dropdown.")

    # Make sure the player has all the items that need to be removed:
    for item in voucherObj.toRemove():
        if not currentPlayer.getItem(item.name):
            return error_embed(f"Could not redeem your {ItemCatalog[voucher].displayName} Voucher because you do not have a(n) "
                               f"{item.displayName}.")

    # Apply voucher action to player
    action = VoucherAction(voucher=voucher,
                           reward=[Item.fromJson(item.toJson()) for item in voucherObj.redeemablePool[reward]],
                           toRemove=[Item.fromJson(item.toJson()) for item in voucherObj.toRemove()],
                           turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    # Make a nice embed to confirm success
    if currentPlayer.level > currentPlayer.pokemonLevel:
        level_string = "You gained two Bond Levels, and your partners gained two Levels each."
    elif currentPlayer.level < currentPlayer.pokemonLevel:
        level_string = "You gained two Trainer Levels."
    elif currentPlayer.level == currentPlayer.pokemonLevel:
        level_string = "You gained one Trainer Level and one Bond Level, and your partners gained one Level each."
    else:
        return unreachable_code_embed()
    resembed = Embed(title="Ah, yes, of course. Your reward is right over here...",
                     description=f"You redeemed a {vouchEnum.name} Voucher for:\n\n"
                                 f"{items2string(voucherObj.redeemablePool[reward])}",
                     color=CardType.Trainer)

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields


def opponents_this_turn4autocomplete(userid):
    gamestate = GameState.load()
    player = CurrentPlayer.load(userid)

    options = [{'name': opponent_name,
                'value': opponent_name,
                'match_words': clean_and_split(opponent_name)}
               for opponent_name in player.studyableTrainers[gamestate.turn]
               if opponent_name not in player.recentlyStudied.values()]
    return options


def vouchers4autocomplete(userid):
    player = CurrentPlayer.load(userid)
    options = [{'name': item.displayName,
                'value': item.name,
                'match_words': item.displayName.split()}
               for item in player.inventory if ItemType.Voucher in item.types]
    return options


def voucher_rewards4autocomplete(voucher):
    if voucher not in [type.value for type in VoucherType]:
        return []
    voucherObj = vouchers[VoucherType(voucher)](quantity=1)
    options = [{'name': items2string(items),
                'value': reward,
                'match_words': clean_and_split(items2string(items))}
               for reward, items in voucherObj.redeemablePool.items()]
    return options
