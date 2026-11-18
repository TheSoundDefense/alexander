from interactions import Embed
from abc import ABC, abstractmethod
from dataclasses import dataclass
from copy import deepcopy
from random import shuffle
import uuid
import json

from info.state_files import ACTIVE_BATTLES_STATE_FILE, FINISHED_BATTLES_STATE_FILE, RATED_POOL_STATE_FILE
from enums.actions import ActionType
from enums.battle import BattleType, ResultReport, ParticipantType
from utils.locks import GetStateLock
from utils.state_io import read_state_json, write_state_json
from utils.message_utils import PlayerMessage, CardType, format_list_with_and, unreachableCodeException


class InvalidBattleException(Exception):
    pass

class UnfinishedBattleException(Exception):
    pass

class MatchmakingError(Exception):
    pass

# Every Battle class must inherit from this class.
class Battle(ABC):
    _registry = {}

    def __init__(self,
                 senderId,
                 senderName,
                 opponentId,
                 opponentName,
                 turn: int,
                 battleId: str = None,
                 confirmedParticipants: list[str] = None,
                 resultReports: dict[str, ResultReport] = None):
        self.turn = turn
        self.participants: dict[str, str] = {senderId: senderName,
                                             opponentId: opponentName}
        self.battleId = battleId
        if battleId == None:
            self.battleId = str(uuid.uuid1())
        self.confirmedParticipants = confirmedParticipants
        if confirmedParticipants == None:
            self.confirmedParticipants: list[str] = [senderId]
        self.resultReports = resultReports
        if not resultReports:
            self.resultReports = {}

    @property
    def sender(self) -> str:
        pKeys = self.participantIDs
        return pKeys[ParticipantType.Sender.value]

    @property
    def opponent(self) -> str:
        pKeys = self.participantIDs
        return pKeys[ParticipantType.Opponent.value]

    @property
    def participantIDs(self) -> list[str]:
        uids = list(self.participants.keys())
        return uids

    def otherBattlerIDs(self, userid) -> list[str]:
        uids = [uid for uid in self.participantIDs if uid != userid]
        return uids

    def otherBattlersString(self, userid) -> str:
        names = format_list_with_and([self.participants[uid] for uid in self.participantIDs if uid != userid])
        return names

    @property
    def allConfirmed(self) -> bool:
        return all([True if b in self.confirmedParticipants else False for b in self.participantIDs])

    @property
    def allReported(self) -> bool:
        return all([True if b in list(self.resultReports.keys()) else False for b in self.participantIDs])

    @property
    def reportsAgree(self) -> bool:
        if self.allReported:
            if self.resultReports[self.sender] != self.resultReports[self.opponent]:
                return True
        return False

    @property
    def reportsString(self) -> str:
        result_TL = {ResultReport.Win: "won", ResultReport.Loss: "lost"}
        whoSaidWhat_string = '\n'.join([f"{self.participants[p]} says they {result_TL[self.resultReports[p]]}."
                                        for p in self.participantIDs])
        return whoSaidWhat_string

    def confirmParticipant(self, userid: str):
        if not userid in self.participantIDs:
            raise ValueError(f"Player with ID {userid} not present in identified battle")
        if userid in self.confirmedParticipants:
            raise ValueError(f"Player has already confirmed their participation in this battle")
        self.confirmedParticipants.append(userid)

    def reportResult(self, userid: str, won: bool):
        if won:
            self.resultReports[userid] = ResultReport.Win
        if not won:
            self.resultReports[userid] = ResultReport.Loss

    def userInBattle(self, userid: str) -> bool:
        return userid in self.participantIDs

    def userConfirmedForBattle(self, userid: str) -> bool:
        return userid in self.confirmedParticipants

    @property
    @abstractmethod
    def battleType(self) -> BattleType:
        pass

    @property
    @abstractmethod
    def battleTypeString(self) -> BattleType:
        pass

    @property
    def creationConfirmation(self) -> Embed:
        # Write a message to the sender confirming the operation was successful
        embed = Embed(title=f"**If two trainers' eyes meet, they have to battle.**",
                      description=f"You have challenged {self.participants[self.opponent]} to {self.battleTypeString}! \n"
                                  f"{self.participants[self.opponent]} has been informed. The ball's in their court now...",
                      color=CardType.Battle)
        embed.set_thumbnail('https://ssb.wiki.gallery/images/7/7b/Pok%C3%A9_Ball_Origin.png')
        return embed

    @property
    def challengeMessage(self) -> list[PlayerMessage]:
        embed = Embed(title="Battle!",
                      description=(f"Attention {self.participants[self.opponent]}! "
                                   f"You have been challenged to a battle by {self.participants[self.sender]}.\n"
                                   f"This is a one-on-one {self.battleType.value}.\n\n"
                                   f"Please respond to the challenge using the `/dtdbattle respond` slash command."),
                      color=CardType.Battle)
        embed.set_thumbnail("https://ssb.wiki.gallery/images/7/7b/Pok%C3%A9_Ball_Origin.png")
        messageObj = PlayerMessage(playerId=self.opponent, playerEmbeds=[embed])
        return [messageObj]

    def cancellationConfirmation(self, userid) -> Embed:
        embed = Embed(title="Challenge successfully deleted!",
                      description=f"You have cancelled the proposed {self.battleType.value} "
                                  f"with {self.otherBattlersString(userid)}.\n",
                      color=CardType.Battle)
        embed.set_thumbnail("https://img.freepik.com/free-psd/red-circle-button-with-white-x-wrong-incorrect"
                            "-no-cancel-deny-refuse_84443-55687.jpg")
        return embed

    def battleCancelledMessage(self, userid) -> list[PlayerMessage]:
        messages = []
        for uid in self.otherBattlerIDs(userid):
            participants_string = ""
            if self.battleType == BattleType.UnratedMulti:
                participants_string = (f" with the following participants: "
                                       f"{self.participants[userid]}, {self.otherBattlersString(userid)}")
            embed = Embed(title="Battle cancelled",
                          description=f"{self.participants[userid]} has cancelled the {self.battleType.value} "
                                      f"you were planning on having{participants_string}.",
                          color=CardType.Battle)
            messageObj = PlayerMessage(playerId=uid, playerEmbeds=[embed])
            messages.append(messageObj)
        return messages

    def confirmationConfirmation(self, userid) -> Embed:
        embed = Embed(title="Challenge accepted",
                      description=f"You have confirmed your participation in the upcoming {self.battleType.value} "
                                  f"with {self.otherBattlersString(userid)}. Best of luck!",
                      color=CardType.Battle)
        return embed

    @property
    def allConfirmedMessage(self) -> list[PlayerMessage]:
        messages = []
        for uid in self.participantIDs:
            embed = Embed(title="Spotlight!",
                          description=f"All participants in the {self.battleType.value} with "
                                      f"{self.otherBattlersString(uid)} have confirmed their participation.\n"
                                      f"Let's get this show on the road!\n\n"
                                      f"Make sure to check your battle card to see what your team should be "
                                      f"for the {self.battleType.value}.",
                          color=CardType.Battle)
            embed.set_thumbnail("https://media.discordapp.net/attachments/1457436938456928431/1544739463983407184/"
                                "image.psd28.png?ex=6a999a3c&is=6a9848bc&hm=4f5c6da5991085099bca32aa04c03616043b4e"
                                "d143a162c915969247d9dca370&=&format=webp&quality=lossless")
            messageObj = PlayerMessage(playerId=uid, playerEmbeds=[embed])
            messages.append(messageObj)
        return messages

    @property
    def reportConfirmation(self) -> Embed:
        embed = Embed(title="Result recorded successfully!",
                      description="Thank you for logging your battle. Your rewards will come in once all "
                                  "participants have reported their results.",
                      color=CardType.Battle)
        return embed

    @property
    def conflictingReportsMessage(self) -> list[PlayerMessage]:
        messages = []
        for uid in self.participantIDs:
            embed = Embed(title="We're getting mixed messages here...",
                          description=f"You and the other battler(s) have given "
                                      f"conflicting reports on who won the battle:"
                                      f"\n{self.reportsString}"
                                      f"\n\nA GM has been contacted for assistance.",
                          color=CardType.Battle)
            messageObj = PlayerMessage(playerId=uid, playerEmbeds=[embed])
            messages.append(messageObj)
        return messages

    @property
    def conflictingReportsAlertGM(self) -> list[PlayerMessage]:
        embed = Embed(title="Houston, we have a disagreement",
                      description=f"A group of players held a {self.battleType.value} on turn {self.turn}. When "
                                  f"they filled out their result reports, however, they disagreed on who won:"
                                  f"\n\n{self.reportsString}\n\n"
                                  f"Could someone please step in to sort this out? This can be solved by "
                                  f"just having the player who misreported fill out their report again but correctly.",
                      color=CardType.Battle)
        messageObj = PlayerMessage(playerEmbeds=[embed])
        return [messageObj]

    @abstractmethod
    def allReportedMessage(self, player) -> list[PlayerMessage]:
        pass

    def save(self):
        with GetStateLock(ACTIVE_BATTLES_STATE_FILE):
            active_battles = read_state_json(ACTIVE_BATTLES_STATE_FILE)
            active_battles[self.battleId] = self.toJson()
            write_state_json(ACTIVE_BATTLES_STATE_FILE, active_battles)

    @classmethod
    def load(cls, battleId) -> Battle:
        with GetStateLock(ACTIVE_BATTLES_STATE_FILE):
            active_battles = read_state_json(ACTIVE_BATTLES_STATE_FILE)
        if battleId not in active_battles:
            raise InvalidBattleException(f"No active battle found with ID {battleId}.")
        return cls.fromJson(active_battles[battleId])

    def linkedAction(self, basePlayer):
        action = [action for action in basePlayer.queuedActions
                  if hasattr(action, 'battleId') and action.battleId == self.battleId][0]
        return action

    def currentPlayerBeforeBattle(self, basePlayer):
        currentPlayer = deepcopy(basePlayer)
        action = self.linkedAction(basePlayer)
        actionIndex = basePlayer.queuedActions.index(action)
        currentPlayer.queuedActions = currentPlayer.queuedActions[:actionIndex]
        for action in currentPlayer.queuedActions:
            action.updatePlayer(currentPlayer)
        return currentPlayer

    def get_BattleResult_obj(self, userid: str, score_excused: bool = True) -> BattleResult:
        if not self.reportsAgree or (isinstance(self, RatedBattle) and (not score_excused and not self.scoresAgree)):
            raise UnfinishedBattleException(f"The {self.battleType.value} with ID {self.battleId} "
                                            f"is not fully reported yet, so a BattleResult object can't be made")
        if isinstance(self, UnratedMultiBattle):
            opponents = self.opponentTeam(userid)
            ally = self.ally
        else:
            opponents = self.opponent
            ally = ''
        won: bool = True if self.resultReports[userid] == ResultReport.Win else False
        battleResult = BattleResult(opponents=opponents,
                                    ally=ally,
                                    wasWon=won,
                                    battleType=self.battleType,
                                    turn=self.turn)
        return battleResult

    def delete(self):
        with GetStateLock(ACTIVE_BATTLES_STATE_FILE):
            active_battles = read_state_json(ACTIVE_BATTLES_STATE_FILE)
            active_battles.pop(self.battleId)
            write_state_json(ACTIVE_BATTLES_STATE_FILE, active_battles)

    def move_to_finished_battles(self):
        finished_battles = FinishedBattles.load()
        finished_battles.newEntry(self)
        self.delete()

    def toJson(self):
        jsonObj = {}
        jsonObj["battleType"] = self.battleType
        jsonObj["battleId"] = self.battleId
        jsonObj["turn"] = self.turn
        jsonObj["participants"] = self.participants
        jsonObj["confirmedParticipants"] = self.confirmedParticipants
        if self.resultReports:
            jsonObj["resultReports"] = {id: report.name for id, report in self.resultReports.items()}
        if hasattr(self, 'scoreReports') and self.scoreReports:
            jsonObj["scoreReports"] = {id: report for id, report in self.scoreReports.items()}
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj):
        data = {}
        battleType = BattleType(jsonObj["battleType"])
        data["battleId"] = jsonObj["battleId"]
        data["turn"] = jsonObj["turn"]
        participants = jsonObj["participants"]
        pKeys = list(participants.keys())
        data["senderId"] = pKeys[ParticipantType.Sender.value]
        data["senderName"] = participants[pKeys[ParticipantType.Sender.value]]
        data["opponentId"] = pKeys[ParticipantType.Opponent.value]
        data["opponentName"] = participants[pKeys[ParticipantType.Opponent.value]]
        if battleType == BattleType.UnratedMulti:
            data["allyId"] = pKeys[ParticipantType.Ally.value]
            data["allyName"] = participants[pKeys[ParticipantType.Ally.value]]
            data["opponent2Id"] = pKeys[ParticipantType.Opponent2.value]
            data["opponent2Name"] = participants[pKeys[ParticipantType.Opponent2.value]]
        data["confirmedParticipants"] = jsonObj["confirmedParticipants"]
        if 'resultReports' in jsonObj:
            data["resultReports"] = {id: ResultReport[report] for id, report in jsonObj["resultReports"].items()}
        if 'scoreReports' in jsonObj:
            data["scoreReports"] = {id: report for id, report in jsonObj["scoreReports"].items()}

        if cls is Battle:
            if not battleType or battleType not in cls._registry:
                raise ValueError(f"BattleType {battleType.value} ({battleType.value}) is not valid or not "
                                 f"recognized as a child of the Battle class")

            child_class = cls._registry[battleType]
            return child_class(**data)

        return cls(**data)


