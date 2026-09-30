from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from utils.action_guards import ActionGuard, execute_single_player_checks

def box_checks(userid: str, pkmnId: str, store: bool):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return False, err

    currentPlayer = CurrentPlayer.load(userid)
    try:
        pkmn = currentPlayer.getPokemon(pkmnId)
    except PokemonNotFoundException as e:
        return False, str(e)

    if store:
        if any([p for p in currentPlayer.box if p.id == pkmnId]):
            return False, "This Pokemon is already in your box!"
    else:
        if any([p for p in currentPlayer.team if p.id == pkmnId]):
            return False, "This Pokemon is already on your team!"
        elif any([p for p in currentPlayer.pendingFromBox if p.id == pkmnId]):
            return False, ("This Pokemon is already being retrieved from "
                           "your box! It will be on your team next turn.")

def box_backend(userid: str, pkmnId: str, store: bool):
    pass

def release_checks(userid: str, pkmnId: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return False, err

def release_backend(userid: str, pkmnId: str):
    pass

def release_confirmed(userid: str, pkmnId: str):
    pass