from interactions import Embed
from coreclasses.GameState import GameState
from coreclasses.Battle import (Battle, UnratedBattle, UnratedMultiBattle, RatedBattle, Duel, Skit, RatedPool,
                                BattleResult, MatchmakingError, ActiveBattles, InvalidBattleException)
from coreclasses.Player import BasePlayer, CurrentPlayer, PlayerNotFoundException
from coreclasses.Action import (NormalBattleAction, NormalMultiBattleAction, RatedBattleAction, SkitAction, DuelAction,
                                DuelReceiveAction)
from enums.battle import BattleType, ResultReport
from enums.actions import ActionType
from enums.messages import ReturnField
from enums.player import Currency
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.message_utils import error_embed, CardType, PlayerMessage, format_list_with_and, unreachable_code_embed
from utils.registry import PlayerRegistry


def create_battle(battleType: BattleType, turn: int, senderId: str, senderName: str, opponentId: str, opponentName: str,
                  allyId: str = None, allyName: str = None, opponent2Id: str = None, opponent2Name: str = None):
    # Create the appropriate battle object
    if battleType == BattleType.Unrated:
        battle = UnratedBattle(senderId=senderId, senderName=senderName,
                               opponentId=opponentId, opponentName=opponentName,
                               turn=turn)
    elif battleType == BattleType.UnratedMulti:
        battle = UnratedMultiBattle(senderId=senderId, senderName=senderName,
                                    opponentId=opponentId, opponentName=opponentName,
                                    allyId=allyId, allyName=allyName,
                                    opponent2Id=opponent2Id, opponent2Name=opponent2Name,
                                    turn=turn)
    elif battleType == BattleType.Rated:
        battle = RatedBattle(senderId=senderId, senderName=senderName,
                             opponentId=opponentId, opponentName=opponentName,
                             turn=turn)
    elif battleType == BattleType.Duel:
        battle = Duel(senderId=senderId, senderName=senderName,
                      opponentId=opponentId, opponentName=opponentName,
                      turn=turn)
    elif battleType == BattleType.Skit:
        battle = Skit(senderId=senderId, senderName=senderName,
                      opponentId=opponentId, opponentName=opponentName,
                      turn=turn)
    else:
        raise ValueError('Invalid battle type')
    battle.save()
    return battle


