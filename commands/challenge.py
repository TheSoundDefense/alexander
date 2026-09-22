from interactions import Embed

from coreclasses.Action import ChallengeAction, completedChallengeAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import SpeciesMap
from data_private import leader_userids_dict, leader_discordNames_dict
from enums.actions import ActionType
from enums.battle import ResultReport
from enums.items import Badge, Plushie
from enums.messages import CardType
from info.gyms import badge_info, plushie_dict, badge_level_caps, badge_usable_pokemon, badge_lv3_reward_pkmn
from info.world import Cities
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.message_utils import error_embed, ReturnField, ordinal, PlayerMessage, clean_and_split, format_list_with_and
from utils.registry import PlayerRegistry


def challenge_backend(userid):
    Player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # ok, err = execute_single_player_checks(userid, [ActionGuard.ProfessionActionsRemaining])
    # if not ok:
    #     return error_embed(err)
    #
    # # Gyms can't be challenged on the first or final turns
    # if gamestate.turn == 1:
    #     return error_embed("The gyms aren't open yet! Gym leaders will start taking challenges on turn 2.")
    # if gamestate.turn == 20:
    #     return error_embed("The registration desk has closed for the end of the season. We apologize for the "
    #                        "inconvenience.")

    # Make sure the user hasn't already signed up for a challenge this turn
    if any([a for a in Player.queuedActions if isinstance(a, ChallengeAction)]):
        return error_embed("***Another*** one?!\n"
                           "You've already challenged one gym this turn -- that's the most you "
                           "can possibly do. Please wait until next turn to challenge more.")

    # Figure out what tile the user is on
    tile = currentPlayer.currentTile
    if tile.getCoordsString() in Cities.keys():
        badge = [badge for badge in badge_info if badge_info[badge]['city'] == Cities[tile]][0]
    else:
        return error_embed("Challenge? Challenge what gym?\n"
                           "There's no gym around here, not for miles. Head to a city and try again.")

    # Make sure this isn't a gym the user has already beaten (unless they have 8 badges in which case they can rematch)
    if badge in Player.badges and Player.gymTrainerLevel < 8:
        return error_embed("You already have this gym's badge! What are you challenging them again for?")

    # Create a ChallengeAction and add it to the player's queue
    Action = ChallengeAction(badge=badge,
                             result=ResultReport.Unreported,
                             turn=gamestate.turn)
    Player.queueAction(Action)
    Player.save()

    # Create an embed to send back to the user
    challenge_level = len(currentPlayer.badges) + 1
    resembed = Embed(title="The die is cast!",
                     description=f"{badge_info[badge]['leader']} has been notified of your challenge. Make sure to "
                                 f"come to the gym 30 minutes before your appointed battle.\n\nGood luck, challenger."
                                 f"\n\n"
                                 f"Your level cap is: {badge_level_caps[challenge_level] + Player.gymHandicap[badge]}. "
                                 f"Please limit your pokemon to this level.\n"
                                 f"You are allowed to bring {badge_usable_pokemon[challenge_level]} "
                                 f"pokemon to this battle.\n"
                                 f"Please DM or ping {leader_discordNames_dict[badge_info[badge]['leader']]} "
                                 f"to schedule your battle if you haven't already.",
                     color=CardType.Trainer)

    leader_id = leader_userids_dict[badge_info[badge_info[badge['leader']]]]
    trainer_string = f"{Player.playerName} ({Player.discordName})"
    badge_count_string = ordinal[challenge_level]

    # Make an embed to send to the Gym leader who's been challenged
    leader_embed = Embed(title="Badge challenge alert",
                         description=f"Heads up <@{leader_id}>, a new challenger approaches!\n"
                                     f"{trainer_string} wants to take you on for their "
                                     f"{badge_count_string} badge on Turn {gamestate.turn}!\n\n"
                                     f"Player level cap: {badge_level_caps[challenge_level] + Player.gymHandicap[badge]}\n"
                                     f"Format: {badge_usable_pokemon[challenge_level]} on {badge_usable_pokemon[challenge_level]}",
                         color=CardType.Battle)
    leader_message = PlayerMessage(playerEmbeds=[leader_embed])

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.LeaderMessages: leader_message}

    return return_fields