class UnratedBattle(Battle):

    @property
    def battleType(self) -> BattleType:
        return BattleType.Unrated

    @property
    def battleTypeString(self) -> str:
        return "an unrated battle"

    def allReportedMessage(self, player) -> list[PlayerMessage]:
        currentPlayer = self.currentPlayerBeforeBattle(player)
        # Give out stipend if this is the player's first battle this turn
        stipend = currentPlayer.stipendPayout

        # Increase Ace Standing if ace level is at least 2 and this is one of the first two unranked battles this turn
        standingInc = None
        linkedAction = self.linkedAction(player)
        if player.aceTrainerLevel >= 2:
            if sum([1 for action in currentPlayer.queuedActions
                    if action.actionType == ActionType.NormalBattle or action.actionType == ActionType.NormalMultiBattle]) < 2:
                standingInc = linkedAction.aceStanding_inc

        stipend_string = f"\n\nYou have received your stipend of {stipend} LP!" if stipend else '\n'
        standing_string = f"\nYour Ace Standing has increased by {standingInc}." if standingInc else ''
        winloss_string = "won" if self.resultReports[player.discordId] == ResultReport.Win else "lost"
        embed = Embed(title="This battle is history!",
                      description=f"You faced off against {self.otherBattlersString(player.discordId)} in "
                                  f"an unrated battle and {winloss_string}. "
                                  f"Now to see what further adventure awaits you on your journey!"
                                  f"{stipend_string}{standing_string}",
                      color=CardType.Battle)
        messageObj = PlayerMessage(playerId=player.discordId, playerEmbeds=[embed])
        return [messageObj]