def battle_backend(battleType: BattleType, senderId: str, opponentId: str = None,
                   allyId: str = None, opponent2Id: str = None):
    # Sanitize inputs and gather basic info
    if senderId == opponentId:
        return error_embed("You can't battle yourself!")
    gameState = GameState.load()
    if not opponentId and battleType != BattleType.Rated:
        return error_embed("An opponent must be selected for all battles except rated battles.")
    sender = BasePlayer.load(senderId)

    checks = [ActionGuard.MidAction(),
              ActionGuard.AppliesAction]
    if ((battleType == BattleType.Rated and not sender.freeRatedBattleAvailable)
            or (battleType == BattleType.Duel and not CurrentPlayer.load(senderId).duelRefundableNow)):
        checks += [ActionGuard.ProfessionActionsRemaining,
                   ActionGuard.ActionsRemaining]
    if battleType == BattleType.Skit:
        checks += [ActionGuard.ActionsRemaining]
    ok, err = execute_single_player_checks(senderId, checks)
    if not ok:
        return error_embed(err)

    if battleType != BattleType.Rated:
        try:
            opponent = BasePlayer.load(opponentId)
        except PlayerNotFoundException:
            return error_embed("Your opponent input was invalid. Please select from the dropdown.")
    ally = None
    opponent2 = None
    if battleType == BattleType.UnratedMulti:
        if len([senderId, opponentId, allyId, opponent2Id]) > len({senderId, opponentId, allyId, opponent2Id}):
            return error_embed("One person can't fulfill two roles, you know? Make sure you're not choosing "
                               "the same player in two different dropdowns.")
        if not allyId or not opponent2Id:
            return error_embed("You *must* specify an ally and a second opponent in order to start a multi battle.")
        try:
            ally = BasePlayer.load(allyId)
        except PlayerNotFoundException:
            return error_embed("Your ally input was invalid. Please select from the dropdown.")
        try:
            opponent2 = BasePlayer.load(opponent2Id)
        except PlayerNotFoundException:
            return error_embed("Your opponent 2 input was invalid. Please select from the dropdown.")

    # Rated battle requests are sent to the rated battle pool for later matchmaking.
    # This can't be done if matchmaking is closed
    if battleType == BattleType.Rated:
        currentPlayer = CurrentPlayer.load(senderId)
        extraCost_string = ""
        aceLevel = sender.aceTrainerLevel
        bonus = False
        second_battle = False
        battles_done = sum([1 for action in sender.queuedActions if isinstance(action, RatedBattleAction)])
        if battles_done > 0:
            if sender.freeRatedBattleAvailable:
                bonus = True
            elif not any(action.second_battle for action in sender.queuedActions if isinstance(action, RatedBattleAction)):
                second_battle = True
                extraCost_string = "\n\nYou have lost 5 Wilds Points."
                if aceLevel < 4:
                    return error_embed("You've already signed up for a rated battle this turn. You must have an "
                                       "Ace Trainer Level of 3 or more to sign up for two rated battles in one turn.")
                if currentPlayer.currency[Currency.WildsPoints] < 5:
                    return error_embed("You must have at least 5 Wilds Points available to spend to sign up "
                                       "for a second rated battle.")
                if currentPlayer.totalMovement < 5:
                    return error_embed("You must have at least 5 movement available to spend to sign up "
                                   "for a second rated battle. This cost is lifted at Ace Trainer Level 5.")
                extraCost_string += "\nYou have lost 5 movement."
            else:
                return error_embed(f"Woah there, speedy! You've already signed up for {battles_done} "
                                   f"rated battle{'s' if battles_done != 1 else ''} this turn. "
                                   f"You can't sign up for any more.")
        pool = RatedPool.load()
        if not pool.openForSignups:
            return error_embed("Apologies, you've missed the deadline to register for rated battles for this turn. "
                               "Please try again next turn.")
        pool.register(userid=senderId, playerName=sender.playerName, wins=sender.ratedWins, battles=sender.ratedBattles)
        action = RatedBattleAction(second_battle=second_battle, bonus=bonus, turn=gameState.turn)
        sender.queueAction(action)
        sender.save()
        pool.save()

        # Report back to the user
        embed = Embed(title="Registration successful",
                      description=f"Thank you for registering for an official Laurum Ace Battle™. We will contact "
                                  f"you anon with your matchup. We -- and your fans -- expect great things from you!"
                                  f"{extraCost_string}",
                      color=CardType.Battle)
        return_fields = {ReturnField.Embeds: embed}
        return return_fields

    # If it's not a rated battle, create the battle object and save it to active_battles.json
    else:
        battle = create_battle(
            battleType=battleType, turn=gameState.turn,
            senderId=senderId, senderName=sender.playerName, opponentId=opponentId, opponentName=opponent.playerName,
            allyId=None if not ally else allyId, allyName=None if not ally else ally.playerName,
            opponent2Id=None if not ally else opponent2Id, opponent2Name=None if not ally else opponent2.playerName)

        # Create and queue the appropriate actions
        if battleType == BattleType.Unrated:
            senderAction = NormalBattleAction(opponent_id=opponentId, opponent_name=opponent.playerName,
                                              turn=gameState.turn, battleId=battle.battleId)
            opponentAction = NormalBattleAction(opponent_id=senderId, opponent_name=sender.playerName,
                                                turn=gameState.turn, battleId=battle.battleId)
        elif battleType == BattleType.UnratedMulti:
            senderAction = NormalMultiBattleAction(
                participants=[senderId, opponentId, allyId, opponent2Id], turn=gameState.turn, battleId=battle.battleId,
                opponent_name=opponent.playerName, ally_name=ally.playerName, opponent2_name=opponent2.playerName)
            opponentAction = NormalMultiBattleAction(
                participants=[senderId, opponentId, allyId, opponent2Id], turn=gameState.turn, battleId=battle.battleId,
                opponent_name=sender.playerName, ally_name=opponent2.playerName, opponent2_name=ally.playerName)
            allyAction = NormalMultiBattleAction(
                participants=[senderId, opponentId, allyId, opponent2Id], turn=gameState.turn, battleId=battle.battleId,
                opponent_name=opponent2.playerName, ally_name=sender.playerName, opponent2_name=opponent.playerName)
            opponent2Action = NormalMultiBattleAction(
                participants=[senderId, opponentId, allyId, opponent2Id], turn=gameState.turn, battleId=battle.battleId,
                opponent_name=ally.playerName, ally_name=opponent.playerName, opponent2_name=sender.playerName)
        elif battleType == BattleType.Duel:
            free = True if CurrentPlayer.load(senderId).duelRefundableNow else False
            senderAction = DuelAction(opponent_id=opponentId, opponent_name=opponent.playerName,
                                      turn=gameState.turn, free=free, battleId=battle.battleId)
            opponentAction = DuelReceiveAction(opponent_id=senderId, opponent_name=sender.playerName,
                                               turn=gameState.turn, battleId=battle.battleId)
        elif battleType == BattleType.Skit:
            senderAction = SkitAction(opponent_id=opponentId, opponent_name=opponent.playerName,
                                      turn=gameState.turn, sender=True, battleId=battle.battleId)
            opponentAction = SkitAction(opponent_id=senderId, opponent_name=sender.playerName,
                                        turn=gameState.turn, sender=False, battleId=battle.battleId)
        else:
            return unreachable_code_embed()


        sender.queueAction(senderAction)
        opponent.queueAction(opponentAction)
        sender.save()
        opponent.save()
        if battleType == BattleType.UnratedMulti:
            ally.queueAction(allyAction)
            opponent2.queueAction(opponent2Action)
            ally.save()
            opponent2.save()

        # Send a confirmation message to the sender
        # Send messages to all players involved
        return_fields = {ReturnField.Embeds: battle.creationConfirmation,
                         ReturnField.OtherPlayerMessages: battle.challengeMessage}
        if battleType == BattleType.UnratedMulti:
            return_fields[ReturnField.OtherPlayerMessages] += battle.allyInviteMessage

        return return_fields