def complete_gym_challenge_backend(badge: Badge, userid: str, success: bool,
                                   plushie1: Plushie = None, plushie2: Plushie = None, plushie3: Plushie = None):
    player = BasePlayer.load(userid)

    # Check to make sure the user actually challenged that gym last turn
    challenge = player.challenge
    if not challenge:
        return error_embed(f"Challenge not found:\n"
                           f"That trainer didn't challenge for the {badge.name} last turn.")

    # Flip the action's result depending on how the trainer did
    if success:
        challenge.result = ResultReport.Win
    else:
        challenge.result = ResultReport.Loss

    # Award Plushies. Create a completedChallengeAction and put it into the player's action queue.
    # Allow for resubmissions of this command to edit the completedChallengeAction
    plushies = [p for p in [plushie1, plushie2, plushie3] if p]
    newAction = completedChallengeAction(badge=badge,
                                         result=challenge.result,
                                         turn=challenge.turn,
                                         plushies=plushies)
    alreadyCompletedActions = [a for a in player.queuedActions if a.actionType == ActionType.completedChallenge]
    if alreadyCompletedActions:
        alreadyCompletedActions[0] = newAction
    else:
        player.queuedActions.append(newAction)

    player.save()

    # Make an embed for the leader
    if success:
        plushieString = "\nYou have given them no plushies."
        if plushies:
            plushieString = f"\nYou have given them a commemorative {format_list_with_and([p.name for p in plushies])}."
        prizesString = ''
        if len(player.badges) == 2:
            prizesString = (f"\n\nYou just gave {player.playerName} their third badge! It's traditional that you should "
                            f"now award them a partner pokemon of their choice -- within reason, of course.\n"
                            f"The trainer may choose a pokemon within their specialties from the `Badge 3` section in "
                            f"the `Reward Pokemon` tab of the Pokepedia. Please use the `/dtdadmin award_pokemon` "
                            f"command to give them the pokemon they specify. If the pokemon they want isn't showing "
                            f"up as an option, they may need to lock in a new type specialization first. If they ask "
                            f"for a pokemon location instead, please use the `/dtdadmin share_pkmn_location` "
                            f"command instead.")
            if player.labAssistantLevel == player.aceTrainerLevel == player.explorerLevel == player.teamBreakLevel == 1:
                prizesString = (f"\n\nOh my, they also get *another* reward for making it to level 2 "
                                f"in a profession for the first time! Don't worry, though -- "
                                f"this doesn't go through you at all.")
        leader_embed = Embed(title="Result recorded",
                             description=f"You have awarded the {badge.name} to {player.playerName}. "
                                         f"Today, they join the proud ranks of those your gym has approved."
                                         f"{plushieString}{prizesString}",
                             color=CardType.Trainer)
        if badge_info[badge]['badge_url']:
            leader_embed.set_thumbnail(badge_info[badge]['badge_url'])
    else:
        leader_embed = Embed(title="Result recorded",
                             description=f"{player.playerName} did not earn the {badge.name} this day.",
                             color=CardType.Trainer)

    # Make an embed for the challenger
    leaderName = badge_info[badge]['leader']
    if success:
        plushieString = ''
        if plushies:
            plushieString = (f"You got a commemorative {format_list_with_and([p.name for p in plushies])} "
                             f"for your exceptional win.")
        prizesString = ''
        if len(player.badges) == 2:
            prizesString = (f"\n\nYou just got your third badge! In accordance with Laurumite tradition, "
                            f"{leaderName} will give you a new partner pokemon -- within reason. "
                            f"You may choose a pokemon within your specialties from the `Badge 3` section in "
                            f"the `Reward Pokemon` tab of the Pokepedia, then ask {leaderName} to grant "
                            f"you that pokemon. If the pokemon is from a 2nd type specialization, make sure "
                            f"that specialization is locked in or else {leaderName} won't be able to give you "
                            f"that pokemon.\n"
                            f"If none of the pokemon on offer interest you, you may instead ask the gym leader for "
                            f"the location of any pokemon and they will tell you what tile it can be found on.")
            if player.labAssistantLevel == player.aceTrainerLevel == player.explorerLevel == player.teamBreakLevel == 1:
                prizesString = (f"\n\nOh my, and you also get *another* reward for making it to level 2 "
                                f"in a profession for the first time! You can pick any pokemon from the "
                                f"`Profession 2` section in the `Reward Pokemon` tab of the Pokepedia, then use "
                                f"the `/dtd prize_pokemon` action to lock in your choice.")
        challenger_embed = Embed(title=f"{badge_info[badge]['name']} get!",
                                 description=f"Congratulations! By beating {leaderName} in a gym "
                                             f"challenge, you've obtained your {ordinal[len(player.badges) +1]} badge: "
                                             f"the {badge.name}!\n"
                                             f"Plus got a heart scale, too!\n\n"
                                             f"{plushieString}{prizesString}",
                                 color=CardType.Trainer)
    else:
        challenger_embed = Embed(title="Defeat...",
                                 description=f"Gym leaders are no pushovers; they're the region's most powerful "
                                             f"trainers. There's no shame in losing to them. Go to the pokemon center "
                                             f"and heal up -- it's training time.",
                                 color=CardType.Trainer)
    challenger_message = PlayerMessage(playerEmbeds=[challenger_embed])

    return_fields = {ReturnField.Embeds: leader_embed,
                     ReturnField.OtherPlayerMessages: challenger_message}

    return return_fields


def gymchallengers4autocomplete() -> list[dict]:
    registry = PlayerRegistry.load()
    options = []
    for userid, _ in registry.registryDict:
        player = BasePlayer.load(userid)
        openChallenges = [a for a in player.queuedActions
                         if isinstance(a, ChallengeAction)
                         and a.result == ResultReport.Unreported]
        if openChallenges:
            openChallenge = openChallenges[0]
            badgeText = openChallenge.badge.name
            name = f"{player.playerName} ({player.discordName}) - {badgeText}"
            value = player.discordId
            options.append({
                "name": name,
                "value": value,
                "match_words": [value] + clean_and_split(name)
            })
    return options

def plushies4autocomplete(badge: Badge) -> list[dict]:
    plushies = plushie_dict[badge]
    options = []
    for plushie in plushies:
        plushieInfo = plushies[plushie]
        name = f"{plushieInfo['plushie'].name} - {plushieInfo['achievement']}"
        value = plushieInfo['plushie']
        options.append({
            "name": name,
            "value": value,
            "match_words": [value] + clean_and_split(name)
        })
    return options
