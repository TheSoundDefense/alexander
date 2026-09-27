from coreclasses.Player import BasePlayer
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.message_utils import error_embed, ReturnField

def undo_backend(userid: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return error_embed(err)
    
    basePlayer = BasePlayer.load(userid)
    undoAction = None
    for action in reversed(basePlayer.queuedActions):
        if action.skippable:
            continue
        if action.isActionLocked:
            err = f"Your last action:\n\n{action.displayString}\n\ncannot be undone."
            return error_embed(err)
        undoAction = action
        break
    if not undoAction:
        return error_embed("You have no actions this turn that can be undone.")

    normalizedId = undoAction.actionId.replace("-","_")
    confText = ("You are about to undo the following action:\n\n"
                f"{undoAction.displayString}\n\n"
                "Are you sure you want to undo this action?")
    message = createConfirmationMessage("undoconfirmation",
                                        confText,
                                        normalizedId)
    return message


def undo_confirmed(userid: str, actionId: str):
    basePlayer = BasePlayer.load(userid)
    undoAction = None
    for action in reversed(basePlayer.queuedActions):
        if action.skippable:
            continue
        if action.isActionLocked:
            err = f"Your last action:\n\n{action.displayString}\n\ncannot be undone."
            return error_embed(err)
        undoAction = action
        break
    if not undoAction:
        return error_embed("You have no actions this turn that can be undone.")
    if undoAction.actionId != actionId:
        return error_embed("You have taken another action since initiating this undo. "
                           "The undo operation has been cancelled.")

    basePlayer.queuedActions = [a for a in basePlayer.queuedActions
                                if a.actionId != actionId]
    basePlayer.save()

    message = f"Your last action:\n\n{undoAction.displayString}\n\nhas been undone."
    return {ReturnField.Message: message}
    