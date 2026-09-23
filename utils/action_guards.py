from enum import auto, IntEnum

from coreclasses.Player import BasePlayer, PlayerNotFoundException

class ActionGuard(IntEnum):
    ActionsRemaining = 1
    ProfessionActionsRemaining = auto()
    MidAction = auto()

# Single-player checks

def execute_single_player_checks(userid: str, checks: list[ActionGuard]) -> tuple[bool, str]:
    try:
        basic_player = BasePlayer.load(userid)
    except PlayerNotFoundException:
        return False, "You are not registered as a player in the DTD game!"
    for check in checks:
        ok, err = ActionGuardMap[check](basic_player)
        if not ok:
            return False, err
    return True, ''

def actions_remaining(player: BasePlayer) -> tuple[bool, str]:
    """Ensure the player has some actions remaining."""
    if player.actionsRemaining > 0:
        return True, ''
    return False, ("You do not have any actions remaining.")

def profession_actions_remaining(player: BasePlayer) -> tuple[bool, str]:
    """Ensure the player has some profession actions remaining."""
    if player.professionActionsRemaining > 0:
        return True, ''
    return False, ("You do not have any profession actions remaining.")

def mid_action(player: BasePlayer) -> tuple[bool, str]:
    """Ensure the player is not in the middle of an action."""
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
}
