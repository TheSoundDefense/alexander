from abc import ABC, abstractmethod
from enum import auto, StrEnum
from random import randint

from enums.actions import ActionType
from enums.battle import ResultReport
from enums.pokemon import PkmnRegStatus
from enums.player import Currency

# Every player action class must inherit from this class.
class PlayerAction(ABC):
    @abstractmethod
    def __init__(self, turn):
        # Every action must take in a turn parameter and assign it as a
        # property in the __init__ method.
        self.turn = turn

    @property
    @abstractmethod
    def actionCost(self) -> int:
        pass

    @property
    @abstractmethod
    def skippable(self) -> bool:
        pass

    @property
    @abstractmethod
    def isActionLocked(self) -> bool:
        pass

    @property
    @abstractmethod
    def displayString(self) -> str:
        pass

    @abstractmethod
    def lockAction(self):
        pass

    @abstractmethod
    def updatePlayer(self, player):
        # This function applies the changes to the provided CurrentPlayer
        # object. Most of the time, this will be a copy of the
        # original Player.
        pass

    @abstractmethod
    def toJson(self) -> dict:
        pass

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionType = ActionType(jsonObj["actionType"])
        if actionType == ActionType.NormalBattle:
            return NormalBattleAction.fromJson(jsonObj)
        if actionType == ActionType.NormalMultiBattle:
            return NormalMultiBattleAction.fromJson(jsonObj)
        if actionType == ActionType.RatedBattle:
            return RatedBattleAction.fromJson(jsonObj)
        if actionType == ActionType.Duel:
            return DuelAction.fromJson(jsonObj)
        if actionType == ActionType.DuelReceive:
            return DuelReceiveAction.fromJson(jsonObj)
        return NotImplemented

# -------------------------------------------------------------------------------------------------------------------- #


# Normal Battle

class NormalBattleAction(PlayerAction):
    def __init__(self,
                 opponent_id: str,
                 opponent_name: str,
                 turn: int,
                 battleId: str,
                 result: ResultReport = ResultReport.Unreported,
                 aceStanding_inc: int = None):
        super().__init__(turn)
        self.opponent_id = opponent_id
        self.opponent_name = opponent_name
        self.battleId = battleId
        self.result = result
        self.aceStanding_inc = aceStanding_inc
        if aceStanding_inc == None:
            self.aceStanding_inc = randint(1, 2)
        self.actionType = ActionType.NormalBattle

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return True

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        if self.result == ResultReport.Unreported:
            return f"Challenged {self.opponent_name} to a casual battle"
        elif self.result == ResultReport.Win:
            return f"Challenged and beat {self.opponent_name} in a casual battle"
        elif self.result == ResultReport.Loss:
            return f"Challenged and lost to {self.opponent_name} in a casual battle"

    def lockAction(self):
        pass

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Increase Ace Standing if ace level is at least 2 and this is one of the first two unranked battles this turn
            if player.aceTrainerLevel >= 2:
                thisActionIndex = player.queuedActions.index(self)
                if sum([1 for action in player.queuedActions[:thisActionIndex]
                        if isinstance(action, NormalBattleAction) or isinstance(action, NormalMultiBattleAction)]) < 2:
                    player.aceStanding += self.aceStanding_inc

            # Increase the battle count of all battle pokemon in the player's party
            for pokemon in player.team:
                if pokemon.registration == PkmnRegStatus.Battle:
                    pokemon.battles += 1

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
            "aceStandingInc": self.aceStanding_inc
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> NormalBattleAction:
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        aceStanding_inc = jsonObj["aceStandingInc"]
        actionType = jsonObj["actionType"]
        return cls(opponent_id=opponent_id,
                   opponent_name=opponent_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   aceStanding_inc=aceStanding_inc,
                   actionType=actionType)


# Normal Multi Battle

