from interactions import Embed

from coreclasses.Action import StudyAction, CompletedChallengeAction
from coreclasses.GameState import GameState
from coreclasses.Player import CurrentPlayer, BasePlayer
from enums.actions import ActionType
from enums.messages import CardType, ReturnField
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.message_utils import error_embed, clean_and_split, unreachable_code_embed


def study_backend(userid, opponent):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # Perform basic checks.
    ok, err = execute_single_player_checks(userid, [ActionGuard.ActionsRemaining,
                                                    ActionGuard.MidAction(),
                                                    ActionGuard.IllegalInSummer,
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    # Make sure this is their first study action this turn
    if any(True for action in player.queuedActions if action.actionType == ActionType.Study):
        return error_embed("Give your brain a break! You can only study this hard once per turn.")

    # Make sure the player battled the specified opponent this turn
    # if not any (True for action in player.queuedActions
    #             if (hasattr(action, "battleId") and (action.opponent_name == opponent
    #                                                  or (hasattr(action, "opponent2_name") and action.opponent2Name == opponent)))
    #             or (isinstance(action, CompletedChallengeAction))):
    if opponent not in currentPlayer.studyableTrainers[gamestate.turn]:
        return error_embed(f"You haven't battled {opponent} this turn! "
                           f"You can only study players you've battled this turn.")

    # Make sure the player hasn't studied the specified opponent in the last 4 turns
    if opponent in player.recentlyStudied.values():
        turnStudied = [turn for turn in player.recentlyStudied if opponent in player.recentlyStudied[turn]][0]
        return error_embed(f"You already studied {opponent} on turn {turnStudied}. You won't get anything out of "
                           f"studying the same person over and over in quick succession. "
                           f"Try studying another trainer!\n"
                           f"You can study {opponent} again starting on turn {turnStudied + 4}.")

    # Apply study action to player
    action = StudyAction(opponent_name=opponent,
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
    resembed = Embed(title="One smart cookie",
                     description=f"Way to hit the books! Knowledge is power, and by studying your battle against "
                                 f"{opponent}, you and your partners have become even stronger than before.\n\n"
                                 f"{level_string}",
                     color=CardType.Trainer)
    resembed.set_thumbnail("https://encrypted-tbn0.gstatic.com/images?q=tbn:"
                           "ANd9GcSZVf1ATSloXRAqLpM-3aH4CQEtoYjajdoaBQ&s")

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
