from interactions import Embed

from coreclasses.Action import ChallengeAction, CompletedChallengeAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Tile import Tile
from data_private import leader_userids_dict, leader_discordNames_dict
from enums.actions import ActionType
from enums.battle import ResultReport
from enums.items import Badge, Plushie
from enums.messages import CardType
from info.gyms import badge_info, plushie_dict, badge_level_caps, badge_usable_pokemon
from info.world import Cities
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.confirmation import createConfirmationMessage
from utils.message_utils import error_embed, ReturnField, ordinal, PlayerMessage, clean_and_split, format_list_with_and
from utils.registry import PlayerRegistry

def challenge_checks(userid):
    Player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.ProfessionActionsRemaining,
                                                    ActionGuard.ActionsRemaining,
                                                    ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err
    
    # Gyms can't be challenged on the first or final turns
    if gamestate.turn == 1:
        return False, ("The gyms aren't open yet! Gym leaders will start taking challenges on turn 2.")
    if gamestate.turn == 20:
        return False, ("The registration desk has closed for the end of the season. We apologize for the "
                       "inconvenience.")

    # Make sure the user hasn't already signed up for a challenge this turn
    if any([a for a in Player.queuedActions if isinstance(a, ChallengeAction)]):
        return False, ("***Another*** one?!\n"
                       "You've already challenged one gym this turn -- that's the most you "
                       "can possibly do. Please wait until next turn to challenge more.")

    # Figure out what tile the user is on
    tile = currentPlayer.currentTile
    if tile.getCoordsString() in Cities.keys():
        badge = [badge for badge in badge_info if badge_info[badge]['city'] == Cities[tile.getCoordsString()]][0]
    else:
        return False, ("Challenge? Challenge what gym?\n"
                       "There's no gym around here, not for miles. Head to a city and try again.")

    # Make sure this isn't a gym the user has already beaten (unless they have 8 badges in which case they can rematch)
    if badge in currentPlayer.badges and currentPlayer.gymTrainerLevel < 9:
        return False, ("You already have this gym's badge! What are you challenging them again for?")

    # Cancel the registration if the leader has reached their challenge limit
    if gamestate.challengeCounts[badge]['count'] >= 8 and not gamestate.challengeCounts[badge]['override']:
        return False, (f"You went to the {badge_info[badge]['city']} Gym and reception told you the Gym is "
                       f"over capacity for signups. Their schedule is totally booked! Maybe sign up next turn?\n\n"
                       f"(Gym leaders only accept up to 8 challenges per turn. You may ask the Gym "
                       f"leader for an exception, but these limits are in place to prevent burnout; please "
                       f"accept if they say no.)")

    # Warn the player off if they have a pending challenge against this gym leader
    if Player.challenge and badge == Player.challenge.badge and Player.challenge.result == ResultReport.Unreported:
        return False, ("You haven't lost yet! Don't register for your next badge until your current challenge "
                       "to this gym is over.")

    return True, ""

def challenge_backend(userid):
    ok, err = challenge_checks(userid)
    if not ok:
        return error_embed(err)

    challengeCoords = CurrentPlayer.load(userid).currentTile.getCoordsString()
    normalizedCoords = challengeCoords.replace(",","__").replace("-","_")

    confText = ("This Gym Challenge cannot be undone. If you challenge this "
                "Gym, all the actions you have taken up to this point will "
                "be locked in.\n\n"
                "Are you sure you want to challenge this Gym?")
    message = createConfirmationMessage("challengeconfirmation",
                                        confText,
                                        normalizedCoords)
    return message