class RatedBattle(Battle):
    def __init__(self,
                 senderId: str,
                 senderName: str,
                 opponentId: str,
                 opponentName: str,
                 turn: int,
                 battleId: str = None,
                 confirmedParticipants: list[str] = None,
                 resultReports: dict[str, ResultReport] = None,
                 scoreReports: dict[str, tuple[int, int]] = None):
        super().__init__(senderId, senderName, opponentId, opponentName, turn, battleId, confirmedParticipants, resultReports)
        if not scoreReports:
            scoreReports = {}
        self.scoreReports = scoreReports

    @property
    def battleType(self) -> BattleType:
        return BattleType.Rated

    @property
    def battleTypeString(self) -> str:
        return "a rated battle"

    def reportScore(self, userid: str, user_mons_standing: int, other_mons_standing: int):
        self.scoreReports[userid] = (user_mons_standing, other_mons_standing)

    @property
    def scoresAgree(self):
        if self.allReported:
            if list(self.scoreReports[self.sender]) == list(self.scoreReports[self.opponent])[::-1]:
                return True
        return False

    @property
    def scoreReportsString(self) -> str:
        whoSaidWhat_string = '\n'.join([f"{self.participants[p]} says their unfainted mons numbered "
                                        f"{self.scoreReports[p][0]} and their opponent's {self.scoreReports[p][1]}."
                                        for p in self.participantIDs])
        return whoSaidWhat_string

    @property
    def conflictingScoresMessage(self) -> list[PlayerMessage]:
        messages = []
        for uid in self.participantIDs:
            embed = Embed(title="We're getting mixed messages here...",
                          description=f"You and your opponent have given conflicting reports on how "
                                      f"many pokemon were left standing at the end of the battle:"
                                      f"\n{self.scoreReportsString}"
                                      f"\n\nA GM has been contacted for assistance.",
                          color=CardType.Battle)
            messageObj = PlayerMessage(playerId=uid, playerEmbeds=[embed])
            messages.append(messageObj)
        return messages

    @property
    def conflictingScoresAlertGM(self) -> list[PlayerMessage]:
        embed = Embed(title="Houston, we have a disagreement -- on unfainted pokemon count",
                      description=f"A group of players held a {self.battleType.value} on turn {self.turn}. When "
                                  f"they filled out their result reports, however, they disagreed on just how many "
                                  f"pokemon were left standing on each side:"
                                  f"\n{self.reportsString}\n"
                                  f"{self.scoreReportsString}\n\n"
                                  f"Could someone please step in to sort this out? This can be solved by "
                                  f"just having the player who misreported fill out their report again but correctly.",
                      color=CardType.Battle)
        messageObj = PlayerMessage(playerEmbeds=[embed])
        return [messageObj]

    def allReportedMessage(self, player) -> list[PlayerMessage]:
        currentPlayer = self.currentPlayerBeforeBattle(player)
        action = self.linkedAction(player)
        aceLevel = currentPlayer.aceTrainerLevel

        stipend = currentPlayer.stipendPayout
        followingInc = 0
        if aceLevel >= 2:
            followingInc = action.following_inc

        hotshot_string = ""
        unfainted_string = ""
        discount_string = ""

        if self.resultReports[player.discordId] == ResultReport.Win:
            message = ("Ha-HA! You totally clowned on that loser -- the look on their face! Your fans are absolutely "
                       "raving about it.\n"
                       "This is it; this is what it feels like to be an ace trainer.")
            standingInc = 5 + (5*currentPlayer.streamerFollowing//100)
            if aceLevel >= 3:
                hotshot_string = "\nYour win brings you fame, and your fame brings you money -- 60 LP more per turn!"
            if aceLevel >= 4 and action.player_mons_left:
                unfainted_string = (f"\nYou won, and what's more -- at the end, you had pokemon still standing.\n"
                                    f"Your brand grows as a result: {20 * action.player_mons_left} LP more per turn!")
            if aceLevel >= 6 and not any(action.actionType == ActionType.RatedBattle and action.result == ResultReport.Win
                                         for action in currentPlayer.queuedActions):
                discount_string = "\nYou got a 50% discount on a competitive item! It expires at the end of next turn."


        else:
            message = ("Well... you lost. Not what you wanted to show your fans -- boy, is losing in public humiliating "
                       "-- but hey, content is content, right?\n"
                       "That's what you tell yourself, anyways.")
            standingInc = action.lossStanding_inc
        stipend_string = f"\n\nYou have received your stipend of {stipend} LP!" if stipend else '\n'
        standing_string = f"\nYour Ace Standing has increased by {standingInc}!"
        following_string = f"\nThe following for your stream has increased by {followingInc}!" if followingInc else ''
        level_string = "\nYou and your pokemon have all gained one level!" if not action.bonus else ''
        embed = Embed(title="Thanks for a good match",
                      description=f"{message}{stipend_string}{standing_string}{following_string}{level_string}"
                                  f"{hotshot_string}{unfainted_string}{discount_string}",
                      color=CardType.Battle)
        if self.resultReports[player.discordId] == ResultReport.Win:
            embed.set_thumbnail('https://archives.bulbagarden.net/media/upload/thumb/a/a1/ORAS_Ace_Trainer_M.png/'
                                '143px-ORAS_Ace_Trainer_M.png')
        else:
            embed.set_thumbnail('https://media.discordapp.net/attachments/1457436938456928431/1545576913290928238/'
                                'image.psd29.png?ex=6a9ca62b&is=6a9b54ab&hm=1ea6d7b30feeb64023d4a5bdc3dfc803547f79'
                                '70df545002e6b2b54f4b3a4a77&=&format=webp&quality=lossless')
        messageObj = PlayerMessage(playerId=player.discordId, playerEmbeds=[embed])
        return [messageObj]

class Duel(Battle):

    @property
    def battleType(self) -> BattleType:
        return BattleType.Duel

    @property
    def battleTypeString(self) -> str:
        return "a duel"

    def allReportedMessage(self, player) -> list[PlayerMessage]:
        currentPlayer = self.currentPlayerBeforeBattle(player)
        action = self.linkedAction(player)
        breakLevel = currentPlayer.teamBreakLevel

        stipend = currentPlayer.stipendPayout
        stipend_string = f"\nYou have received your stipend of {stipend} LP!" if stipend else ""

        if self.sender == player.discordId:
            packs = 2
            if breakLevel == 3:
                if (not any([True for a in currentPlayer.queuedActions if a.actionType == ActionType.Duel])
                        or self.resultReports[player.discordId] == ResultReport.Win and player.progressDuelWins == 3):
                    packs += 1
            if breakLevel >= 4:
                packs += 1

            money = 250
            if currentPlayer.teamBreakLevel >= 4:
                money += 250
            if action.free:
                money += 100

            refund_string = ''
            if action.free:
                refund_string = "\nThis duel didn't cost you a Profession Action!"

            if action.result == ResultReport.Win:
                winloss_string = "Victory in that battle was sweet! But that's not what really matters. "
            elif action.result == ResultReport.Loss:
                winloss_string = "Well, you lost. It doesn't really feel like it, though. "
            else:
                raise unreachableCodeException()
            packs_string = f"\nYou got {packs} booster packs! Open them and see what you get."
            money_string = f"\nYou collected {money} LP!"
            level_string = "\nYour pokemon gained two levels!"
            description = (f"{winloss_string} You and your pokemon friends put on a marvelous performance "
                           f"with a little help from {action.opponent_name}! The tension, the "
                           f"joy -- what a time to be alive.\n"
                           f"And the best part? You came out of it with even *more* friends.\n"
                           f"{packs_string}{money_string}{level_string}{stipend_string}{refund_string}")
        else:
            money = 125
            packs = 1
            if breakLevel == 3:
                if not any([True for a in currentPlayer.queuedActions if a.actionType in [ActionType.Duel, ActionType.DuelReceive]]):
                    packs += 1
            if breakLevel >= 4:
                packs += 1
                money += 125

            if action.result == ResultReport.Win:
                winloss_string = ("You won, though! All's well that ends well.")
            elif action.result == ResultReport.Loss:
                winloss_string = "Bummer that you lost the battle. It wasn't too bad, though."
            else:
                raise unreachableCodeException()
            packs_string = (f"\nYou got {'a ' if packs == 1 else ''}{packs} pack{'s' if packs > 1 else ''}! "
                            f"Open {'it' if packs == 1 else 'them'} and see what you get.")
            money_string = f"\nYou got {money} LP for participating!"
            level_string = ""
            description = (f"Well, that was sudden. You didn't expect to get caught up with Team Break today, or "
                           f"to be challenged by {action.opponent_name}. "
                           f"{winloss_string}{packs_string}{money_string}{level_string}{stipend_string}")

        embed = Embed(title="Bravo!",
                      description=description,
                      color=CardType.Battle)
        messageObj = PlayerMessage(playerId=player.discordId, playerEmbeds=[embed])
        return [messageObj]


class UnratedMultiBattle(Battle):
    def __init__(self,
                 senderId: str,
                 senderName: str,
                 opponentId: str,
                 opponentName: str,
                 allyId: str,
                 allyName: str,
                 opponent2Id: str,
                 opponent2Name: str,
                 turn: int,
                 battleId: str = None,
                 confirmedParticipants: list[str] = None,
                 resultReports: dict[str, ResultReport] = None):
        super().__init__(senderId, senderName, opponentId, opponentName, turn, battleId, confirmedParticipants, resultReports)
        self.participants[allyId] = allyName
        self.participants[opponent2Id] = opponent2Name

    @property
    def battleType(self) -> BattleType:
        return BattleType.UnratedMulti

    @property
    def battleTypeString(self) -> str:
        return "an unrated multi battle"

    @property
    def ally(self) -> str:
        pKeys = self.participantIDs
        return pKeys[ParticipantType.Ally.value]

    @property
    def opponent2(self) -> str:
        pKeys = self.participantIDs
        return pKeys[ParticipantType.Opponent2.value]

    @property
    def teamA(self) -> list[str]:
        pKeys = self.participantIDs
        return [pKeys[ParticipantType.Sender.value], pKeys[ParticipantType.Ally.value]]

    @property
    def teamB(self) -> list[str]:
        pKeys = self.participantIDs
        return [pKeys[ParticipantType.Opponent.value], pKeys[ParticipantType.Opponent2.value]]

    def userTeam(self, userid) -> list[str]:
        if userid in self.teamA:
            return self.teamA
        elif userid in self.teamB:
            return self.teamB
        else:
            raise ValueError(f"DiscordID {userid} not found in {self.battleType.value} with ID {self.battleId}")

    def opponentTeam(self, userid) -> list[str]:
        if userid in self.teamA:
            return self.teamB
        elif userid in self.teamB:
            return self.teamA
        else:
            raise ValueError(f"DiscordID {userid} not found in {self.battleType.value} with ID {self.battleId}")

    @property
    def reportsAgree(self) -> bool:
        if self.allReported:
            if (self.resultReports[self.sender] != self.resultReports[self.opponent]
                    and self.resultReports[self.opponent] == self.resultReports[self.opponent2]
                    and self.resultReports[self.sender] == self.resultReports[self.ally]):
                return True
        return False

    @property
    def creationConfirmation(self) -> Embed:
        # Write a message to the sender confirming the operation was successful
        embed = Embed(title=f"**If ~~two~~ four trainers' eyes meet, they have to battle.**",
                      description=f"You have challenged {self.otherBattlersString(self.sender)} "
                                  f"to an unrated multi battle! \n"
                                  f"Your opponents (and your ally) have been informed. Get ready for a "
                                  f"rough-and-tumble showdown!",
                      color=CardType.Battle)
        embed.set_thumbnail('https://ssb.wiki.gallery/images/7/7b/Pok%C3%A9_Ball_Origin.png')
        return embed

    @property
    def challengeMessage(self) -> list[PlayerMessage]:
        messages = []
        for player in self.teamB:
            embed = Embed(title="Battle!",
                          description=(f"Attention {self.participants[player]}! "
                                       f"You have been challenged to a battle by {self.participants[self.sender]}.\n"
                                       f"This is a challenge for a multi battle: you and "
                                       f"{[self.participants[id] for id in self.teamB if not id == player][0]} "
                                       f"against {' and '.join([self.participants[id] for id in self.teamA])}.\n\n"
                                       f"Please respond to the challenge using the `/dtdbattle respond` slash command."),
                          color=CardType.Battle)
            embed.set_thumbnail("https://ssb.wiki.gallery/images/7/7b/Pok%C3%A9_Ball_Origin.png")
            messageObj = PlayerMessage(playerId=player, playerEmbeds=[embed])
            messages.append(messageObj)
        return messages

    @property
    def allyInviteMessage(self) -> list[PlayerMessage]:
        embed = Embed(title="Battle!",
                      description=(f"Attention {self.participants[self.ally]}! "
                                   f"You have been invited to a battle by {self.participants[self.sender]}.\n"
                                   f"This is a invitation for a multi battle: you and "
                                   f"{self.participants[self.sender]} against "
                                   f"{' and '.join([self.participants[id] for id in self.teamB])}.\n\n"
                                   f"Please respond to the challenge using the `/dtdbattle respond` slash command."),
                      color=CardType.Battle)
        embed.set_thumbnail("https://ssb.wiki.gallery/images/7/7b/Pok%C3%A9_Ball_Origin.png")
        messageObj = PlayerMessage(playerId=self.ally, playerEmbeds=[embed])
        return [messageObj]

    def allReportedMessage(self, player) -> list[PlayerMessage]:
        currentPlayer = self.currentPlayerBeforeBattle(player)
        # Give out stipend if this is the player's first battle this turn
        stipend = currentPlayer.stipendPayout

        # Increase Ace Standing if ace level is at least 2 and this is one of the first two unranked battles this turn
        standingInc = None
        linkedAction = self.linkedAction(player)
        if player.aceTrainerLevel >= 2:
            if sum([1 for action in currentPlayer.queuedActions
                    if action.actionType == ActionType.NormalBattle or action.actionType == ActionType.NormalMultiBattle]) < 2:
                standingInc = linkedAction.aceStanding_inc

        stipend_string = f"\n\nYou have received your stipend of {stipend} LP!" if stipend else '\n'
        standing_string = f"\nYour Ace Standing has increased by {standingInc}." if standingInc else ''
        winloss_string = "won" if self.resultReports[player.discordId] == ResultReport.Win else "lost"
        embed = Embed(title="This multi battle is history!",
                      description=f"With {self.participants[[id for id in self.userTeam(player.discordId) if id != player.discordId][0]]} "
                                  f"by your side, you faced off against "
                                  f"{format_list_with_and([self.participants[id] for id in self.opponentTeam(player.discordId)])} "
                                  f"in an unrated multi battle and {winloss_string}.\n"
                                  f"Did the excitement of a multi battle set your heart ablaze? "
                                  f"Now to see what further adventure awaits you on your journey!"
                                  f"{stipend_string}{standing_string}",
                      color=CardType.Battle)
        messageObj = PlayerMessage(playerId=player.discordId, playerEmbeds=[embed])
        return [messageObj]


class Skit(Battle):

    @property
    def battleType(self) -> BattleType:
        return BattleType.Skit

    @property
    def battleTypeString(self) -> str:
        return "a skit"

    def allReportedMessage(self, player) -> list[PlayerMessage]:
        currentPlayer = self.currentPlayerBeforeBattle(player)
        action = self.linkedAction(player)

        stipend = currentPlayer.stipendPayout
        stipend_string = f"\nYou have received your stipend of {stipend} LP!" if stipend else ""

        packs = 2
        money = 250
        if action.result == ResultReport.Win:
            winloss_string = ("You won! Well, it was just a skit. Though if there was a bit of "
                              "competitiveness here and there... well, who could say? ")
        elif action.result == ResultReport.Loss:
            winloss_string = "You lost. It was just a skit, though. "
        else:
            raise unreachableCodeException()
        packs_string = f"\nYou got {packs} booster packs! Open them and see what you get."
        money_string = f"\nYou collected {money} LP!"
        level_string = "\nYour pokemon gained two levels!"
        description = (f"{winloss_string} Either way, you and {action.opponent_name} put on a "
                       f"very nice skit! The pokemon, the audience -- everyone was having fun together. "
                       f"It's so great Team Break can do this so casually now!\n"
                       f"Not to mention, these skits aren't half bad for \"recruitment\"!\n"
                       f"{packs_string}{money_string}{level_string}{stipend_string}")

        embed = Embed(title="Bravo!",
                      description=description,
                      color=CardType.Battle)
        messageObj = PlayerMessage(playerId=player.discordId, playerEmbeds=[embed])
        return [messageObj]


Battle._registry = {BattleType.Unrated: UnratedBattle,
                    BattleType.UnratedMulti: UnratedMultiBattle,
                    BattleType.Rated: RatedBattle,
                    BattleType.Duel: Duel,
                    BattleType.Skit: Skit}


class BattleResult:
    def __init__(self,
                 opponents: list[str],
                 ally: str,
                 wasWon: bool,
                 battleType: BattleType,
                 turn: int):
        self.opponents = opponents
        self.ally = ally
        self.wasWon = wasWon
        self.battleType = battleType
        self.turn = turn

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["opponents"] = json.loads(json.dumps(self.opponents))
        jsonObj["ally"] = self.ally
        jsonObj["wasWon"] = self.wasWon
        jsonObj["battleType"] = self.battleType
        jsonObj["turn"] = self.turn
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj):
        opponents = jsonObj["opponents"]
        ally = jsonObj["ally"]
        wasWon = jsonObj["wasWon"]
        battleType = BattleType(jsonObj["battleType"])
        turn = jsonObj["turn"]
        return cls(opponents=opponents,
                   ally=ally,
                   wasWon=wasWon,
                   battleType=battleType,
                   turn=turn)