def respond_backend(userid: str, battleId: str, accept: bool):
    if accept:
        try:
            battle = Battle.load(battleId)
        except ValueError:
            return error_embed("Battle not found. Please make sure to select from the dropdown.")

        # Confirm participant for battle
        if userid in battle.confirmedParticipants:
            return error_embed("You've already confirmed your participation in this battle.")
        battle.confirmParticipant(userid)
        battle.save()

        # Send a message to the user confirming the confirmation was successful
        return_fields = {ReturnField.Embeds: battle.confirmationConfirmation(userid)}

        # If all participants have confirmed their participation, let them all know so
        if battle.allConfirmed:
            return_fields[ReturnField.OtherPlayerMessages] = battle.allConfirmedMessage

    else:
        return_fields = cancel_backend(userid=userid, battleId=battleId)

    return return_fields


def cancel_backend(userid: str, battleId: str):
    try:
        battle = Battle.load(battleId)
    except InvalidBattleException:
        return error_embed("Battle not found. Please make sure to select from the dropdown.")

    if battle.battleType == BattleType.Rated:
        return error_embed("You can't cancel a rated battle after you already have your matchup! If you really can't "
                           "make it, please report that you've lost.")

    # Send a message to the user confirming the cancellation was successful
    # Send a message to all participants announcing the cancellation
    return_fields = {ReturnField.Embeds: battle.cancellationConfirmation(userid=userid),
                     ReturnField.OtherPlayerMessages: battle.battleCancelledMessage(userid=userid)}

    # Delete the battle and all relevant actions
    for playerId in battle.participants:
        player = BasePlayer.load(playerId)
        action = [action for action in player.queuedActions
                  if hasattr(action, 'battleId') and action.battleId == battle.battleId]
        if action:
            action = action[0]
            player.queuedActions.remove(action)
        else:
            print(f"An active_battles entry was created but not the corresponding actions. The entry has been erased.\n"
                  f"The participants were "
                  f"{format_list_with_and([battle.participants[p] for p in battle.participants])}.")
        player.save()
    battle.delete()

    return return_fields