def challenge_confirmed(userid, challengeCoords: str):
    ok, err = challenge_checks(userid)
    if not ok:
        return error_embed(err)

    Player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # Figure out what tile the user is on
    tile = Tile.fromCoords(challengeCoords)
    if tile != currentPlayer.currentTile:
        return error_embed("You seem to have moved since attempting this "
                           "challenge action. The challenge has been "
                           "cancelled.")

    badge = [badge for badge in badge_info if badge_info[badge]['city'] == Cities[tile.getCoordsString()]][0]

    # Create a ChallengeAction and add it to the player's queue
    Action = ChallengeAction(badge=badge,
                             result=ResultReport.Unreported,
                             turn=gamestate.turn)
    Player.queueAction(Action)
    Player.save()

    # Add the challenge to the gym leader's challenge count
    gamestate.challengeCounts[badge]['count'] += 1
    gamestate.save()

    # Create an embed to send back to the user
    handicap = 0
    if badge in currentPlayer.gymHandicap:
        handicap = currentPlayer.gymHandicap[badge]
    challenge_level = len(currentPlayer.badges) + 1
    superTrainerBonus_string = "\n\nYou got 750 LP!" if currentPlayer.gymTrainerLevel >= 7 else ''
    resembed = Embed(title="The die is cast!",
                     description=f"{badge_info[badge]['leader']} has been notified of your challenge. Make sure to "
                                 f"come to the gym 30 minutes before your appointed battle.\n\nGood luck, challenger."
                                 f"\n\n"
                                 f"Your level cap is: {badge_level_caps[challenge_level] + handicap}. "
                                 f"Please limit your pokemon to this level if they are above it.\n"
                                 f"You are allowed to bring {badge_usable_pokemon[challenge_level]} "
                                 f"pokemon to this battle.\n"
                                 f"Please DM or ping {leader_discordNames_dict[badge_info[badge]['leader']]} "
                                 f"to schedule your battle if you haven't already."
                                 f"{superTrainerBonus_string}",
                     color=CardType.Trainer)

    leader_id = str(leader_userids_dict[badge_info[badge]['leader']])
    trainer_string = f"{Player.playerName} ({Player.discordName})"

    # Make an embed to send to the Gym leader who's been challenged
    showdown_string = f"\nShowdown username: {Player.showdownName}" if Player.showdownName else ""
    if challenge_level == 8:
        challenge_string = f"{trainer_string} wants to take you on for their eighth badge"
    elif challenge_level > 8:
        challenge_string = f"{trainer_string} already has all 8 badges, but they want to challenge you to a rematch"
    else:
        challenge_string = (f"{trainer_string} wants to take you on for their {ordinal[challenge_level]} "
                            f"(possibly {ordinal[challenge_level + 1]}) badge")
    leader_embed = Embed(title="Badge challenge alert",
                         description=f"Heads up {badge_info[badge]['leader']}, "
                                     f"a new challenger approaches the {badge_info[badge]['city']} Gym!\n"
                                     f"{challenge_string} on Turn {gamestate.turn + 1}!\n\n"
                                     f"Player level handicap: +{handicap} levels above cap\n"
                                     f"Format (assuming {ordinal[challenge_level]} badge): "
                                     f"{badge_usable_pokemon[challenge_level]} on {badge_usable_pokemon[challenge_level]}"
                                     f"{showdown_string}",
                         color=CardType.Battle)
    leader_mention = f"<@{leader_id}>"
    leader_message = PlayerMessage(playerMessage=leader_mention, playerEmbeds=[leader_embed])

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.LeaderMessages: [leader_message]}

    return return_fields


