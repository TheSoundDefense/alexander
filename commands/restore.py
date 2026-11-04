from coreclasses.Action import RestoreAction
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import Pokemon
from enums.actions import ActionType
from utils.action_guards import ActionGuard, execute_single_player_checks

def restore_checks(userid: str, itemName: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(exceptFor=ActionType.Restore)])
    if not ok:
        return False, err

def restore_backend():
    pass