def cancel_rated_backend(userid: str):
    pool = RatedPool.load()
    player = BasePlayer.load(userid)
    ratedBattleActions = [action for action in player.queuedActions if action.actionType == ActionType.RatedBattle]
    if not ratedBattleActions:
        return error_embed("You haven't signed up for any rated battles!")
    if any([action.opponent_id for action in ratedBattleActions]):
        return error_embed("You can't cancel a rated battle after you already have your matchup! If you really can't "
                           "make it, please report that you've lost.")

    # Remove the player's rated battle actions and RatedPool signup
    player.queuedActions = [action for action in player.queuedActions if action.actionType != ActionType.RatedBattle]
    pool.cancel_registrations(userid)
    player.save()
    pool.save()

    # Report back to the player
    embed = Embed(title="Cancellation successful",
                  description=f"All your signups for rated battles have been cancelled.",
                  color=CardType.Battle)

    return_fields = {ReturnField.Embeds: embed}

    return  return_fields


def report_results_backend(userid:str, battleId: str, won: bool,
                           my_unfainted: int = None, opponent_unfainted: int = None):
    try:
        battle = Battle.load(battleId)
    except ValueError:
        return error_embed("Battle not found. Please make sure to select from the dropdown.")

    # Check to make sure everyone has confirmed the battle. If not, kick them out
    if not battle.allConfirmed:
        return error_embed("You can't report on a battle that hasn't happened yet!\n"
                           "I mean... not everyone has agreed to the battle yet.\n"
                           "So there's no way it's happened yet.\n"
                           "...Right?")

    # Store the reported result in the battle object
    battle.reportResult(userid=userid, won=won)

    # If this is a rated battle and one of the players is over Ace Level 4 (New Star), unfainted pokemon must be recorded
    recordingUnfainted = False
    if isinstance(battle, RatedBattle):
        User = CurrentPlayer.load(userid)
        Opp = CurrentPlayer.load(battle.otherBattlerIDs(userid)[0])
        if User.aceTrainerLevel >= 4 or Opp.aceTrainerLevel >= 4:
            recordingUnfainted = True
            if my_unfainted == None and opponent_unfainted == None:
                return error_embed("This rated battle involves a trainer of rank New Star or higher; as such, you "
                                   "must report how many pokemon were left unfainted on each side.")
            my_unfainted = 0 if not my_unfainted else my_unfainted
            opponent_unfainted = 0 if not opponent_unfainted else opponent_unfainted
            battle.reportScore(userid=userid, user_mons_standing=my_unfainted, other_mons_standing=opponent_unfainted)

    # Check to see if everyone has reported
    if battle.allReported:

        # Make sure the results agree
        if not battle.reportsAgree:
            battle.save()
            return_fields = {ReturnField.Embeds: battle.reportConfirmation,
                             ReturnField.OtherPlayerMessages: battle.conflictingReportsMessage,
                             ReturnField.AdminMessages: battle.conflictingReportsAlertGM}
            return return_fields

        # Make sure the scores agree, if relevant
        if recordingUnfainted:
            if not battle.scoresAgree:
                battle.save()
                return_fields = {ReturnField.Embeds: battle.reportConfirmation,
                                 ReturnField.OtherPlayerMessages: battle.conflictingScoresMessage,
                                 ReturnField.AdminMessages: battle.conflictingScoresAlertGM}
                return return_fields

        # The battle is ready to be completed
        return_fields = complete_battle(battle, recordingUnfainted)
        return return_fields

    # Not everyone has reported yet; report back to the user
    battle.save()
    return_fields = {ReturnField.Embeds: battle.reportConfirmation}
    return return_fields