class RatedPool:
    def __init__(self,
                 openForSignups: bool = True,
                 signups: list[dict] = None,
                 matchups: list[list[dict]] = None,
                 oddOneOut: dict = None):
        self.openForSignups = openForSignups
        self.signups = signups
        if signups == None:
            self.signups = []
        self.matchups = matchups
        if matchups == None:
            self.matchups = {}
        self.oddOneOut: dict = oddOneOut

    def register(self, userid, playerName, wins, battles):
        if battles == 0:
            winrate = 0.5
        else:
            winrate = wins/battles
        battlerInfo = {"name": playerName,
                       "userid": userid,
                       "winrate": winrate}
        self.signups.append(battlerInfo)

    def cancel_registrations(self, userid):
        self.signups = [signup for signup in self.signups if signup['userid'] != userid]

    def create_matchups(self):
        if not self.signups:
            raise MatchmakingError("Nobody's signed up for rated battles! How are we going to matchmake?")
        orderedPool = deepcopy(self.signups)
        shuffle(orderedPool)
        orderedPool = sorted(orderedPool, key=lambda player: player["winrate"], reverse=True)
        if len(orderedPool) % 2:
            self.oddOneOut = orderedPool[0]
            del orderedPool[0]
        matchups = []
        runs = 0
        while orderedPool:
            player1 = orderedPool[0]
            matchFound = False
            for i, player2 in enumerate(orderedPool[1:]):
                if player2 != player1 and not any(player1 in match and player2 in match for match in matchups):
                    matchups.append([player1, player2])
                    del orderedPool[i+1]
                    del orderedPool[0]
                    matchFound = True
                    break
            if not matchFound:
                matchImpossible = True
                falsePlayer2 = orderedPool[1]
                for pair in matchups[::-1]:
                    for i in [1, 0]:
                        slot = pair[i]
                        slotPartner = pair[[index for index in [1, 0] if index != i][0]]
                        if (slot != player1 and slot != falsePlayer2
                                and not any(slot in mu and player1 in mu for mu in matchups)
                                and falsePlayer2 != slotPartner
                                and not any(slotPartner in mu and falsePlayer2 in mu for mu in matchups)):
                            pair[i] = falsePlayer2
                            matchups.append([player1, slot])
                            del orderedPool[1]
                            del orderedPool[0]
                            matchImpossible = False
                            break
                    if not matchImpossible:
                        break
                if matchImpossible:
                    if (self.oddOneOut != player1 and self.oddOneOut != falsePlayer2
                            and not any(self.oddOneOut in mu and player1 in mu for mu in matchups)
                            and not any(self.oddOneOut in mu and falsePlayer2 in mu for mu in matchups)):
                        matchups.append([self.oddOneOut, falsePlayer2])
                        self.oddOneOut = player1
                        del orderedPool[1]
                        del orderedPool[0]
                    else:
                        print(f'Suboptimal matchup!! {player1['name']} vs {falsePlayer2['name']} '
                              f'-- Please check for last-resort manual improvements')
                        matchups.append([player1, falsePlayer2])
                        del orderedPool[1]
                        del orderedPool[0]
            if runs > len(self.signups):
                raise MatchmakingError("Could not run matchmaking successfully. Please alert the bot dev team.")
            runs += 1
        self.matchups = matchups
        self.save()

    def save(self):
        with GetStateLock(RATED_POOL_STATE_FILE):
            pool = self.toJson()
            write_state_json(RATED_POOL_STATE_FILE, pool)

    @classmethod
    def load(cls) -> RatedPool:
        with GetStateLock(RATED_POOL_STATE_FILE):
            pool = read_state_json(RATED_POOL_STATE_FILE)
        if not pool:
            pool = RatedPool(openForSignups=True)
            return pool
        return cls.fromJson(pool)

    def reset(self):
        self.openForSignups = True
        self.signups = []
        self.matchups = {}
        self.oddOneOut = None

    def toJson(self):
        jsonObj = {}
        jsonObj["openForSignups"] = self.openForSignups
        jsonObj["signups"] = self.signups
        if self.matchups:
            jsonObj["matchups"] = self.matchups
        if self.oddOneOut:
            jsonObj["oddOneOut"] = self.oddOneOut
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj):
        openForSignups = jsonObj["openForSignups"]
        signups = jsonObj["signups"]
        matchups = None if not 'matchups' in jsonObj else jsonObj["matchups"]
        oddOneOut = '' if not 'oddOneOut' in jsonObj else jsonObj["oddOneOut"]
        return cls(openForSignups=openForSignups,
                   signups=signups,
                   matchups=matchups,
                   oddOneOut=oddOneOut)