class NormalMultiBattleAction(PlayerAction):
    def __init__(self,
                 participants: list[str],
                 opponent_name: str,
                 ally_name: str,
                 opponent2_name: str,
                 turn: int,
                 battleId: str,
                 result: ResultReport = ResultReport.Unreported,
                 aceStanding_inc: int = None):
        super().__init__(turn)
        self.participants = participants
        self.opponent_name = opponent_name
        self.ally_name = ally_name
        self.opponent2_name = opponent2_name
        self.battleId = battleId
        self.result = result
        self.aceStanding_inc = aceStanding_inc
        if aceStanding_inc == None:
            self.aceStanding_inc = randint(1, 2)
        self.actionType = ActionType.NormalMultiBattle

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return True

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        if self.result == ResultReport.Unreported:
            return f"Challenged {self.opponent_name} and {self.opponent2_name} to a casual battle with {self.ally_name}"
        elif self.result == ResultReport.Win:
            return f"You and {self.ally_name} beat {self.opponent_name} and {self.opponent2_name} in a casual battle"
        elif self.result == ResultReport.Loss:
            return f"You and {self.ally_name} lost to {self.opponent_name} and {self.opponent2_name} in a casual battle"

    def lockAction(self):
        pass

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Increase Ace Standing if ace level is at least 2 and this is one of the first two unranked battles this turn
            if player.aceTrainerLevel >= 2:
                thisActionIndex = player.queuedActions.index(self)
                if sum([1 for action in player.queuedActions[:thisActionIndex]
                        if isinstance(action, NormalBattleAction) or isinstance(action, NormalMultiBattleAction)]) < 2:
                    player.aceStanding += self.aceStanding_inc

            # Increase the battle count of all battle pokemon in the player's party
            for pokemon in player.team:
                if pokemon.registration == PkmnRegStatus.Battle:
                    pokemon.battles += 1

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "participants": self.participants,
            "opponentName": self.opponent_name,
            "allyName": self.ally_name,
            "opponent2Name": self.opponent2_name,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
            "aceStandingInc": self.aceStanding_inc
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> NormalMultiBattleAction:
        participants = jsonObj["participants"]
        opponent_name = jsonObj["opponentName"]
        ally_name = jsonObj["allyName"]
        opponent2_name = jsonObj["opponent2Name"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        aceStanding_inc = jsonObj["aceStandingInc"]
        actionType = jsonObj["actionType"]
        return cls(participants=participants,
                   opponent_name=opponent_name,
                   ally_name=ally_name,
                   opponent2_name=opponent2_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   aceStanding_inc=aceStanding_inc,
                   actionType=actionType)


# Rated Battle

class RatedBattleAction(PlayerAction):
    def __init__(self,
                 second_battle: bool,
                 turn: int,
                 battleId: str = '',
                 opponent_id: str = '',
                 opponent_name: str = '',
                 player_mons_left: int|None = None,
                 opp_mons_left: int|None = None,
                 result: ResultReport = ResultReport.Unreported,
                 lossStanding_inc: int = None,
                 following_inc: int = None):
        super().__init__(turn)
        self.opponent_id = opponent_id
        self.opponent_name = opponent_name
        self.player_mons_left = player_mons_left
        self.opp_mons_left = opp_mons_left
        self.second_battle = second_battle
        self.battleId = battleId
        self.result = result
        self.lossStanding_inc = lossStanding_inc
        if lossStanding_inc == None:
            self.lossStanding_inc = randint(1, 2)
        self.following_inc = following_inc
        if following_inc == None:
            self.following_inc = randint(5, 9)
        self.actionType = ActionType.RatedBattle


    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 1

    @property
    def skippable(self) -> bool:
        return True

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        if self.result == ResultReport.Unreported:
            return f"Matched up against {self.opponent_name} to a rated battle"
        elif self.result == ResultReport.Win:
            return f"Beat {self.opponent_name} in a rated battle"
        elif self.result == ResultReport.Loss:
            return f"Lost to {self.opponent_name} in a rated battle"

    def lockAction(self):
        pass

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            aceLevel = player.aceTrainerLevel
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # If the player's Ace Trainer Level is less than 5, the second rated battle of a turn costs 5 movement
            if self.second_battle and aceLevel < 5:
                player.movement -= 5

            # Level up the trainer and their pokemon
            player.level += 1
            pkmnList = player.team[:]
            for pkmn in pkmnList:
                pkmn.level += 1

            # Add Ace Standing
            if self.result == ResultReport.Loss:
                player.aceStanding += self.lossStanding_inc
            if self.result == ResultReport.Win:
                player.aceStanding += 5 + (5*player.streamerFollowing//100)

            # Add to Streamer Following
            if aceLevel >= 2:
                player.streamerFollowing += self.following_inc

            # If it's a win, add to the counter that gives 60LP per turn
            if aceLevel >= 3:
                if self.result == ResultReport.Win:
                    player.aceHotshotWins += 1

            # If it's a win, add to the counter that gives 50LP per turn per pokemon that survived this battle
            if aceLevel >= 4:
                player.aceNewStarCount += self.player_mons_left

            # Increase the battle count of all battle pokemon in the player's party
            for pokemon in player.team:
                if pokemon.registration == PkmnRegStatus.Battle:
                    pokemon.battles += 1

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "playerMonsLeft": self.player_mons_left,
            "oppMonsLeft": self.opp_mons_left,
            "secondBattle": self.second_battle,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
            "lossStanding_inc": self.lossStanding_inc,
            "following_inc": self.following_inc
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> RatedBattleAction:
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        player_mons_left = jsonObj["playerMonsLeft"]
        opp_mons_left = jsonObj["oppMonsLeft"]
        second_battle = jsonObj["secondBattle"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        lossStanding_inc = jsonObj["lossStanding_inc"]
        following_inc = jsonObj["following_inc"]
        actionType = jsonObj["actionType"]
        return cls(opponent_id=opponent_id,
                   opponent_name=opponent_name,
                   player_mons_left=player_mons_left,
                   opp_mons_left=opp_mons_left,
                   second_battle=second_battle,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   lossStanding_inc=lossStanding_inc,
                   following_inc=following_inc,
                   actionType=actionType)


# Duel

class DuelAction(PlayerAction):
    def __init__(self,
                 opponent_id: str,
                 opponent_name: str,
                 turn: int,
                 battleId: str,
                 result: ResultReport = ResultReport.Unreported,
                 free: bool = False):
        super().__init__(turn)
        self.opponent_id = opponent_id
        self.opponent_name = opponent_name
        self.battleId = battleId
        self.result = result
        self.free = free
        self.actionType = ActionType.Duel

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        if self.free:
            return 0
        else:
            return 1

    @property
    def skippable(self) -> bool:
        return True

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        if self.result == ResultReport.Unreported:
            return f"Challenged {self.opponent_name} to a duel"
        elif self.result == ResultReport.Win:
            return f"Challenged and beat {self.opponent_name} in a duel"
        elif self.result == ResultReport.Loss:
            return f"Challenged and lost to {self.opponent_name} in a duel"

    def lockAction(self):
        pass

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            breakLevel = player.teamBreakLevel
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Level up the trainer's pokemon
            pkmnList = player.team[:]
            for pkmn in pkmnList:
                pkmn.level += 2

            # +Money if over break level 4
            if breakLevel >= 4:
                player.currency[Currency.LeaguePoints] += 250
            # +More money if using free duel actions from Admin benefits
            if self.free:
                player.currency[Currency.LeaguePoints] += 100

            # Give the player packs to open
            player.packsToOpen += 2
            if breakLevel == 3:
                thisActionIndex = player.queuedActions.index(self)
                if not any([True for action in player.queuedActions[:thisActionIndex]
                            if isinstance(action, DuelAction)]):
                    player.packsToOpen += 1
            if breakLevel >= 4:
                player.packsToOpen += 1

            # Increase the battle count of all battle pokemon in the player's party
            for pokemon in player.team:
                if pokemon.registration == PkmnRegStatus.Battle:
                    pokemon.battles += 1

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
            "free": self.free
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> DuelAction:
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        free = jsonObj["free"]
        actionType = jsonObj["actionType"]
        return cls(opponent_id=opponent_id,
                   opponent_name=opponent_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   free=free,
                   actionType=actionType)

# Duel Receive

class DuelReceiveAction(PlayerAction):
    def __init__(self,
                 opponent_id: str,
                 opponent_name: str,
                 turn: int,
                 battleId: str,
                 result: ResultReport = ResultReport.Unreported):
        super().__init__(turn)
        self.opponent_id = opponent_id
        self.opponent_name = opponent_name
        self.battleId = battleId
        self.result = result
        self.actionType = ActionType.DuelReceive

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return True

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        if self.result == ResultReport.Unreported:
            return f"Challenged to a duel by {self.opponent_name}"
        elif self.result == ResultReport.Win:
            return f"Won the duel {self.opponent_name} challenged you to"
        elif self.result == ResultReport.Loss:
            return f"Lost the duel {self.opponent_name} challenged you to"

    def lockAction(self):
        pass

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Goodies
            player.currency[Currency.LeaguePoints] += 125
            player.packsToOpen += 1

            # Increase the battle count of all battle pokemon in the player's party
            for pokemon in player.team:
                if pokemon.registration == PkmnRegStatus.Battle:
                    pokemon.battles += 1

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> DuelReceiveAction:
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        actionType = jsonObj["actionType"]
        return cls(opponent_id=opponent_id,
                   opponent_name=opponent_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   actionType=actionType)

# Move

# class MoveAction(ABC):
#     @abstractmethod
#     def __init__(self, turn):
#         super().__init__(turn)

#     @property
#     @abstractmethod
#     def actionCost(self) -> int:
#         pass

#     @property
#     @abstractmethod
#     def skippable(self) -> bool:
#         pass

#     @property
#     @abstractmethod
#     def isActionLocked(self) -> bool:
#         pass

#     @property
#     @abstractmethod
#     def displayString(self) -> str:
#         pass

#     @abstractmethod
#     def lockAction(self):
#         pass

#     @abstractmethod
#     def updatePlayer(self, player):
#         # This function applies the changes to the provided CurrentPlayer
#         # object. Most of the time, this will be a copy of the
#         # original Player.
#         pass

#     @abstractmethod
#     def toJson(self) -> dict:
#         pass

#     @classmethod
#     def fromJson(cls, jsonObj: dict):
#         actionType = ActionType(jsonObj["actionType"])
#         if actionType == ActionType.NormalBattle:
#             return NormalBattleAction.fromJson(jsonObj)
#         if actionType == ActionType.NormalMultiBattle:
#             return NormalMultiBattleAction.fromJson(jsonObj)
#         if actionType == ActionType.RatedBattle:
#             return RatedBattleAction.fromJson(jsonObj)
#         if actionType == ActionType.Duel:
#             return DuelAction.fromJson(jsonObj)
#         if actionType == ActionType.DuelReceive:
#             return DuelReceiveAction.fromJson(jsonObj)
#         return NotImplemented