def complete_battle(battle: Battle, recordingUnfainted: bool):
    return_fields = {ReturnField.Embeds: battle.reportConfirmation,
                     ReturnField.OtherPlayerMessages: []}

    # Get a BasePlayer object for each participant and a participants list that holds all of them
    participants = [BasePlayer.load(p) for p in battle.participantIDs]

    for player in participants:
        # Report the result to the action
        action = battle.linkedAction(player)
        action.result = battle.resultReports[player.discordId]

        # Move the action to the end of the player's actionQueue
        player.queuedActions.remove(action)
        player.queueAction(action)

        # Duels are added to a player's duel history IF they are the one who used the Duel action
        if battle.battleType == BattleType.Duel and player.discordId == battle.sender:
            player.duelHistory.append(battle.get_BattleResult_obj(player.discordId))

        # Rated battles are added to a player's rated battle history
        if battle.battleType == BattleType.Rated:
            player.ratedBattleHistory.append(battle.get_BattleResult_obj(player.discordId,
                                                                         score_excused=not recordingUnfainted))

            # If it's a rated battle of sufficient level, report unfainted pokemon to the corresponding action
            if recordingUnfainted:
                action.player_mons_left = battle.scoreReports[player.discordId][0]
                action.opp_mons_left = battle.scoreReports[player.discordId][1]

        # Generate completion message
        return_fields[ReturnField.OtherPlayerMessages] += battle.allReportedMessage(player)
        player.save()

    # Move battle to finished_battles.json
    battle.move_to_finished_battles()

    return return_fields