@dataclass
class ActiveBattles:
    battles: dict[str, Battle]

    def toJson(self):
        return {battleId: battle.toJson() for battleId, battle in self.battles.items()}

    @classmethod
    def fromJson(cls, jsonObj) -> ActiveBattles:
        battles = {battleId: Battle.fromJson(jsonObj[battleId]) for battleId, battle in jsonObj.items()}
        return cls(battles=battles)

    def save(self):
        with GetStateLock(ACTIVE_BATTLES_STATE_FILE):
            active_battles = self.toJson()
            write_state_json(ACTIVE_BATTLES_STATE_FILE, active_battles)

    @classmethod
    def load(cls) -> ActiveBattles:
        with GetStateLock(ACTIVE_BATTLES_STATE_FILE):
            active_battles = read_state_json(ACTIVE_BATTLES_STATE_FILE)
        return cls.fromJson(active_battles)


@dataclass
class FinishedBattles:
    battles: list[Battle]

    def getBattle(self, battleId: str) -> Battle:
        try:
            battle = [battle for battle in self.battles if battle.battleId == battleId][0]
        except IndexError:
            raise InvalidBattleException(f"Could not find a finished battle with ID {battleId}")
        return battle

    def newEntry(self, battle: Battle):
        if battle in self.battles:
            raise InvalidBattleException(f"{battle.battleType.value} with ID {battle.battleId} "
                                         f"is already in finished_battles")
        self.battles.append(battle)

    def toJson(self):
        return [battle.toJson for battle in self.battles]

    @classmethod
    def fromJson(cls, jsonObj) -> FinishedBattles:
        battles = [battle.fromJson for battle in jsonObj]
        return cls(battles=battles)

    def save(self):
        with GetStateLock(FINISHED_BATTLES_STATE_FILE):
            finished_battles = self.toJson()
            write_state_json(FINISHED_BATTLES_STATE_FILE, finished_battles)

    @classmethod
    def load(cls) -> FinishedBattles:
        with GetStateLock(FINISHED_BATTLES_STATE_FILE):
            finished_battles = read_state_json(FINISHED_BATTLES_STATE_FILE)
        return cls.fromJson(finished_battles)
