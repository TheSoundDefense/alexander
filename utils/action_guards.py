from enum import auto, IntEnum

from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, PlayerNotFoundException
from enums.actions import ActionType
from enums.player import Start


class ActionGuard(IntEnum):
    ActionsRemaining = 1
    ProfessionActionsRemaining = auto()
    IllegalInSummer = auto()
    AppliesAction = auto()

    @classmethod
    def MidAction(cls, *, exceptFor: ActionType = None):
        return {"allowed": exceptFor}

# Single-player checks

def execute_single_player_checks(userid: str, checks: list[ActionGuard]) -> tuple[bool, str]:
    #return False, "Destined to Defend is now over. Thank you for playing!"
    try:
        basic_player = BasePlayer.load(userid)
    except PlayerNotFoundException:
        return False, "You are not registered as a player in the DTD game!"
    for check in checks:
        if isinstance(check, dict):
            ok, err = mid_action(basic_player, check["allowed"])
            if not ok:
                return False, err
            continue
        ok, err = ActionGuardMap[check](basic_player)
        if not ok:
            return False, err
    return True, ''

def actions_remaining(player: BasePlayer) -> tuple[bool, str]:
    """Ensure the player has some actions remaining."""
    if player.allActionsRemaining > 0:
        return True, ''
    return False, ("You do not have any actions remaining.")

def profession_actions_remaining(player: BasePlayer) -> tuple[bool, str]:
    """Ensure the player has some profession actions remaining."""
    if player.professionActionsRemaining > 0:
        return True, ''
    return False, ("You do not have any profession actions remaining.")

def mid_action(player: BasePlayer, exceptFor: ActionType = None) -> tuple[bool, str]:
    """Ensure the player is not in the middle of an action."""
    for action in player.queuedActions:
        if not not exceptFor and action.toJson()["actionType"] == exceptFor.value:
            continue
        if hasattr(action, "resolved") and not action.resolved:
            return False, ("You are in the middle of another action! You need to "
                           "finish that one before taking this action.")
    return True, ''

def illegal_in_summer(player: BasePlayer) -> tuple[bool, str]:
    """Marks actions that you can't spend summer actions on (study and event actions)."""
    if not GameState.load().summer or player.actionsRemaining > 0:
        return True, ''
    return False, ("You cannot execute this action over the summer.")

def applies_action(player: BasePlayer) -> tuple[bool, str]:
    """Marks commands that apply an action to the player's action queue."""
    if GameState.load().turn >= 11 and player.start == Start.GymTrainer and not player.turnedInStarter:
        return False, ("You've been detained for failing to turn in your starter in accordance with your "
                       "contract. (Please ping a GM for instructions)")
    return True, ''

# Multi-player checks

def execute_multi_player_checks(basic_players: list[BasePlayer], checks: list[ActionGuard]):
    for check in checks:
        ok, err = ActionGuardMap[check](basic_players)
        if not ok:
            return False, err
    return True, ''

ActionGuardMap = {
    ActionGuard.ActionsRemaining: actions_remaining,
    ActionGuard.ProfessionActionsRemaining: profession_actions_remaining,
    ActionGuard.MidAction: mid_action,
    ActionGuard.IllegalInSummer: illegal_in_summer,
    ActionGuard.AppliesAction: applies_action
}