def close_rated_signups_backend():
    registry = PlayerRegistry.load()
    gamestate = GameState.load()
    pool = RatedPool.load()

    # Close signups and create matchups
    try:
        pool.create_matchups()
    except MatchmakingError as e:
        return error_embed(str(e))
    pool.openForSignups = False

    battles = []
    for matchup in pool.matchups:
        # Create a battle for each matchup
        id1 = matchup[0]['userid']
        id2 = matchup[1]['userid']
        battle = RatedBattle(senderId=id1, senderName=registry[id1].playerName,
                             opponentId=id2, opponentName=registry[id2].playerName,
                             turn=gamestate.turn)
        battle.confirmedParticipants = [id1, id2]
        battle.save()
        battles.append(battle)

        # Update the players' actions with their opponent's info
        player1 = BasePlayer.load(id1)
        player2 = BasePlayer.load(id2)
        action1 = [action for action in player1.queuedActions
                   if action.actionType == ActionType.RatedBattle and not action.opponent_name][0]
        action2 = [action for action in player2.queuedActions
                   if action.actionType == ActionType.RatedBattle and not action.opponent_name][0]
        action1.opponent_id = id2
        action1.opponent_name = player2.playerName
        action1.battleId = battle.battleId
        action2.opponent_id = id1
        action2.opponent_name = player1.playerName
        action2.battleId = battle.battleId
        player1.save()
        player2.save()

    # If there's an odd number of players, adjust their action and create a message for the gym leaders
    if pool.oddOneOut:
        oddPlayer = BasePlayer.load(pool.oddOneOut["userid"])
        oddAction = [action for action in oddPlayer.queuedActions
                  if action.actionType == ActionType.RatedBattle and action.opponent_id == ''][0]
        oddAction.opponent_id = None
        oddAction.opponent_name = 'Gym Leader'
        oddAction.battleId = None
        oddPlayer.save()

        leaderMsg = Embed(title="This just in: Gym leaders invited to rated battle exhibition",
                          description=f"There's an odd number of participants in rated battles this turn, which means "
                                      f"a gym leader is invited to fight the strongest of the trainers who signed up. "
                                      f"This turn, that's {oddPlayer.playerName} ({oddPlayer.discordName}).\n\n"
                                      f"Once the battle is done, please use the /dtdadmin leader_ratedBattle_input command "
                                      f"to input the result.",
                          color=CardType.Battle)
        leaderMsgObj = [PlayerMessage(playerEmbeds=[leaderMsg])]

    # Create a message announcing the matchups in the announcements channel
    matchups_string = '\n'.join([f"{matchup[0]['name']} (<@{matchup[0]['userid']}>) vs "
                                 f"{matchup[1]['name']} (<@{matchup[1]['userid']}>)" for matchup in pool.matchups])
    odd_string = ''
    if pool.oddOneOut:
        odd_string = (f"\n\nLast -- but not least... {pool.oddOneOut['name']} (<@{pool.oddOneOut['userid']}>) "
                      f"will be taking on one of our esteemed gym leaders! Oh, it's a good day to be one of "
                      f"{pool.oddOneOut['name']}'s fans!")
    announcement = Embed(title="This turn's rated battle matchups are in!",
                         description=f"Thank you to everyone who signed up this turn. Without further ado, here are "
                                     f"your matchups!\n\n{matchups_string}{odd_string}\n\n"
                                     f"I don't know about you, folks, but I'm looking forward to some fantastic "
                                     f"battling this round. May the best trainer win!",
                         color=CardType.Battle)
    announcement.set_image("https://encrypted-tbn0.gstatic.com/images?q=tbn:"
                           "ANd9GcRiZ3sUBJd5KPRtkbVm6ovG42LUzGKB-MIdv0ZfqjYqvQ&s=10")
    uniqueIds = []
    for signup in pool.signups:
        uniqueId = signup['userid']
        if uniqueId not in uniqueIds:
            uniqueIds.append(uniqueId)
    mentions = '|| ' + ' '.join([f"<@{uniqueId}>" for uniqueId in uniqueIds]) + ' ||'
    announcementObj = [PlayerMessage(playerMessage=mentions, playerEmbeds=[announcement])]

    # Let the user know the operation was successful
    confirmation = Embed(title="Operation successful",
                         description=f"Matchups have been set up and signups have been closed.",
                         color=CardType.Battle)

    # Save the now-closed rated pool and return all messages
    pool.save()
    return_fields = {ReturnField.Announcement: announcementObj,
                     ReturnField.Embeds: confirmation}
    if pool.oddOneOut:
        return_fields[ReturnField.LeaderMessages] = leaderMsgObj

    return return_fields


def reset_rated_signups_backend():
    pool = RatedPool.load()
    pool.reset()
    confirmation = Embed(title="Operation successful",
                         description=f"All the old signups and matchups have been wiped. Signups are open once again!",
                         color=CardType.Battle)
    pool.save()

    return_fields = {ReturnField.Embeds: confirmation}
    return return_fields


