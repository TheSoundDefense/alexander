from interactions import Embed

from coreclasses.Action import BoxAction, ReleaseAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException, SpeciesMap
from enums.messages import CardType, ReturnField
from enums.player import Currency
from enums.pokemon import PkmnRegStatus
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.message_utils import clean_and_split, error_embed

def box_checks(userid: str, pkmnId: str, store: bool):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err

    currentPlayer = CurrentPlayer.load(userid)
    try:
        pkmn = currentPlayer.getPokemon(pkmnId)
    except PokemonNotFoundException as e:
        return False, str(e)
    onTeam = any([p for p in currentPlayer.team if p.id == pkmnId])

    if pkmn.registration == PkmnRegStatus.Trade:
        return False, ("That Pokemon is marked as a Trade Pokemon! They "
                       "can only ever be in your box until they are traded.")

    if store:
        if any([p for p in currentPlayer.box if p.id == pkmnId]):
            return False, "This Pokemon is already in your box!"
        if onTeam and len(currentPlayer.team) == 1:
            return False, "You can't store the only Pokemon on your team!"
    else:
        if any([p for p in currentPlayer.team if p.id == pkmnId]):
            return False, "This Pokemon is already on your team!"
        if any([p for p in currentPlayer.pendingFromBox if p.id == pkmnId]):
            return False, ("This Pokemon is already being retrieved from "
                           "your box! It will be on your team next turn.")
        if pkmn.registration == PkmnRegStatus.Battle and currentPlayer.openBattlePartySlots == 0:
            if len(currentPlayer.pendingFromBox) > 0:
                return False, ("You don't have any open slots in your party! "
                               "Other Pokemon being retrieved from the box are "
                               "taking up the avaialble space.")
            else:
                return False, "You don't have any open slots in your party!"
        if pkmn.registration == PkmnRegStatus.Utility and not currentPlayer.utilitySlotOpen:
            return False, "Your utility slot is already taken!"
    return True, ''

def box_backend(userid: str, pkmnId: str, store: bool):
    ok, err = box_checks(userid, pkmnId, store)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = currentPlayer.getPokemon(pkmnId)
    pkmnName = pkmn.displayName

    action = BoxAction(turn=GameState.load().turn,
                       pkmnId=pkmnId,
                       pkmnName=pkmnName,
                       store=store)
    basePlayer = BasePlayer.load(userid)
    basePlayer.queueAction(action)
    basePlayer.save()

    title = f"See you later, {pkmnName}!" if store else f"Welcome back, {pkmnName}!"
    description = (f"{pkmnName} has been sent to the box to "
                   "relax for a bit, destress, catch some Z's, "
                   "maybe watch some Pokevision...\n\n"
                   "If you need them, they'll be waiting!")
    if not store:
        description = (f"{pkmnName} has been summoned from your box! They "
                       "will appear in your party next turn, rested and "
                       "raring to battle!")

    embed = Embed(title=title,
                  description=description,
                  color=CardType.Trainer)
    embed.set_thumbnail(pkmn.spriteImageUrl)

    return {ReturnField.Embeds: [embed]}

def release_checks(userid: str, pkmnId: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err

    currentPlayer = CurrentPlayer.load(userid)
    try:
        _ = currentPlayer.getPokemon(pkmnId)
    except PokemonNotFoundException as e:
        return False, str(e)
    onTeam = any([p for p in currentPlayer.team if p.id == pkmnId])

    if onTeam and len(currentPlayer.team) == 1:
        return False, "You can't release the only Pokemon on your team!"

    cost = 1000 * (1 + currentPlayer.releaseCount)
    if currentPlayer.currency[Currency.LeaguePoints] < cost:
        return False, f"You do not have the {cost} LP required to release this Pokemon."

    return True, ''

def release_backend(userid: str, pkmnId: str):
    ok, err = release_checks(userid, pkmnId)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = currentPlayer.getPokemon(pkmnId)
    cost = 1000 * (1 + currentPlayer.releaseCount)

    normalizedId = pkmnId.replace("-","_")
    confText = (f"You are about to permanently release {pkmn.displayName} "
                f"from your team. It will cost {cost} LP. "
                "**This action cannot be undone.**\n\n"
                f"Are you sure you want to release {pkmn.displayName}?")
    message = createConfirmationMessage("releaseconfirmation",
                                        confText,
                                        normalizedId)
    return message

def release_confirmed(userid: str, pkmnId: str):
    ok, err = release_checks(userid, pkmnId)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = currentPlayer.getPokemon(pkmnId)
    cost = 1000 * (1 + currentPlayer.releaseCount)

    action = ReleaseAction(GameState.load().turn,
                           pkmnId=pkmnId,
                           pkmnName=pkmn.displayName,
                           cost=cost)
    basePlayer = BasePlayer.load(userid)
    basePlayer.queueAction(action)
    basePlayer.save()

    embed = Embed(title=f"Take care, {pkmn.displayName}!",
                  description=(f"You've sent {pkmn.displayName} back out "
                               "into the wild. Maybe you'll see them again "
                               "someday...\n\n"
                               f"You have paid {cost} LP to release this Pokemon."),
                  color=CardType.Trainer)
    embed.set_thumbnail(pkmn.spriteImageUrl)

    return {ReturnField.Embeds: [embed]}

def unboxedpokemon4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for pkmn in currentPlayer.team + currentPlayer.pendingFromBox:
        nickname = pkmn.name if pkmn.name else "no nickname"
        name = f"{SpeciesMap[pkmn.species].displayName} ({nickname})"
        value = pkmn.id
        match_words = clean_and_split(name)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options

def boxedpokemon4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for pkmn in currentPlayer.box:
        nickname = pkmn.name if pkmn.name else "no nickname"
        name = f"{SpeciesMap[pkmn.species].displayName} ({nickname})"
        value = pkmn.id
        match_words = clean_and_split(name)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options