def complete_gym_challenge_backend(badge: Badge, userid: str, success: bool,
                                   plushie1: Plushie = None, plushie2: Plushie = None, plushie3: Plushie = None):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)

    # Make sure there aren't duplicate plushies
    plushies = [p for p in [plushie1, plushie2, plushie3] if p]
    if any(plushies.count(x) > 1 for x in plushies):
        return error_embed("You can't give out two copies of the same plushie!")

    # Check to make sure the user actually challenged that gym last turn
    challenge = player.challenge
    if not challenge:
        return error_embed(f"Challenge not found:\n"
                           f"That trainer didn't challenge for the {badge.value} last turn.")
    if badge != challenge.badge:
        return error_embed(f"{player.playerName} didn't challenge {badge_info[badge]['leader']}, "
                           f"they challenged {badge_info[challenge.badge]['leader']}!")

    # Flip the action's result depending on how the trainer did
    if success:
        challenge.result = ResultReport.Win
    else:
        challenge.result = ResultReport.Loss

    # Award Plushies. Create a CompletedChallengeAction and put it into the player's action queue.
    # Allow for resubmissions of this command to edit the CompletedChallengeAction
    newAction = CompletedChallengeAction(badge=badge,
                                         result=challenge.result,
                                         turn=challenge.turn + 1,
                                         plushies=plushies)
    alreadyCompletedActions = [a for a in player.queuedActions if a.actionType == ActionType.CompletedChallenge]
    if alreadyCompletedActions:
        player.queuedActions = [action if action.actionType != ActionType.CompletedChallenge else newAction
                                for action in player.queuedActions]
    else:
        player.queuedActions.append(newAction)

    player.save()

    # Determine whether the player got to level 2 in a profession for the first time
    professionPrize = False
    if success:
        if len(player.badges) == 0 and (currentPlayer.labAssistantLevel <= 1
                                        and currentPlayer.aceTrainerLevel <=1
                                        and currentPlayer.explorerLevel <= 1
                                        and currentPlayer.teamBreakLevel <= 1):
            professionPrize = True

    # Make an embed for the leader
    if success:
        plushieString = "\nYou have given them no plushies."
        if plushies:
            plushieString = f"\nYou also gave them a commemorative {format_list_with_and([p.value for p in plushies])}."
        prizesString = ''
        if len(player.badges) == 2:
            prizesString = (f"\n\nYou just gave {player.playerName} their third badge! It's traditional that you should "
                            f"now award them a partner pokemon of their choice -- within reason, of course.\n"
                            f"The trainer may choose a pokemon within their specialties from the `Badge 3` section in "
                            f"the `Reward Pokemon` tab of the Pokepedia. Please use the `/dtdadmin third_badge_reward` "
                            f"command to give them the pokemon they specify. If the pokemon they want isn't showing "
                            f"up as an option, they may need to lock in a new type specialization first. If they ask "
                            f"for a pokemon location instead, please make sure to mark that in the `wants_info` field.")
        if professionPrize:
            prizesString += (f"\n\nOh my, they *also* get a reward for making it to level 2 "
                             f"in a profession for the first time! Don't worry, though -- "
                             f"this doesn't go through you at all.")
        leader_embed = Embed(title="Result recorded",
                             description=f"You have awarded the {badge.value} to {player.playerName}. "
                                         f"Today, they join the proud ranks of those your gym has approved."
                                         f"{plushieString}{prizesString}",
                             color=CardType.Trainer)
    else:
        leader_embed = Embed(title="Result recorded",
                             description=f"{player.playerName} did not earn the {badge.value} this day.",
                             color=CardType.Trainer)

    # Make an embed for the challenger
    leaderName = badge_info[badge]['leader']
    if success:
        plushieString = ''
        if plushies:
            plushieString = (f"You got a commemorative {format_list_with_and([p.value for p in plushies])} "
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
                            f"If none of the pokemon on offer interest you, you may instead ask the Gym Leader for "
                            f"the location of any pokemon within their three specializations "
                            f"and they will tell you what tile it can be found on.")
        if professionPrize:
            prizesString += (f"\n\nOh my, and you also get *another* reward for making it to level 2 "
                             f"in a profession for the first time! You can pick any pokemon from the "
                             f"`Profession 2` section in the `Reward Pokemon` tab of the Pokepedia, then use "
                             f"the `/dtd prize_pokemon` action to lock in your choice.")
        teraString = "\nYou got a Tera Blast TM!" if len(player.badges) == 4 else ''
        compVoucherString = ("\nYou got a Competitive Item Voucher! You can redeem this with the `/voucher` command "
                             "for any one competitive item.") if currentPlayer.gymTrainerLevel >= 6 else ''
        heartScaleString = "Plus you got a heart scale, too!\n" if badge not in currentPlayer.badges else ''
        bonusActionString = "\nYou get a bonus regular action to use however you see fit!" \
            if not success and len(player.badges) == 7 else ""
        challengeLevel = min(len(player.badges) + 1, 8)
        challenger_embed = Embed(title=f"{badge.value} get!",
                                 description=f"Congratulations! By beating {leaderName} in a gym "
                                             f"challenge, you've obtained your {ordinal[len(player.badges) +1]} badge: "
                                             f"the {badge.value}!\n"
                                             f"You got {150 * challengeLevel} LP!\n"
                                             f"{heartScaleString}\n"
                                             f"{plushieString}{prizesString}{teraString}{compVoucherString}"
                                             f"{bonusActionString}",
                                 color=CardType.Trainer)
    else:
        challenger_embed = Embed(title="Defeat...",
                                 description=f"Gym leaders are no pushovers; they're the region's most powerful "
                                             f"trainers. There's no shame in losing to them. Go to the pokemon center "
                                             f"and heal up -- it's training time.",
                                 color=CardType.Trainer)
    challenger_message = PlayerMessage(playerId=player.discordId, playerEmbeds=[challenger_embed])

    return_fields = {ReturnField.Embeds: leader_embed,
                     ReturnField.OtherPlayerMessages: [challenger_message]}

    return return_fields


def override_challenge_limit_backend(badge: Badge) -> dict:
    gamestate = GameState.load()
    if gamestate.challengeCounts[badge]['override']:
        gamestate.challengeCounts[badge]['override'] = False
        toggleOn = False
    else:
        gamestate.challengeCounts[badge]['override'] = True
        toggleOn = True

    gamestate.save()

    onOff = 'on' if toggleOn else 'off'
    if toggleOn:
        description = (f"The {badge_info[badge]['city']} Gym will now take challenges beyond its usual limit of 8 "
                       f"challenges per turn. If you wish to switch the override back off, please use this command "
                       f"again. Overrides are automatically reset to \"off\" at the end of each turn.")
    else:
        description = (f"The {badge_info[badge]['city']} Gym will now NO LONGER challenges beyond its usual limit of 8 "
                       f"challenges per turn. If you wish to switch the override back on, please use this command "
                       f"again. Overrides are automatically reset to \"off\" at the end of each turn.")
    resembed = Embed(title=f"Your challenge limit override has been switched {onOff}",
                             description=description,
                             color=CardType.Trainer)

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields


def gymchallengers4autocomplete() -> list[dict]:
    registry = PlayerRegistry.load()
    options = []
    processedOptions = []
    for userid, _ in registry:
        player = BasePlayer.load(userid)
        if player.challenge:
            badgeText = player.challenge.badge.value
            name = f"{player.playerName} ({player.discordName}) - {badgeText}"
            value = player.discordId
            if player.challenge.result == ResultReport.Unreported:
                options.append({
                    "name": name,
                    "value": value,
                    "match_words": [value] + clean_and_split(name)
                })
            else:  # Putting completed challenges at the bottom of the list
                processedOptions.append({
                    "name": name + " [processed]",
                    "value": value,
                    "match_words": [value] + clean_and_split(name)
                })
    return options + processedOptions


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