def leader_rated_input_backend(player_won: bool, player_mons_left: int) -> dict:
    pool = RatedPool.load()
    player = BasePlayer.load(pool.oddOneOut["userid"])
    gameState = GameState.load()

    # Adjust corresponding action based on results
    action = [action for action in player.queuedActions
              if action.actionType == ActionType.RatedBattle and action.opponent_name == "Gym Leader"][0]
    if player_won:
        action.result = ResultReport.Win
        action.player_mons_left = player_mons_left
        action.opp_mons_left = 0
    else:
        action.result = ResultReport.Loss
        action.player_mons_left = 0
        action.opp_mons_left = 0

    # Add a BattleResult object to the player's rated battle history
    battleResult = BattleResult(opponents=["Gym Leader"], ally='', wasWon=player_won,
                                battleType=BattleType.Rated, turn=gameState.turn)
    player.ratedBattleHistory.append(battleResult)
    player.save()

    # Create a message to send to the player
    currentPlayer = CurrentPlayer.load(pool.oddOneOut["userid"])
    aceLevel = currentPlayer.aceTrainerLevel

    stipend = currentPlayer.stipendPayout
    followingInc = 0
    if aceLevel >= 2:
        followingInc = action.following_inc

    hotshot_string = ""
    unfainted_string = ""

    if player_won:
        message = ("You did it! You actually beat a Gym leader -- not in a Gym battle, but in a rated battle! "
                   "You took a brief look online and your fans are already having a field day. "
                   "What a day!\n"
                   "Only problem is: now that you've done it once, "
                   "you just might find yourself forced to do it all over again.")
        standingInc = 5 + (5*currentPlayer.streamerFollowing//100)
        if aceLevel >= 3:
            hotshot_string = "\nYour win brings you fame, and your fame brings you money -- 60 LP more per turn!"
        if aceLevel >= 4 and action.player_mons_left:
            unfainted_string = (f"\nYou won, and what's more -- at the end, you had pokemon still standing.\n"
                                f"Your brand grows as a result: {20 * action.player_mons_left} LP more per turn!")
    else:
        message = ("Well... you lost. Not what you wanted to show your fans, but Gym leaders are, at the end "
                   "of the day, good at what they do. There's no shame in losing to one.\n"
                   "At least, that's what you hope your fans are thinking.")
        standingInc = action.lossStanding_inc
    stipend_string = f"\n\nYou have received your stipend of {stipend} LP!" if stipend else '\n'
    standing_string = f"\nYour Ace Standing has increased by {standingInc}!"
    following_string = f"\nThe following for your stream has increased by {followingInc}!" if followingInc else ''
    level_string = f"\nYou and your pokemon have all gained one level!"
    playerMsg = Embed(title="So you thought you could take on a Gym leader off the job?",
                      description=f"{message}{stipend_string}{standing_string}{following_string}{level_string}"
                                  f"{hotshot_string}{unfainted_string}",
                      color=CardType.Battle)
    playerMsgObj = [PlayerMessage(playerId=player.discordId ,playerEmbeds=[playerMsg])]

    # Create a confirmation message to send to the gym leader
    leaderMsg = Embed(title="Rated battle input successful",
                      description=f"Thank you for helping make rated battles fun <3",
                      color=CardType.Battle)

    return_fields = {ReturnField.Embeds: leaderMsg,
                     ReturnField.OtherPlayerMessages: playerMsgObj}

    return return_fields


def trainers4autocomplete():
    # Get player registry
    playerRegistry = PlayerRegistry.load()
    options = []
    for discordId, registryEntry in playerRegistry:
        name = f"{registryEntry.playerName} ({registryEntry.discordName})"
        value = discordId
        match_words = ([registryEntry.playerName, registryEntry.discordName] +
                       registryEntry.playerName.split(" ") +
                       registryEntry.discordName.split(" "))
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options


def mybattles4autocomplete(userid, only_unconfirmed):
    # Get a list of all the user's active battles
    battles = ActiveBattles.load()
    if only_unconfirmed:
        my_battles = [btl for btl in battles.battles
                      if battles.battles[btl].userInBattle(userid) and not battles.battles[btl].userConfirmedForBattle(userid)]
    else:
        my_battles = [btl for btl in battles.battles if battles.battles[btl].userInBattle(userid)]

    # Create + format the values that get seen
    options = []
    for battleId in my_battles:
        btl = battles.battles[battleId]
        opponent_name = btl.participants[btl.opponent]
        sender_name = btl.participants[btl.sender]
        if btl.battleType == BattleType.UnratedMulti:
            ally_name = btl.participants[btl.ally]
            opponent2_name = btl.participants[btl.opponent2]
            my_battle_str = (f"Turn {btl.turn}: "
                             f"{sender_name} & {ally_name} vs {opponent_name} & {opponent2_name} - {btl.battleType.name}")
            my_battle_dict = {'name': my_battle_str, 'value': btl.battleId}
        else:
            my_battle_str = f"Turn {btl.turn}: {sender_name} vs {opponent_name} - {btl.battleType.name}"
            my_battle_dict = {'name': my_battle_str, 'value': btl.battleId}
        options.append(my_battle_dict)
    for battle in options:
        battle['match_words'] = battle['name'].split(' ')
    return options

