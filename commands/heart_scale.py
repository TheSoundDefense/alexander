from interactions import Embed

from coreclasses.Action import HeartScaleAction
from coreclasses.GameState import GameState
from coreclasses.Item import TMCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from enums.messages import CardType, ReturnField
from info.pokemon import HeartScaleMoves, MoveNameMap
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.message_utils import clean_and_split, error_embed

def getMoveCost(move: str):
    tmMove = f"{move}-tm"
    if tmMove in TMCatalog:
        tmTier = TMCatalog[tmMove].tier
        return max(1, tmTier-1)
    if move in HeartScaleMoves:
        return HeartScaleMoves[move].cost
    return 3

def heart_scale_checks(userid: str, pkmnId: str, move: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err

    currentPlayer = CurrentPlayer.load(userid)
    try:
        pkmn = currentPlayer.getPokemon(pkmnId)
    except PokemonNotFoundException:
        return False, f"Pokemon with ID {pkmnId} not found."

    if not pkmn.canLearn(move):
        return False, (f"That Pokemon can't learn {MoveNameMap[move]}! "
                       "How would they even do that?")

    if move in pkmn.moves:
        return False, f"That Pokemon already knows {MoveNameMap[move]}!"

    cost = getMoveCost(move)
    heartScales = currentPlayer.getItem("heart-scale")
    costPlural = "Scale" if cost == 1 else "Scales"
    if not heartScales:
        return False, (f"{MoveNameMap[move]} costs {cost} Heart {costPlural} to "
                       "teach, but you don't have any Heart Scales.")
    quantityPlural = "Scale" if heartScales.quantity == 1 else "Scales"
    if heartScales.quantity < cost:
        return False, (f"{MoveNameMap[move]} costs {cost} Heart {costPlural} to "
                       f"teach, but you only have {heartScales.quantity} "
                       f"Heart {quantityPlural}.")

    return True, ''

def heart_scale_backend(userid: str, pkmnId: str, move: str):
    ok, err = heart_scale_checks(userid, pkmnId, move)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = currentPlayer.getPokemon(pkmnId)
    pkmnName = pkmn.displayName
    sprite = pkmn.spriteImageUrl
    moveName = MoveNameMap[move]
    cost = getMoveCost(move)

    action = HeartScaleAction(turn=GameState.load().turn,
                              pkmnId=pkmnId,
                              pkmnName=pkmnName,
                              move=move,
                              cost=cost)
    basePlayer = BasePlayer.load(userid)
    basePlayer.queueAction(action)
    basePlayer.save()

    costPlural = "Scale" if cost == 1 else "Scales"
    embed = Embed(title="One, two, and... ta-da!",
                  description=(f"{pkmnName} has been taught {moveName}! "
                               "Those Heart Scales sure are something, aren't they?\n\n"
                               f"You have paid {cost} Heart {costPlural} for this move."),
                  color=CardType.Trainer)
    embed.set_thumbnail(sprite)
    return {ReturnField.Embeds: [embed]}

def heartscalemoves4autocomplete(userid: str, pkmnId: str):
    pkmn = CurrentPlayer.load(userid).getPokemon(pkmnId)
    heartScaleMoves = pkmn.getHeartScaleMoves()
    options = []
    for move in heartScaleMoves:
        cost = getMoveCost(move.name)
        moveName = MoveNameMap[move.name]
        name = f"{moveName} (cost: {cost} Heart Scales)"
        value = move.name
        match_words = clean_and_split(moveName)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options
