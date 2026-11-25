from abc import ABC, abstractmethod
from random import randint
from uuid import uuid1

from coreclasses.Contest import BugContestData, FishingContestData
from coreclasses.Item import Item, ItemCatalog, Voucher
from coreclasses.Pokemon import Pokemon, SpeciesMap
from coreclasses.Tile import Tile
from enums.actions import ActionType
from enums.battle import ResultReport
from enums.items import Badge, Plushie, Shop, VoucherType, ItemType
from enums.pokemon import EnergyType, PkmnRegStatus
from enums.player import Currency, BreakPromotionReq
from enums.task import TaskType, TaskDifficulty
from enums.world import Terrain, TransportationType
from info.gyms import badge_info, cities_to_badges
from info.pokemon import MoveNameMap
from info.professions import breakTitle
from info.shops import shopInventory, shopCurrency, shopUniqueList, shopLimitedList
from utils.message_utils import format_list_with_and, unreachableCodeException

# Every player action class must inherit from this class.
class PlayerAction(ABC):
    @abstractmethod
    def __init__(self, turn, actionId=None):
        # Every action must take in a turn parameter and an actionId
        # parameter, and pass them to super().__init__().
        self.turn = turn
        if actionId:
            self.actionId = actionId
        else:
            self.actionId = str(uuid1())

    def __eq__(self, value):
        return self.actionId == value.actionId

    # This is 1 for non-profession actions that cost one of the 4 actions.
    @property
    @abstractmethod
    def actionCost(self) -> int:
        return NotImplemented

    # This is 1 for profession actions.
    @property
    @abstractmethod
    def professionActionCost(self) -> int:
        return NotImplemented

    # This returns true if this action can be skipped in the undo queue.
    @property
    @abstractmethod
    def skippable(self) -> bool:
        return NotImplemented

    # This is true if this action cannot be undone.
    @property
    @abstractmethod
    def isActionLocked(self) -> bool:
        return NotImplemented

    @property
    @abstractmethod
    def displayString(self) -> str:
        return NotImplemented

    @abstractmethod
    def updatePlayer(self, player):
        # This function applies the changes to the provided CurrentPlayer
        # object. Most of the time, this will be a copy of the
        # original Player.
        return NotImplemented

    @abstractmethod
    def toJson(self) -> dict:
        return NotImplemented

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
        if actionType == ActionType.Skit:
            return SkitAction.fromJson(jsonObj)
        if actionType == ActionType.PromotionDuel:
            return PromotionDuelAction.fromJson(jsonObj)
        if actionType == ActionType.Move:
            return MoveAction.fromJson(jsonObj)
        if actionType in (ActionType.Survey, ActionType.Fishing):
            return SurveyAction.fromJson(jsonObj)
        if actionType == ActionType.Search:
            return SearchAction.fromJson(jsonObj)
        if actionType == ActionType.Challenge:
            return ChallengeAction.fromJson(jsonObj)
        if actionType == ActionType.CompletedChallenge:
            return CompletedChallengeAction.fromJson(jsonObj)
        if actionType == ActionType.RewardPokemon:
            return RewardPokemonAction.fromJson(jsonObj)
        if actionType == ActionType.OpenPack:
            return OpenPackAction.fromJson(jsonObj)
        if actionType == ActionType.Catch:
            return CatchAction.fromJson(jsonObj)
        if actionType == ActionType.Task:
            return TaskAction.fromJson(jsonObj)
        if actionType == ActionType.AddSpecialization:
            return AddSpecializationAction.fromJson(jsonObj)
        if actionType == ActionType.Study:
            return StudyAction.fromJson(jsonObj)
        if actionType == ActionType.Investigate:
            return InvestigateAction.fromJson(jsonObj)
        if actionType == ActionType.Transit:
            return TransitAction.fromJson(jsonObj)
        if actionType == ActionType.Evolve:
            return EvolveAction.fromJson(jsonObj)
        if actionType == ActionType.Box:
            return BoxAction.fromJson(jsonObj)
        if actionType == ActionType.Release:
            return ReleaseAction.fromJson(jsonObj)
        if actionType == ActionType.Trade:
            return TradeAction.fromJson(jsonObj)
        if actionType == ActionType.TradeReceive:
            return TradeReceiveAction.fromJson(jsonObj)
        if actionType == ActionType.Craft:
            return CraftAction.fromJson(jsonObj)
        if actionType == ActionType.Shop:
            return ShopAction.fromJson(jsonObj)
        if actionType == ActionType.UseTM:
            return UseTMAction.fromJson(jsonObj)
        if actionType == ActionType.UseConsumable:
            return UseConsumableAction.fromJson(jsonObj)
        if actionType == ActionType.Voucher:
            return VoucherAction.fromJson(jsonObj)
        if actionType == ActionType.RedeemVoucher:
            return RedeemVoucherAction.fromJson(jsonObj)
        if actionType == ActionType.HeartScale:
            return HeartScaleAction.fromJson(jsonObj)
        if actionType == ActionType.DeleteMove:
            return DeleteMoveAction.fromJson(jsonObj)
        if actionType == ActionType.Daycare:
            return DaycareAction.fromJson(jsonObj)
        if actionType == ActionType.Haul:
            return HaulAction.fromJson(jsonObj)
        if actionType == ActionType.RefundGimmick:
            return RefundGimmickAction.fromJson(jsonObj)
        if actionType == ActionType.SellCard:
            return SellCardAction.fromJson(jsonObj)
        if actionType == ActionType.TurnInStarter:
            return TurnInStarterAction.fromJson(jsonObj)
        if actionType == ActionType.Summer:
            return SummerAction.fromJson(jsonObj)
        if actionType == ActionType.Excavate:
            return ExcavateAction.fromJson(jsonObj)
        if actionType == ActionType.ChooseAcePokemon:
            return ChooseAcePokemonAction.fromJson(jsonObj)
        if actionType == ActionType.ChooseHotshotPokemon:
            return ChooseHotshotPokemonAction.fromJson(jsonObj)
        if actionType == ActionType.ExcavateTrade:
            return ExcavateTradeAction.fromJson(jsonObj)
        if actionType == ActionType.Restore:
            return RestoreAction.fromJson(jsonObj)
        if actionType == ActionType.UltraExpedition:
            return UltraExpeditionAction.fromJson(jsonObj)
        if actionType == ActionType.ExecutivePerk:
            return ExecutivePerkAction.fromJson(jsonObj)
        if actionType == ActionType.UBReward:
            return UBRewardAction.fromJson(jsonObj)
        return NotImplemented

# -------------------------------------------------------------------------------------------------------------------- #


# Normal Battle

class NormalBattleAction(PlayerAction):
    def __init__(self,
                 opponent_id: str,
                 opponent_name: str,
                 turn: int,
                 battleId: str,
                 actionId: str = None,
                 result: ResultReport = ResultReport.Unreported,
                 aceStanding_inc: int = None):
        super().__init__(turn, actionId)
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

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Increase Ace Standing if ace level is at least 2 and this is one of the first two unranked battles this turn
            if player.aceTrainerLevel >= 2:
                thisActionIndex = player.queuedActions.index(self)
                if player.actionCount([ActionType.NormalBattle, ActionType.NormalMultiBattle], 0, thisActionIndex) < 2:
                    player.aceStanding += self.aceStanding_inc

            # Adjust the player's total win/loss record
            player.unratedWinloss[self.result] += 1

            # Add to studyable battles
            if self.turn in player.studyableTrainers:
                if self.opponent_name not in player.studyableTrainers[self.turn]:
                    player.studyableTrainers[self.turn].append(self.opponent_name)
            else:
                player.studyableTrainers[self.turn] = [self.opponent_name]

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
            "aceStandingInc": self.aceStanding_inc
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> NormalBattleAction:
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        aceStanding_inc = jsonObj["aceStandingInc"]
        return cls(opponent_id=opponent_id,
                   opponent_name=opponent_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   aceStanding_inc=aceStanding_inc,
                   actionId=actionId)


# Normal Multi Battle

class NormalMultiBattleAction(PlayerAction):
    def __init__(self,
                 participants: list[str],
                 opponent_name: str,
                 ally_name: str,
                 opponent2_name: str,
                 turn: int,
                 battleId: str,
                 actionId: str = None,
                 result: ResultReport = ResultReport.Unreported,
                 aceStanding_inc: int = None):
        super().__init__(turn, actionId)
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

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Increase Ace Standing if ace level is at least 2 and this is one of the first two unranked battles this turn
            if player.aceTrainerLevel >= 2:
                thisActionIndex = player.queuedActions.index(self)
                if player.actionCount([ActionType.NormalBattle, ActionType.NormalMultiBattle], 0, thisActionIndex) < 2:
                    player.aceStanding += self.aceStanding_inc

            # Adjust the player's total win/loss record
            player.unratedWinloss[self.result] += 1

            # Add to studyable battles
            if self.turn in player.studyableTrainers:
                if self.opponent_name not in player.studyableTrainers[self.turn]:
                    player.studyableTrainers[self.turn].append(self.opponent_name)
                if self.opponent2_name not in player.studyableTrainers[self.turn]:
                    player.studyableTrainers[self.turn].append(self.opponent2_name)
            else:
                player.studyableTrainers[self.turn] = [self.opponent_name, self.opponent2_name]

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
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
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        participants = jsonObj["participants"]
        opponent_name = jsonObj["opponentName"]
        ally_name = jsonObj["allyName"]
        opponent2_name = jsonObj["opponent2Name"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        aceStanding_inc = jsonObj["aceStandingInc"]
        return cls(participants=participants,
                   opponent_name=opponent_name,
                   ally_name=ally_name,
                   opponent2_name=opponent2_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   aceStanding_inc=aceStanding_inc,
                   actionId=actionId)


# Rated Battle

class RatedBattleAction(PlayerAction):
    def __init__(self,
                 second_battle: bool,
                 turn: int,
                 actionId: str = None,
                 battleId: str = '',
                 opponent_id: str = '',
                 opponent_name: str = '',
                 player_mons_left: int = 0,
                 opp_mons_left: int = 0,
                 result: ResultReport = ResultReport.Unreported,
                 lossStanding_inc: int = None,
                 following_inc: int = None,
                 bonus: bool = False):
        super().__init__(turn, actionId)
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
        self.bonus = bonus


    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        if self.bonus:
            return 0
        return 1

    @property
    def skippable(self) -> bool:
        return True

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        bonusString = " (no action paid)" if self.bonus else ''
        if self.result == ResultReport.Unreported:
            if not self.opponent_name:
                return f"Signed up for a rated battle{bonusString}"
            return f"Matched up against {self.opponent_name} for a rated battle{bonusString}"
        if self.result == ResultReport.Win:
            return f"Beat {self.opponent_name} in a rated battle{bonusString}"
        if self.result == ResultReport.Loss:
            return f"Lost to {self.opponent_name} in a rated battle{bonusString}"

    def updatePlayer(self, player):
        aceLevel = player.aceTrainerLevel
        # Second battles (bonus battles aside) cost 5 movement (before level 5) and 5 WP
        if self.second_battle:
            player.currency[Currency.WildsPoints] -= 5
            player.useAnyMovement(5)

        if self.result != ResultReport.Unreported:
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Level up the trainer and their pokemon unless this didn't cost any actions
            if not self.bonus:
                player.level += 1
                player.addPokemonLevel()

            # Add Ace Standing
            if self.result == ResultReport.Loss:
                player.aceStanding += self.lossStanding_inc
            if self.result == ResultReport.Win:
                player.aceStanding += 5 + (5*player.streamerFollowing//100)

            # Add to Streamer Following
            if aceLevel >= 2:
                player.streamerFollowing += self.following_inc

            # If it's a win, add to the counter that gives 60LP per turn (edit: turns out we use rated wins instead)
            if self.result == ResultReport.Win:
                if aceLevel >= 3:
                    player.aceHotshotWins += 1

                # If it's a win, add to the counter that gives 50LP per turn per pokemon that survived this battle
                if aceLevel >= 4:
                    player.aceNewStarCount += self.player_mons_left

                # If it's a win, give the player a discount if they're level 6 or over
                if aceLevel >= 6:
                    thisActionIndex = player.queuedActions.index(self)
                    if not any(action.actionType == ActionType.RatedBattle and action.result == ResultReport.Win
                               for action in player.queuedActions[:thisActionIndex]):
                        player.aceDiscounts += 1

            # Increase the battle count of all battle pokemon in the player's party
            for pokemon in player.team:
                if pokemon.registration == PkmnRegStatus.Battle:
                    pokemon.battles += 1

            # Add to studyable battles
            if self.turn in player.studyableTrainers:
                if self.opponent_name not in player.studyableTrainers[self.turn]:
                    player.studyableTrainers[self.turn].append(self.opponent_name)
            else:
                player.studyableTrainers[self.turn] = [self.opponent_name]

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "playerMonsLeft": self.player_mons_left,
            "oppMonsLeft": self.opp_mons_left,
            "secondBattle": self.second_battle,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
            "lossStanding_inc": self.lossStanding_inc,
            "following_inc": self.following_inc,
            "bonus": self.bonus
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> RatedBattleAction:
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        player_mons_left = jsonObj["playerMonsLeft"]
        if not player_mons_left:
            player_mons_left = 0
        opp_mons_left = jsonObj["oppMonsLeft"]
        if not opp_mons_left:
            opp_mons_left = 0
        second_battle = jsonObj["secondBattle"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        lossStanding_inc = jsonObj["lossStanding_inc"]
        following_inc = jsonObj["following_inc"]
        bonus = jsonObj.get("bonus", False)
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
                   actionId=actionId,
                   bonus=bonus)


# Duel

class DuelAction(PlayerAction):
    def __init__(self,
                 opponent_id: str,
                 opponent_name: str,
                 turn: int,
                 battleId: str,
                 actionId: str = None,
                 result: ResultReport = ResultReport.Unreported,
                 free: bool = False):
        super().__init__(turn, actionId)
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
        if self.result == ResultReport.Win:
            restring = f"Challenged and beat {self.opponent_name} in a duel"
        else:
            restring = f"Challenged and lost to {self.opponent_name} in a duel"
        if self.free:
            restring += " (duel refunded)"
        return restring

    def updatePlayer(self, player):
        # If the duel was refunded, cross it out from the list of cities eligible for future refunds this turn
        if self.free:
            player.citiesDueled.append(player.currentTile.getCoordsString())

        if self.result != ResultReport.Unreported:
            breakLevel = player.teamBreakLevel
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Level up the trainer's pokemon
            player.addPokemonLevel()
            player.addPokemonLevel()

            # Base money
            player.currency[Currency.LeaguePoints] += 250
            # +Money if over break level 4
            if breakLevel >= 4:
                player.currency[Currency.LeaguePoints] += 250
            # +More money if using free duel actions from Admin benefits
            if self.free:
                player.currency[Currency.LeaguePoints] += 100

            # Give the player packs to open
            player.addItem(Item(name='booster-pack', quantity=2))
            if breakLevel == 3:
                thisActionIndex = player.queuedActions.index(self)
                if (not any([True for action in player.queuedActions[:thisActionIndex]
                            if action.actionType in [ActionType.Duel, ActionType.DuelReceive]])
                        or self.result == ResultReport.Win and player.progressDuelWins == 3):
                    player.addItem(Item(name='booster-pack', quantity=1))
            if breakLevel >= 4:
                player.addItem(Item(name='booster-pack', quantity=1))

            # Increase the battle count of all battle pokemon in the player's party
            for pokemon in player.team:
                if pokemon.registration == PkmnRegStatus.Battle:
                    pokemon.battles += 1

            # Add to studyable battles
            if self.turn in player.studyableTrainers:
                if self.opponent_name not in player.studyableTrainers[self.turn]:
                    player.studyableTrainers[self.turn].append(self.opponent_name)
            else:
                player.studyableTrainers[self.turn] = [self.opponent_name]

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
            "free": self.free
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> DuelAction:
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = ResultReport(jsonObj["result"])
        free = jsonObj["free"]
        return cls(opponent_id=opponent_id,
                   opponent_name=opponent_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   free=free,
                   actionId=actionId)


# Duel Receive

class DuelReceiveAction(PlayerAction):
    def __init__(self,
                 opponent_id: str,
                 opponent_name: str,
                 turn: int,
                 battleId: str,
                 actionId: str = None,
                 result: ResultReport = ResultReport.Unreported):
        super().__init__(turn, actionId)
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

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Goodies
            breakLevel = player.teamBreakLevel
            if breakLevel == 3:
                thisActionIndex = player.queuedActions.index(self)
                if not any([True for action in player.queuedActions[:thisActionIndex]
                            if action.actionType in [ActionType.Duel, ActionType.DuelReceive]]):
                    player.addItem(Item(name='booster-pack', quantity=1))
            if breakLevel >= 4:
                player.addItem(Item(name='booster-pack', quantity=1))
            player.currency[Currency.LeaguePoints] += 125
            if player.teamBreakLevel >= 4:
                player.currency[Currency.LeaguePoints] += 125
            player.addItem(Item(name='booster-pack', quantity=1))

            # Adjust the player's total win/loss record
            player.duelReceiveWinloss[self.result] += 1

            # Add to studyable battles
            if self.turn in player.studyableTrainers:
                if self.opponent_name not in player.studyableTrainers[self.turn]:
                    player.studyableTrainers[self.turn].append(self.opponent_name)
            else:
                player.studyableTrainers[self.turn] = [self.opponent_name]

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> DuelReceiveAction:
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = jsonObj["result"]
        return cls(opponent_id=opponent_id,
                   opponent_name=opponent_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   actionId=actionId)


# Skit

class SkitAction(PlayerAction):
    def __init__(self,
                 opponent_id: str,
                 opponent_name: str,
                 sender: bool,
                 turn: int,
                 battleId: str,
                 actionId: str = None,
                 result: ResultReport = ResultReport.Unreported):
        super().__init__(turn, actionId)
        self.opponent_id = opponent_id
        self.opponent_name = opponent_name
        self.sender = sender
        self.battleId = battleId
        self.result = result
        self.actionType = ActionType.Skit

    @property
    def actionCost(self) -> int:
        if self.sender:
            return 1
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
        if self.sender:
            if self.result == ResultReport.Unreported:
                return f"Invited {self.opponent_name} to put on a skit"
            if self.result == ResultReport.Win:
                return f"Invited {self.opponent_name} to a skit and won"
            else:
                return f"Invited {self.opponent_name} to a skit and lost"
        else:
            if self.result == ResultReport.Unreported:
                return f"{self.opponent_name} invited you to put on a skit"
            if self.result == ResultReport.Win:
                return f"Won in the skit {self.opponent_name} invited you to"
            else:
                return f"Lost in the skit {self.opponent_name} invited you to"

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            breakLevel = player.teamBreakLevel
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Level up the trainer who initiated
            if self.sender:
                player.level += 1

                # Increase the battle count of all battle pokemon in the initiating player's party
                for pokemon in player.team:
                    if pokemon.registration == PkmnRegStatus.Battle:
                        pokemon.battles += 1

            # Base money
            player.currency[Currency.LeaguePoints] += 250

            # Give the player packs to open
            player.addItem(Item(name='booster-pack', quantity=2))

            # Add to studyable battles
            if self.turn in player.studyableTrainers:
                if self.opponent_name not in player.studyableTrainers[self.turn]:
                    player.studyableTrainers[self.turn].append(self.opponent_name)
            else:
                player.studyableTrainers[self.turn] = [self.opponent_name]

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "opponentID": self.opponent_id,
            "opponentName": self.opponent_name,
            "turn": self.turn,
            "battleId": self.battleId,
            "result": self.result,
            "sender": self.sender
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> SkitAction:
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        opponent_id = jsonObj["opponentID"]
        opponent_name = jsonObj["opponentName"]
        turn = jsonObj["turn"]
        battleId = jsonObj["battleId"]
        result = ResultReport(jsonObj["result"])
        sender = jsonObj["sender"]
        return cls(opponent_id=opponent_id,
                   opponent_name=opponent_name,
                   turn=turn,
                   battleId=battleId,
                   result=result,
                   sender=sender,
                   actionId=actionId)


# PromotionDuel

class PromotionDuelAction(PlayerAction):
    def __init__(self,
                 promotion: BreakPromotionReq,
                 turn: int,
                 actionId: str = None,
                 result: ResultReport = ResultReport.Unreported):
        super().__init__(turn, actionId)
        self.promotion = promotion
        self.result = result
        self.actionType = ActionType.PromotionDuel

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
            return f"Challenged a Team Break Admin to a duel for advancement"
        elif self.result == ResultReport.Win:
            return f"Got promoted to {breakTitle[self.promotion.value]}"
        elif self.result == ResultReport.Loss:
            return f"Lost to a Team Break Admin"

    def updatePlayer(self, player):
        if self.result != ResultReport.Unreported:
            # Give out stipend if this is the player's first battle this turn
            stipend = player.stipendPayout
            player.currency[Currency.LeaguePoints] += stipend
            player.stipend = True

            # Add to studyable battles
            if self.turn in player.studyableTrainers:
                if "Team Break Admin" not in player.studyableTrainers[self.turn]:
                    player.studyableTrainers[self.turn].append("Team Break Admin")
            else:
                player.studyableTrainers[self.turn] = ["Team Break Admin"]

        # Give them their promotion if they won
        if self.result == ResultReport.Win:
            player.breakPromotion = self.promotion

        # Most importantly: the wagered cards
        if self.result != ResultReport.Win:
            player.removeItem(Item(name='booster-pack', quantity=self.promotion.value - 2))

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "promotion": self.promotion.value,
            "result": self.result.value,
            "turn": self.turn,
        }

    @classmethod
    def fromJson(cls, jsonObj: dict) -> PromotionDuelAction:
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        promotion = BreakPromotionReq(jsonObj["promotion"])
        result = ResultReport(jsonObj["result"])
        turn = jsonObj["turn"]
        return cls(promotion=promotion,
                   result=result,
                   turn=turn,
                   actionId=actionId)


# Move

class MoveAction(PlayerAction):
    def __init__(self,
                 destTile: Tile,
                 turn: int,
                 actionId: str = None,
                 movementUsed: int = 0,
                 rideBonusUsed: bool = False,
                 routeMovementUsed: int = 0,
                 locked: bool = False):
        super().__init__(turn, actionId)
        self.destTile = destTile
        self.movementUsed = movementUsed
        self.rideBonusUsed = rideBonusUsed
        self.routeMovementUsed = routeMovementUsed
        self.locked = locked
        self.actionType = ActionType.Move

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return self.locked

    @property
    def displayString(self) -> str:
        usedMovement = []
        if self.movementUsed:
            usedMovement.append(f"{self.movementUsed} standard movement")
        if self.rideBonusUsed:
            usedMovement.append("Ride Pokemon bonus")
        if self.routeMovementUsed:
            usedMovement.append(f"{self.routeMovementUsed} route movement")
        usedMovementString = format_list_with_and(usedMovement)
        return f"Moved to {self.destTile.getDisplayString()} (cost {usedMovementString})"

    def updatePlayer(self, player):
        player.currentTile = self.destTile
        if self.movementUsed:
            player.useMovement(self.movementUsed)
        if self.rideBonusUsed:
            player.useRideBonus()
        if self.routeMovementUsed:
            player.useRouteMovement(self.routeMovementUsed)
        if self.turn >= 5:
            player.currency[Currency.WildsPoints] += 1
        if not player.bonusGymMovementReceived:
            if len(player.badges) >= 3:
                if self.destTile.getCoordsString() in cities_to_badges:
                    if cities_to_badges[self.destTile.getCoordsString()] not in player.badges:
                        player.movement += 1
                        player.bonusGymMovementReceived = True
        if 6 <= self.turn <= 9:
            # Track movement for the fishing contest.
            if not player.fishingContestData:
                player.fishingContestData = FishingContestData()
            if self.destTile.isOceanRoute:
                player.fishingContestData.waterRouteMovement += 1
            elif self.destTile.terrain == Terrain.Ocean:
                player.fishingContestData.oceanMovement += 1
            elif self.destTile.terrain == Terrain.Whirlpool:
                player.fishingContestData.whirlpoolMovement += 1

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["destTile"] = self.destTile.getCoordsString()
        jsonObj["turn"] = self.turn
        if self.movementUsed:
            jsonObj["movementUsed"] = self.movementUsed
        if self.rideBonusUsed:
            jsonObj["rideBonusUsed"] = self.rideBonusUsed
        if self.routeMovementUsed:
            jsonObj["routeMovementUsed"] = self.routeMovementUsed
        jsonObj["locked"] = self.locked
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        destTile = Tile.fromCoords(jsonObj["destTile"])
        turn = jsonObj["turn"]
        movementUsed = 0
        if "movementUsed" in jsonObj:
            movementUsed = jsonObj["movementUsed"]
        rideBonusUsed = False
        if "rideBonusUsed" in jsonObj:
            rideBonusUsed = jsonObj["rideBonusUsed"]
        routeMovementUsed = 0
        if "routeMovementUsed" in jsonObj:
            routeMovementUsed = jsonObj["routeMovementUsed"]
        locked = jsonObj["locked"]
        return cls(destTile=destTile,
                   turn=turn,
                   movementUsed=movementUsed,
                   rideBonusUsed=rideBonusUsed,
                   routeMovementUsed=routeMovementUsed,
                   locked=locked,
                   actionId=actionId)


# Survey

class SurveyAction(PlayerAction):
    def __init__(self,
                 coords: str,
                 surveyResults: list[str | None],
                 wildPoints: int,
                 turn: int,
                 actionId: str = None,
                 fishing: bool = False,
                 forceNew: bool = False,
                 freeAction: bool = False):
        super().__init__(turn, actionId)
        self.coords = coords
        self.surveyResults = surveyResults
        self.wildPoints = wildPoints
        self.turn = turn
        self.fishing = fishing
        self.forceNew = forceNew
        self.freeAction = freeAction
        self.actionType = ActionType.Fishing if fishing else ActionType.Survey

    @property
    def actionCost(self) -> int:
        return 0 if self.freeAction else 1

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        results = []
        for result in self.surveyResults:
            if result:
                results.append(SpeciesMap[result].displayName)
        resultString = format_list_with_and(results) if results else "nothing"
        actString = "Fished" if self.fishing else "Surveyed"
        tileName = Tile.fromCoords(self.coords).getDisplayString()
        return (f"{actString} in {tileName}, earning {self.wildPoints} "
                f"Wild Points, and found {resultString}")

    def updatePlayer(self, player):
        initialLevel = player.explorerLevel
        player.level += 1
        player.currency[Currency.WildsPoints] += self.wildPoints
        player.surveyHistory.append((self.turn, self.coords))
        if player.explorerLevel == 5 and initialLevel == 4:
            player.freeExplores += 1
        if self.freeAction:
            player.freeExplores -= 1
        currentTile = Tile.fromCoords(self.coords)
        if self.surveyResults:
            for pokemon in self.surveyResults:
                if not pokemon:
                    continue
                if pokemon not in player.surveyDiscoveries:
                    player.surveyDiscoveries[pokemon] = []
                if currentTile.terrain not in player.surveyDiscoveries[pokemon]:
                    player.surveyDiscoveries[pokemon].append(currentTile.terrain)
                if pokemon == "oricorio-baile":
                    for oricorio in ["oricorio-pom-pom", "oricorio-pau", "oricorio-sensu"]:
                        if oricorio not in player.surveyDiscoveries:
                            player.surveyDiscoveries[oricorio] = []
                        if currentTile.terrain not in player.surveyDiscoveries[oricorio]:
                            player.surveyDiscoveries[oricorio].append(currentTile.terrain)

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["coords"] = self.coords
        jsonObj["surveyResults"] = self.surveyResults.copy()
        jsonObj["wildPoints"] = self.wildPoints
        jsonObj["turn"] = self.turn
        jsonObj["forceNew"] = self.forceNew
        jsonObj["freeAction"] = self.freeAction
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        actionType = ActionType(jsonObj["actionType"])
        coords = jsonObj["coords"]
        surveyResults = jsonObj["surveyResults"]
        wildPoints = jsonObj["wildPoints"]
        turn = jsonObj["turn"]
        forceNew = jsonObj.get("forceNew", False)
        fishing = True if actionType == ActionType.Fishing else False
        freeAction = jsonObj["freeAction"]
        return cls(coords=coords,
                   surveyResults=surveyResults,
                   wildPoints=wildPoints,
                   turn=turn,
                   fishing=fishing,
                   forceNew=forceNew,
                   freeAction=freeAction,
                   actionId=actionId)


# Search

class SearchAction(PlayerAction):
    def __init__(self,
                 coords: str,
                 foundItems: list[str],
                 typeShard: str,
                 lp: int,
                 wildPoints: int,
                 turn: int,
                 resolved: bool,
                 freeAction: bool = False,
                 duelFree: bool = False,
                 hiddenCoords: str = "",
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.coords = coords
        self.foundItems = foundItems
        self.typeShard = typeShard
        self.lp = lp
        self.wildPoints = wildPoints
        self.resolved = resolved
        self.freeAction = freeAction
        self.duelFree = duelFree
        self.hiddenCoords = hiddenCoords
        self.actionType = ActionType.Search

    @property
    def actionCost(self) -> int:
        return 0 if self.freeAction or self.duelFree else 1

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        hiddenString = ""
        if self.hiddenCoords:
            biomeName = Tile.fromCoords(self.hiddenCoords).getDisplayString()
            hiddenString = f", discovering {biomeName} in the process"

        results = []
        for item in self.foundItems:
            if item:
                results.append(ItemCatalog[item].displayName)
        results.append(ItemCatalog[self.typeShard].displayName)
        results.append("an Oran Berry")
        if self.lp:
            results.append(f"{self.lp} LP")
        resultString = format_list_with_and(results) if results else "nothing"
        tileName = Tile.fromCoords(self.coords).getDisplayString()
        resolvedString = "" if self.resolved else " (and needs to discard one)"
        return (f"Searched in {tileName}, earning {self.wildPoints} "
                f"Wild Points, and found {resultString}{resolvedString}{hiddenString}")

    def updatePlayer(self, player):
        initialLevel = player.explorerLevel
        if self.resolved:
            for itemName in self.foundItems:
                if not itemName:
                    continue
                item = Item(itemName, 1)
                player.addItem(item)
            player.addItem(Item(self.typeShard, 1))
            player.addItem(Item("oran-berry", 1))
            player.currency[Currency.LeaguePoints] += self.lp
            player.currency[Currency.WildsPoints] += self.wildPoints
            player.addPokemonLevel()
            player.searchHistory.append((self.turn, self.coords))
            if player.explorerLevel == 5 and initialLevel == 4:
                player.freeExplores += 1
            if self.freeAction:
                player.freeExplores -= 1

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["coords"] = self.coords
        jsonObj["foundItems"] = self.foundItems.copy()
        jsonObj["typeShard"] = self.typeShard
        if self.lp:
            jsonObj["lp"] = self.lp
        jsonObj["wildPoints"] = self.wildPoints
        jsonObj["turn"] = self.turn
        jsonObj["resolved"] = self.resolved
        jsonObj["freeAction"] = self.freeAction
        jsonObj["duelFree"] = self.duelFree
        if self.hiddenCoords:
            jsonObj["hiddenCoords"] = self.hiddenCoords
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        coords = jsonObj["coords"]
        foundItems = jsonObj["foundItems"]
        typeShard = jsonObj["typeShard"]
        lp = 0
        if "lp" in jsonObj:
            lp = jsonObj["lp"]
        wildPoints = jsonObj["wildPoints"]
        turn = jsonObj["turn"]
        resolved = jsonObj["resolved"]
        freeAction = jsonObj["freeAction"]
        duelFree = jsonObj.get("duelFree", False)
        hiddenCoords = ""
        if "hiddenCoords" in jsonObj:
            hiddenCoords = jsonObj["hiddenCoords"]
        return cls(actionId=actionId,
                   coords=coords,
                   foundItems=foundItems,
                   typeShard=typeShard,
                   lp=lp,
                   wildPoints=wildPoints,
                   turn=turn,
                   resolved=resolved,
                   freeAction=freeAction,
                   hiddenCoords=hiddenCoords,
                   duelFree=duelFree)

# Challenge

class ChallengeAction(PlayerAction):
    def __init__(self,
                 badge: Badge,
                 result: ResultReport,
                 turn: int,
                 actionId: str = None,
                 plushies: list[Plushie] = None):
        super().__init__(turn, actionId)
        if plushies == None:
            plushies = []
        self.badge = badge
        self.result = result
        self.plushies = plushies
        self.actionType = ActionType.Challenge

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 1

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        return f"Challenged {badge_info[self.badge]['leader']} of the {badge_info[self.badge]['city']} Gym for their badge"

    def updatePlayer(self, player):
        # Level up the trainer and their pokemon
        player.level += 1
        player.addPokemonLevel()

        # Give the player money if they're gym trainer level 7 or higher
        badgeCount = len(player.badges)
        if any(action.actionType == ActionType.CompletedChallenge and action.result == ResultReport.Win
               for action in player.queuedActions):
            badgeCount += 1
        if badgeCount >= 6:
            player.currency[Currency.LeaguePoints] += 750

        # Increment the player's challenge count
        player.challengeCount += 1

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["badge"] = self.badge.value
        jsonObj["result"] = self.result.value
        jsonObj["turn"] = self.turn
        if self.plushies:
            jsonObj["plushies"] = [p.value for p in self.plushies]
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        badge = Badge(jsonObj["badge"])
        result = ResultReport(jsonObj["result"])
        turn = jsonObj["turn"]
        plushies = []
        if 'plushies' in jsonObj:
            plushies = [Plushie(p) for p in jsonObj["plushies"]]
        return cls(actionId=actionId,
                   badge=badge,
                   result=result,
                   turn=turn,
                   plushies=plushies)


# CompletedChallenge

class CompletedChallengeAction(PlayerAction):
    def __init__(self,
                 badge: Badge,
                 result: ResultReport,
                 turn: int,
                 actionId: str = None,
                 plushies: list[Plushie] = None):
        super().__init__(turn, actionId)
        if plushies == None:
            plushies = []
        self.badge = badge
        self.result = result
        self.plushies = plushies
        self.actionType = ActionType.CompletedChallenge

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
        if self.result == ResultReport.Win:
            message = f"Got the {self.badge.value} from {badge_info[self.badge]['leader']}!"
            if self.plushies:
                if len(self.plushies) == 1:
                    message += f" Got a {self.plushies[0].value}!"
                else:
                    message += f" Got a {format_list_with_and([str(p.value) for p in self.plushies])}!"
            return message
        if self.result == ResultReport.Loss:
            return f"Lost your gym battle against {badge_info[self.badge]['leader']} of the {badge_info[self.badge]['city']} Gym"
        else:
            raise unreachableCodeException()

    def updatePlayer(self, player):
        # Give the player 150 LP per gym challenge level
        challengeLevel = min(len(player.badges) + 1, 8)
        player.currency[Currency.LeaguePoints] += 150 * challengeLevel

        # Increase the battle count of all battle pokemon in the player's party
        for pokemon in player.team:
            if pokemon.registration == PkmnRegStatus.Battle:
                pokemon.battles += 1

        if self.result == ResultReport.Win:
            # Give the player extra movement if it's not their first badge
            if player.gymTrainerLevel >= 2:
                player.movement += 2

            # Give the player a voucher for a competitive item if they're Gym trainer level 5 or above
            if player.gymTrainerLevel >= 5:
                player.addItem(Item(name='competitive-item-voucher', quantity=1, untradeableQuantity=1))

            # Grant any plushies awarded
            if self.plushies:
                for plushie in self.plushies:
                    plushieName = f"{plushie.name.lower()}-plushie"
                    if not player.getItem(plushieName):
                        player.addItem(Item(name=plushieName, quantity=1))


            # Grant the Gym's badge (if it's not a rematch)
            if self.badge not in player.badges:
                player.badges.append(self.badge)

                # Give the player a heart scale (if it's not a rematch)
                player.addItem(Item(name='heart-scale', quantity=1))

            # Winning your fifth badge gets you a Tera Blast TM
            if len(player.badges) == 5:
                player.addItem(Item(name='tera-blast-tm', quantity=1))

            # Reset the player's handicap for this gym
            if self.badge in player.gymHandicap:
                player.gymHandicap[self.badge] = 0

        # Give out a handicap if they lost
        if self.result == ResultReport.Loss:
            handicap = 1
            if player.gymTrainerLevel >= 4:
                handicap += 1
            if player.gymTrainerLevel >= 7:
                handicap += 1
            if self.badge in player.gymHandicap:
                player.gymHandicap[self.badge] += handicap
            else:
                player.gymHandicap[self.badge] = handicap

        # Add to studyable battles
        if self.turn in player.studyableTrainers:
            if badge_info[self.badge]['leader'] not in player.studyableTrainers[self.turn]:
                player.studyableTrainers[self.turn].append(badge_info[self.badge]['leader'])
        else:
            player.studyableTrainers[self.turn] = [badge_info[self.badge]['leader']]

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["badge"] = self.badge.value
        jsonObj["result"] = self.result.value
        jsonObj["turn"] = self.turn
        if self.plushies:
            jsonObj["plushies"] = [p.value for p in self.plushies]
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        badge = Badge(jsonObj["badge"])
        result = ResultReport(jsonObj["result"])
        turn = jsonObj["turn"]
        plushies = []
        if 'plushies' in jsonObj:
            plushies = [(Plushie.Treecko if p == "Treeko Plushie" else Plushie(p))
                        for p in jsonObj["plushies"]]
        return cls(actionId=actionId,
                   badge=badge,
                   result=result,
                   turn=turn,
                   plushies=plushies)


# RewardPokemon

class RewardPokemonAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 professionPrize: bool,
                 actionId: str = None,
                 pokemon: Pokemon | None = None):
        super().__init__(turn, actionId)
        self.professionPrize = professionPrize
        self.pokemon = pokemon
        self.actionType = ActionType.RewardPokemon

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        if not self.pokemon:
            return True
        return False

    @property
    def isActionLocked(self) -> bool:
        if not self.pokemon:
            return True
        return False

    @property
    def displayString(self) -> str:
        if self.pokemon:
            return f"Got {self.pokemon.displayName} as a prize!"
        else:
            return f"Cashed in a prize"

    def updatePlayer(self, player):
        # Grant the pokemon that was earned as a prize
        if self.pokemon:
            # The Pokemon's level should be set here, to the trainer's
            # current level, because it may have retroactively changed.
            self.pokemon.level = player.level
            if ((self.pokemon.registration == PkmnRegStatus.Battle and player.openBattlePartySlots)
                    or (self.pokemon.registration == PkmnRegStatus.Utility and player.utilitySlotOpen)):
                player.team.append(self.pokemon)
            else:
                player.box.append(self.pokemon)

        # If this is a reward for getting to profession level 2, mark the reward as having been received
        if self.professionPrize:
            player.profession2RewardReceived = True

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        if self.pokemon:
            jsonObj["pokemon"] = self.pokemon.toJson()
        jsonObj["professionPrize"] = self.professionPrize
        jsonObj["turn"] = self.turn
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        pokemon = None
        if 'pokemon' in jsonObj:
            pokemon = Pokemon.fromJson(jsonObj["pokemon"])
        professionPrize = jsonObj["professionPrize"]
        turn = jsonObj["turn"]
        return cls(actionId=actionId,
                   pokemon=pokemon,
                   professionPrize=professionPrize,
                   turn=turn)


# OpenPack

class OpenPackAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 cards: list[Item],
                 quantity: int = 1,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.cards = cards
        self.actionType = ActionType.OpenPack
        self.quantity = quantity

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
        if self.quantity == 1:
            return "Opened a pack of cards"
        else:
            return f"Opened {self.quantity} packs of cards"

    def updatePlayer(self, player):
        # Add the cards to the player's inventory
        for card in self.cards:
            player.addItem(card)

        # Remove a pack from the player
        player.removeItem(Item(name='booster-pack', quantity=self.quantity))

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["cards"] = [card.toJson() for card in self.cards]
        jsonObj["turn"] = self.turn
        jsonObj["quantity"] = self.quantity
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        cards = [Item.fromJson(card) for card in jsonObj["cards"]]
        turn = jsonObj["turn"]
        quantity = jsonObj.get("quantity", 1)
        return cls(actionId=actionId,
                   cards=cards,
                   turn=turn,
                   quantity=quantity)

# Catch

class CatchAction(PlayerAction):
    def __init__(self,
                 resolved: bool,
                 turn: int,
                 species: str,
                 biome: Terrain,
                 ball: str,
                 remainingCatches: int,
                 caughtPokemon: Pokemon | None = None,
                 secondSpecialization: EnergyType | None = None,
                 movesOverride: list[str] | None = None,
                 evoSpecified: bool = True,
                 evoLevelsSpecified: bool = True,
                 contest: bool = False,
                 profession: bool = False,
                 freeAction: bool = False,
                 contestPoints: int = 0,
                 locked: bool = False,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.resolved = resolved
        self.species = species
        self.biome = biome
        self.ball = ball
        self.remainingCatches = remainingCatches
        self.caughtPokemon = caughtPokemon
        self.secondSpecialization = secondSpecialization
        self.movesOverride = movesOverride if movesOverride else []
        self.evoSpecified = evoSpecified
        self.evoLevelsSpecified = evoLevelsSpecified
        self.contest = contest
        self.profession = profession
        self.freeAction = freeAction
        self.contestPoints = contestPoints
        self.locked = locked
        self.actionType = ActionType.Catch

    @property
    def actionCost(self) -> int:
        return 0 if self.freeAction or self.profession else 1

    @property
    def professionActionCost(self) -> int:
        return 1 if self.profession else 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return self.locked

    @property
    def displayString(self) -> str:
        article = "an" if self.species[0] in ["a","e","i","o","u"] else "a"
        verbString = ("to successfully catch"
                      if self.caughtPokemon or self.contestPoints
                      else "to make progress on catching")
        ball = ItemCatalog[self.ball].displayName
        ballArticle = "an" if self.ball[0] in ["a","e","i","o","u"] else "a"
        ballStr = f"{ballArticle} {ball}"
        species = SpeciesMap[self.species].displayName
        biome = self.biome.value
        remaining = "" if self.remainingCatches == 0 else f" ({self.remainingCatches} remaining)"
        contest = " for the Bug Catching contest" if self.contest else ""
        specString = (f" and chose {self.secondSpecialization.value} as a second specialization"
                      if self.secondSpecialization
                      else "")
        return (f"Used {ballStr} {verbString} {article} {species} in the {biome} biome"
                f"{remaining}{contest}{specString}")

    def updatePlayer(self, player):
        if not self.resolved:
            return
        catchDict = player.contestCatches if self.contest else player.catches
        if self.remainingCatches > 0:
            if self.species not in catchDict:
                catchDict[self.species] = {}
            catchDict[self.species][self.biome] = self.remainingCatches
        else:
            # Remove this biome from this species's catches.
            if self.species in catchDict:
                catchDict[self.species] = {b: n for b, n in catchDict[self.species].items()
                                           if b != self.biome}
            # Remove any species with no catch data.
            catchDict = {s: b for s, b in catchDict.items()
                         if not not b}
        # Increment the player level.
        player.level += 1
        # If this was a profession action, increment the bond level.
        if self.profession:
            player.addPokemonLevel()
        # Add the Pokemon, if it was caught.
        if self.caughtPokemon:
            # The Pokemon's level should be set here, to the trainer's
            # current level, because it may have retroactively changed.
            # So long as it wasn't caught with a Nest Ball.
            if self.ball != "nest-ball":
                self.caughtPokemon.level = player.level
            # If the Pokemon's moves are being overridden, do so here.
            if self.movesOverride:
                self.caughtPokemon.moves = self.movesOverride
            if self.caughtPokemon.registration == PkmnRegStatus.Battle:
                if player.openBattlePartySlots > 0:
                    player.team.append(self.caughtPokemon)
                else:
                    player.box.append(self.caughtPokemon)
            elif self.caughtPokemon.registration == PkmnRegStatus.Utility:
                if not player.utilityPokemon:
                    player.team.append(self.caughtPokemon)
                else:
                    player.box.append(self.caughtPokemon)
            else:
                player.box.append(self.caughtPokemon)
        # If the player chose a second specialization, add it.
        if self.secondSpecialization:
            if len(player.types) == 2:
                raise ValueError("Player already has two specializations.")
            player.types.append(self.secondSpecialization)
        # Remove the ball used.
        player.removeItem(Item(self.ball, 1))
        # If a Heavy Ball was used, use 5 movement.
        if self.ball == "heavy-ball":
            player.useAnyMovement(5)
        # If this catch gave the player contest points, add them.
        if self.contestPoints:
            player.currency[Currency.BugCatcherPoints] += self.contestPoints
            if not player.bugContestData:
                player.bugContestData = BugContestData([])
            player.bugContestData.addCatch(self.species, self.contestPoints)

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["turn"] = self.turn
        jsonObj["resolved"] = self.resolved
        jsonObj["species"] = self.species
        jsonObj["biome"] = self.biome.value
        jsonObj["ball"] = self.ball
        jsonObj["remainingCatches"] = self.remainingCatches
        if self.caughtPokemon:
            jsonObj["caughtPokemon"] = self.caughtPokemon.toJson()
        if self.secondSpecialization:
            jsonObj["secondSpecialization"] = self.secondSpecialization.value
        if self.movesOverride:
            jsonObj["movesOverride"] = self.movesOverride.copy()
        if not self.evoSpecified:
            jsonObj["evoSpecified"] = self.evoSpecified
        if not self.evoLevelsSpecified:
            jsonObj["evoLevelsSpecified"] = self.evoLevelsSpecified
        if self.contest:
            jsonObj["contest"] = self.contest
        if self.profession:
            jsonObj["profession"] = self.profession
        if self.freeAction:
            jsonObj["freeAction"] = self.freeAction
        if self.contestPoints:
            jsonObj["contestPoints"] = self.contestPoints
        jsonObj["locked"] = self.locked
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        resolved = jsonObj["resolved"]
        species = jsonObj["species"]
        biome = Terrain(jsonObj["biome"])
        ball = jsonObj["ball"]
        remainingCatches = jsonObj["remainingCatches"]
        caughtPokemon = None
        if "caughtPokemon" in jsonObj:
            caughtPokemon = Pokemon.fromJson(jsonObj["caughtPokemon"])
        secondSpecialization = None
        if "secondSpecialization" in jsonObj:
            secondSpecialization = EnergyType(jsonObj["secondSpecialization"])
        movesOverride = []
        if "movesOverride" in jsonObj:
            movesOverride = jsonObj["movesOverride"]
        evoSpecified = True
        if "evoSpecified" in jsonObj:
            evoSpecified = jsonObj["evoSpecified"]
        evoLevelsSpecified = True
        if "evoLevelsSpecified" in jsonObj:
            evoLevelsSpecified = jsonObj["evoLevelsSpecified"]
        contest = jsonObj.get("contest", False)
        profession = jsonObj.get("profession", False)
        freeAction = jsonObj.get("freeAction", False)
        contestPoints = jsonObj.get("contestPoints", 0)
        locked = jsonObj["locked"]
        return cls(actionId=actionId,
                   turn=turn,
                   resolved=resolved,
                   species=species,
                   biome=biome,
                   ball=ball,
                   remainingCatches=remainingCatches,
                   caughtPokemon=caughtPokemon,
                   secondSpecialization=secondSpecialization,
                   movesOverride=movesOverride,
                   evoSpecified=evoSpecified,
                   evoLevelsSpecified=evoLevelsSpecified,
                   contest=contest,
                   profession=profession,
                   freeAction=freeAction,
                   contestPoints=contestPoints,
                   locked=locked)


# Task

class TaskAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 taskType: TaskType,
                 taskId: str,
                 difficulty: TaskDifficulty,
                 subCost: int = 0,
                 toRemove: list[Pokemon] | list[Item] | None = None,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.taskType = taskType
        self.taskId = taskId
        self.difficulty = difficulty
        self.subCost = subCost
        self.toRemove = toRemove if toRemove else []
        self.actionType = ActionType.Task

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 1

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Completed {self.difficulty.name} task: {self.taskId}"

    def updatePlayer(self, player):
        # Take anything the player submitted
        if self.taskType == TaskType.Catch:
            for pokemon in self.toRemove:
                if pokemon in player.team:
                    player.team.remove(pokemon)
                elif pokemon in player.box:
                    player.box.remove(pokemon)
                elif pokemon in player.pendingFromBox:
                    player.pendingFromBox.remove(pokemon)
                else:
                    raise ValueError(f"Could not find {pokemon.displayName} ID {pokemon.id} "
                                     f"with {player.playerName} ({player.discordName})")
        if self.taskType == TaskType.Craft:
            for item in self.toRemove:
                playerItem = player.getItem(item.name)
                if playerItem:
                    if playerItem.quantity >= item.quantity:
                        player.removeItem(item)
                    else:
                        player.removeItem(playerItem)

        # If player is lab assistant level 3 or higher, gain 2 movement
        if player.labAssistantLevel >= 3:
            player.movement += 2

        # If players get 40 LP per turn per task done after lab assistant level 4
        if player.labAssistantLevel >= 4:
            player.internTaskCount += 1

        # Add levels
        player.level += 2

        # Remove substitution cost, if applicable.
        player.currency[Currency.LeaguePoints] -= self.subCost

        # Add task to completed tasks list
        if self.difficulty == TaskDifficulty.Basic:
            player.basicTasksCompleted.append(self.taskId)
        if self.difficulty == TaskDifficulty.Intermediate:
            player.intermediateTasksCompleted.append(self.taskId)
        if self.difficulty == TaskDifficulty.Advanced:
            player.advancedTasksCompleted.append(self.taskId)

        # Turn 4 update: tasks now give free crafts and free exploration actions on completion
        if self.turn >= 4:
            freeCrafts = 1
            if player.labAssistantLevel >= 3:
                freeCrafts += 1
            if player.labAssistantLevel >= 6:
                freeCrafts += 1

            player.freeCrafts += freeCrafts
            if player.labAssistantLevel >= 3:
                player.freeExplores += 1

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["taskType"] = self.taskType.value
        jsonObj["taskId"] = self.taskId
        jsonObj["difficulty"] = self.difficulty.value
        if self.subCost:
            jsonObj["subCost"] = self.subCost
        jsonObj["turn"] = self.turn
        if self.toRemove:
            jsonObj["toRemove"] = [i.toJson() for i in self.toRemove]
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        taskType = TaskType(jsonObj["taskType"])
        taskId = jsonObj["taskId"]
        difficulty = TaskDifficulty(jsonObj["difficulty"])
        subCost = jsonObj.get("subCost", 0)
        toRemove = None
        if 'toRemove' in jsonObj:
            if taskType in [TaskType.Catch, TaskType.SpeciesCatch]:
                toRemove = [Pokemon.fromJson(pokemon) for pokemon in jsonObj["toRemove"]]
            elif taskType == TaskType.Craft:
                toRemove = [Item.fromJson(item) for item in jsonObj["toRemove"]]
            else:
                raise unreachableCodeException("This type of task should not have a toRemove attribute")
        turn = jsonObj["turn"]
        return cls(actionId=actionId,
                   taskType=taskType,
                   taskId=taskId,
                   difficulty=difficulty,
                   subCost=subCost,
                   toRemove=toRemove,
                   turn=turn)


# AddSpecialization

class AddSpecializationAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 type: EnergyType,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.type = type
        self.actionType = ActionType.AddSpecialization

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Decided to become a {self.type.value} specialist"

    def updatePlayer(self, player):
        player.types.append(self.type)

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["type"] = self.type.value
        jsonObj["turn"] = self.turn
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        type = EnergyType(jsonObj["type"])
        turn = jsonObj["turn"]
        return cls(actionId=actionId,
                   type=type,
                   turn=turn)


# Study

class StudyAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 opponent_name: str,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.opponent_name = opponent_name
        self.actionType = ActionType.Study

    @property
    def actionCost(self) -> int:
        return 1

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Studied your battle with {self.opponent_name}"

    def updatePlayer(self, player):
        # Add to study history
        player.recentlyStudied[self.turn] = self.opponent_name

        # Add levels
        if player.level < player.pokemonLevel:
            player.level += 2
        elif player.level > player.pokemonLevel:
            player.addPokemonLevel()
            player.addPokemonLevel()
        elif player.level == player.pokemonLevel:
            player.level += 1
            player.addPokemonLevel()

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["opponentName"] = self.opponent_name
        jsonObj["turn"] = self.turn
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        opponent_name = jsonObj["opponentName"]
        turn = jsonObj["turn"]
        return cls(actionId=actionId,
                   opponent_name=opponent_name,
                   turn=turn)


# Transit

class TransitAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 destination: str,
                 transportation: TransportationType = None,
                 taxi: bool = None,  # This is how things were done before
                 actionId: str = None):
        super().__init__(turn, actionId)
        if taxi:
            transportation = TransportationType.DodrioTaxi
        elif taxi == False:
            transportation = TransportationType.Ferry
        self.destination = destination
        self.transportation = transportation
        self.actionType = ActionType.Transit


    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        if self.transportation == TransportationType.Ferry:
            disp = "Took a ferry to "
        elif self.transportation == TransportationType.DodrioTaxi:
            disp = "Rode a Dodrio to "
        elif self.transportation == TransportationType.Flyway:
            disp = "Flew to "
        place = Tile.fromCoords(self.destination).getDisplayString()
        return disp + place

    def lockAction(self):
        self.locked = True

    def updatePlayer(self, player):
        # Move the player
        player.currentTile = Tile.fromCoords(self.destination)

        # Take away their money
        if self.transportation == TransportationType.DodrioTaxi:
            player.currency[Currency.LeaguePoints] -= player.taxiPrice
        elif self.transportation == TransportationType.Ferry:
            player.currency[Currency.LeaguePoints] -= 400

        # Take away their movement
        player.useAnyMovement(1)

        # If it's a taxi, record the ride in the player's file
        if self.transportation == TransportationType.DodrioTaxi:
            player.taxisRidden += 1

        # Gym trainer level 4 bonus movement restoration
        if not player.bonusGymMovementReceived:
            if len(player.badges) >= 3:
                if Tile.fromCoords(self.destination).getCoordsString() in cities_to_badges:
                    if cities_to_badges[Tile.fromCoords(self.destination).getCoordsString()] not in player.badges:
                        player.movement += 1
                        player.bonusGymMovementReceived = True

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["destination"] = self.destination
        if hasattr(self, 'taxi'):
            jsonObj["taxi"] = self.taxi
        else:
            jsonObj["transportation"] = self.transportation.value
        jsonObj["turn"] = self.turn
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        destination = jsonObj["destination"]
        if 'taxi' in jsonObj:
            taxi = jsonObj["taxi"]
            transportation = None
        else:
            transportation = TransportationType(jsonObj["transportation"])
            taxi = None
        turn = jsonObj["turn"]
        return cls(actionId=actionId,
                   destination=destination,
                   taxi=taxi,
                   transportation=transportation,
                   turn=turn)

# Investigate

class InvestigateAction(PlayerAction):
    def __init__(self,
                 coords: str,
                 surveyResults: list[str | None],
                 foundItems: list[str | None],
                 typeShard: str,
                 lp: int,
                 wildPoints: int,
                 turn: int,
                 resolved: bool,
                 forceNew: bool = False,
                 actionId: str = None):
        super().__init__(turn=turn, actionId=actionId)
        self.coords = coords
        self.surveyResults = surveyResults
        self.foundItems = foundItems
        self.typeShard = typeShard
        self.lp = lp
        self.wildPoints = wildPoints
        self.resolved = resolved
        self.forceNew = forceNew
        self.actionType = ActionType.Investigate

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 1

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        results = []
        for item in self.foundItems:
            if item and not item.endswith("-lp"):
                results.append(ItemCatalog[item].displayName)
        results.append(ItemCatalog[self.typeShard].displayName)
        results.append("an Oran Berry")
        if self.lp:
            results.append(f"{self.lp} LP")
        itemString = format_list_with_and(results) if results else "no items"

        results = []
        for result in self.surveyResults:
            if result:
                results.append(SpeciesMap[result].displayName)
        pokemonString = format_list_with_and(results) if results else "no Pokemon"
        surveyString = f"while discovering {pokemonString}"

        tileName = Tile.fromCoords(self.coords).getDisplayString()
        resolvedString = "" if self.resolved else " (and needs to discard one)"
        return (f"Investigated {tileName}, earning {self.wildPoints} "
                f"Wild Points, and found {itemString}{resolvedString}, {surveyString}")

    def updatePlayer(self, player):
        if self.resolved:
            currentTile = Tile.fromCoords(self.coords)
            player.lastInvestigatedTile = currentTile
            player.investigateCount += 1
            player.addPokemonLevel()
            player.addPokemonLevel()
            player.currency[Currency.LeaguePoints] += self.lp
            player.currency[Currency.WildsPoints] += self.wildPoints
            # Search portion
            for itemName in self.foundItems:
                if not itemName:
                    continue
                item = Item(itemName, 1)
                player.addItem(item)
            player.addItem(Item(self.typeShard, 1))
            player.addItem(Item("oran-berry", 1))
            # Survey portion
            if self.surveyResults:
                for pokemon in self.surveyResults:
                    if not pokemon:
                        continue
                    if pokemon not in player.surveyDiscoveries:
                        player.surveyDiscoveries[pokemon] = []
                    if currentTile.terrain not in player.surveyDiscoveries[pokemon]:
                        player.surveyDiscoveries[pokemon].append(currentTile.terrain)
                    if pokemon == "oricorio-baile":
                        for oricorio in ["oricorio-pom-pom", "oricorio-pau", "oricorio-sensu"]:
                            if oricorio not in player.surveyDiscoveries:
                                player.surveyDiscoveries[oricorio] = []
                            if currentTile.terrain not in player.surveyDiscoveries[oricorio]:
                                player.surveyDiscoveries[oricorio].append(currentTile.terrain)

        

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["coords"] = self.coords
        jsonObj["surveyResults"] = [p for p in self.surveyResults]
        jsonObj["foundItems"] = [i for i in self.foundItems]
        jsonObj["typeShard"] = self.typeShard
        if self.lp:
            jsonObj["lp"] = self.lp
        jsonObj["wildPoints"] = self.wildPoints
        jsonObj["turn"] = self.turn
        jsonObj["forceNew"] = self.forceNew
        jsonObj["resolved"] = self.resolved
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        coords = jsonObj["coords"]
        surveyResults = jsonObj["surveyResults"]
        foundItems = jsonObj["foundItems"]
        typeShard = jsonObj["typeShard"]
        lp = 0
        if "lp" in jsonObj:
            lp = jsonObj["lp"]
        wildPoints = jsonObj["wildPoints"]
        turn = jsonObj["turn"]
        resolved = jsonObj["resolved"]
        forceNew = jsonObj.get("forceNew", False)
        return cls(actionId=actionId,
                   coords=coords,
                   surveyResults=surveyResults,
                   foundItems=foundItems,
                   typeShard=typeShard,
                   lp=lp,
                   wildPoints=wildPoints,
                   turn=turn,
                   forceNew=forceNew,
                   resolved=resolved)

# Evolve

class EvolveAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 pkmnId: str,
                 pkmnName: str,
                 newSpecies: str,
                 newMoves: list[str] = None,
                 item: str = "",
                 shedinja: Pokemon = None,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.pkmnId = pkmnId
        self.pkmnName = pkmnName
        self.newSpecies = newSpecies
        self.newMoves = newMoves if newMoves else []
        self.item = item
        self.shedinja = shedinja
        self.actionType = ActionType.Evolve

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        speciesName = SpeciesMap[self.newSpecies].displayName
        moveString = ""
        if self.newMoves:
            moveDisplayNames = [MoveNameMap[m] for m in self.newMoves]
            moveString = f", who learned the moves {format_list_with_and(moveDisplayNames)}"
        shedinjaString = " (and caught a Shedinja)" if self.shedinja else ""
        return f"Evolved {self.pkmnName} into {speciesName}{moveString}{shedinjaString}"

    def updatePlayer(self, player):
        pkmn: Pokemon = player.getPokemon(self.pkmnId)
        pkmn.species = self.newSpecies
        pkmn.turnsInParty = 0
        if self.item:
            item = Item(self.item, 1)
            player.removeItem(item)
        for move in self.newMoves:
            pkmn.learnMove(move)
        if self.shedinja:
            # The Shedinja's level should be set here, to the Pokemon's
            # current level, because it may have retroactively changed.
            self.shedinja.level = pkmn.level
            player.team.append(self.shedinja)

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["turn"] = self.turn
        jsonObj["pkmnId"] = self.pkmnId
        jsonObj["pkmnName"] = self.pkmnName
        jsonObj["newSpecies"] = self.newSpecies
        if self.newMoves:
            jsonObj["newMoves"] = self.newMoves.copy()
        if self.item:
            jsonObj["item"] = self.item
        if self.shedinja:
            jsonObj["shedinja"] = self.shedinja.toJson()
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pkmnId = jsonObj["pkmnId"]
        pkmnName = jsonObj["pkmnName"]
        newSpecies = jsonObj["newSpecies"]
        newMoves = []
        if "newMoves" in jsonObj:
            newMoves = jsonObj["newMoves"]
        item = ""
        if "item" in jsonObj:
            item = jsonObj["item"]
        shedinja = None
        if "shedinja" in jsonObj:
            shedinja = Pokemon.fromJson(jsonObj["shedinja"])
        return cls(actionId=actionId,
                   turn=turn,
                   pkmnId=pkmnId,
                   pkmnName=pkmnName,
                   newSpecies=newSpecies,
                   newMoves=newMoves,
                   item=item,
                   shedinja=shedinja)

# Box

class BoxAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 pkmnId: str,
                 pkmnName: str,
                 store: bool,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.pkmnId = pkmnId
        self.pkmnName = pkmnName
        self.store = store
        self.actionType = ActionType.Box

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        verb = "Sent" if self.store else "Retrieved"
        adverb = "to" if self.store else "from"
        return f"{verb} {self.pkmnName} {adverb} the box"

    def updatePlayer(self, player):
        pkmn = player.getPokemon(self.pkmnId)
        if self.store:
            player.team = [p for p in player.team if p.id != self.pkmnId]
            player.pendingFromBox = [p for p in player.pendingFromBox if p.id != self.pkmnId]
            player.box.append(pkmn)
        else:
            player.box = [p for p in player.box if p.id != self.pkmnId]
            player.pendingFromBox.append(pkmn)

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "pkmnId": self.pkmnId,
            "pkmnName": self.pkmnName,
            "store": self.store
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pkmnId = jsonObj["pkmnId"]
        pkmnName = jsonObj["pkmnName"]
        store = jsonObj["store"]
        return cls(actionId=actionId,
                   turn=turn,
                   pkmnId=pkmnId,
                   pkmnName=pkmnName,
                   store=store)

# Release

class ReleaseAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 pkmnId: str,
                 pkmnName: str,
                 cost: int,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.pkmnId = pkmnId
        self.pkmnName = pkmnName
        self.cost = cost
        self.actionType = ActionType.Release

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        return f"Released {self.pkmnName} (cost: {self.cost} LP)"

    def updatePlayer(self, player):
        player.team = [p for p in player.team if p.id != self.pkmnId]
        player.pendingFromBox = [p for p in player.pendingFromBox if p.id != self.pkmnId]
        player.box = [p for p in player.box if p.id != self.pkmnId]
        player.currency[Currency.LeaguePoints] -= self.cost
        player.releaseCount += 1

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "pkmnId": self.pkmnId,
            "pkmnName": self.pkmnName,
            "cost": self.cost
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pkmnId = jsonObj["pkmnId"]
        pkmnName = jsonObj["pkmnName"]
        cost = jsonObj["cost"]
        return cls(actionId=actionId,
                   turn=turn,
                   pkmnId=pkmnId,
                   pkmnName=pkmnName,
                   cost=cost)

# Trade

class TradeAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 recipientId: str,
                 recipientName: str,
                 pokemon: Pokemon = None,
                 item: Item = None,
                 lp: int = 0,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.recipientId = recipientId
        self.recipientName = recipientName
        self.pokemon = pokemon
        self.item = item
        self.lp = lp
        self.actionType = ActionType.Trade

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        if self.pokemon:
            return f"Traded {self.pokemon.displayName} to {self.recipientName}"
        elif self.item:
            return f"Traded {self.item.displayName} ({self.item.quantity}) to {self.recipientName}"
        else:
            return f"Traded {self.lp} LP to {self.recipientName}"

    def updatePlayer(self, player):
        if self.pokemon:
            player.box = [p for p in player.box if p.id != self.pokemon.id]
        elif self.item:
            player.removeItem(self.item)
        else:
            player.currency[Currency.LeaguePoints] -= self.lp

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["turn"] = self.turn
        jsonObj["recipientId"] = self.recipientId
        jsonObj["recipientName"] = self.recipientName
        if self.pokemon:
            jsonObj["pokemon"] = self.pokemon.toJson()
        if self.item:
            jsonObj["item"] = self.item.toJson()
        if self.lp:
            jsonObj["lp"] = self.lp
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        recipientId = jsonObj["recipientId"]
        recipientName = jsonObj["recipientName"]
        pokemon = None
        if "pokemon" in jsonObj:
            pokemon = Pokemon.fromJson(jsonObj["pokemon"])
        item = None
        if "item" in jsonObj:
            item = Item.fromJson(jsonObj["item"])
        lp = 0
        if "lp" in jsonObj:
            lp = jsonObj["lp"]
        return cls(actionId=actionId,
                   turn=turn,
                   recipientId=recipientId,
                   recipientName=recipientName,
                   pokemon=pokemon,
                   item=item,
                   lp=lp)

# Trade Receive

class TradeReceiveAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 senderId: str,
                 senderName: str,
                 pokemon: Pokemon = None,
                 item: Item = None,
                 lp: int = 0,
                 resolved: bool = True,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.senderId = senderId
        self.senderName = senderName
        self.pokemon = pokemon
        self.item = item
        self.lp = lp
        self.resolved = resolved
        self.actionType = ActionType.TradeReceive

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
        if self.pokemon:
            return f"Received {self.pokemon.displayName} from {self.senderName}"
        elif self.item:
            return f"Received {self.item.displayName} ({self.item.quantity}) from {self.senderName}"
        else:
            return f"Received {self.lp} LP from {self.senderName}"

    def updatePlayer(self, player):
        if self.resolved:
            if self.pokemon:
                player.box.append(self.pokemon)
            elif self.item:
                player.addItem(self.item)
            else:
                player.currency[Currency.LeaguePoints] += self.lp

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["turn"] = self.turn
        jsonObj["senderId"] = self.senderId
        jsonObj["senderName"] = self.senderName
        if self.pokemon:
            jsonObj["pokemon"] = self.pokemon.toJson()
        if self.item:
            jsonObj["item"] = self.item.toJson()
        if self.lp:
            jsonObj["lp"] = self.lp
        jsonObj["resolved"] = self.resolved
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        senderId = jsonObj["senderId"]
        senderName = jsonObj["senderName"]
        pokemon = None
        if "pokemon" in jsonObj:
            pokemon = Pokemon.fromJson(jsonObj["pokemon"])
        item = None
        if "item" in jsonObj:
            item = Item.fromJson(jsonObj["item"])
        lp = 0
        if "lp" in jsonObj:
            lp = jsonObj["lp"]
        resolved = jsonObj["resolved"]
        return cls(actionId=actionId,
                   turn=turn,
                   senderId=senderId,
                   senderName=senderName,
                   pokemon=pokemon,
                   item=item,
                   lp=lp,
                   resolved=resolved)


# Craft

class CraftAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 created: list[str],
                 used: list[Item],
                 cost: int,
                 free: bool = False,
                 freeBerry: bool = False,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.created = created
        self.used = used
        self.cost = cost
        self.free = free
        self.freeBerry = freeBerry
        self.actionType = ActionType.Craft

    @property
    def actionCost(self) -> int:
        if self.free or self.freeBerry:
            return 0
        return 1

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        items = []
        if self.freeBerry:
            return f"Crafted {ItemCatalog[self.created[0]].displayName}/ies as a free berry craft"
        for item in self.created:
            if ' | untradeable' in item:
                itemObj = Item(name=item.split(' | ')[0], quantity=1, untradeableQuantity=1)
            else:
                itemObj = Item(name=item, quantity=1)
            items.append(itemObj.displayName)
        return (f"Crafted: {format_list_with_and(items)}{" (0 actions used)" if self.free else ''}")

    def updatePlayer(self, player):
        # Raise the player's Trainer Level
        if not self.free and not self.freeBerry:
            player.level += 1

        # Put the created items into the trainer's inventory
        for item in self.created:
            if self.freeBerry and player.gymTrainerLevel >= 4:
                itemObj = Item(name=item, quantity=2)
            elif ' | untradeable' in item:
                itemObj = Item(name=item.split(' | ')[0], quantity=1, untradeableQuantity=1)
            else:
                itemObj = Item(name=item, quantity=1)
            player.addItem(itemObj)

        # Take the used mats out of the trainer's inventory
        for itemObj in self.used:
            player.removeItem(itemObj)

        # Subtract the cost (and give the refund if applicable)
        player.currency[Currency.LeaguePoints] -= self.cost

        # If this was a free craft, reduce the player's remaining free crafts
        if self.free:
            player.freeCrafts -= len(self.created)

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "created": self.created,
            "used": [mat.toJson() for mat in self.used],
            "cost": self.cost,
            "free": self.free,
            "freeBerry": self.freeBerry}

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        created = jsonObj["created"]
        used = [Item.fromJson(mat) for mat in jsonObj["used"]]
        cost = jsonObj["cost"]
        free = False
        if 'free' in jsonObj:
            free = jsonObj["free"]
        freeBerry = jsonObj.get('freeBerry', False)
        return cls(actionId=actionId,
                   turn=turn,
                   created=created,
                   used=used,
                   cost=cost,
                   free=free,
                   freeBerry=freeBerry)


# Shop

class ShopAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 item: Item,
                 shop: Shop,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.item = item
        self.shop = shop
        self.actionType = ActionType.Shop

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        if self.shop == Shop.Card:
            price = int(self.item.quantity * shopInventory[self.shop][self.item.card])
            if not self.item.cardName.endswith(' BREAK'):
                price = "a small fortune in"
            card_string = f"({self.item.card}) "
        else:
            price = int(self.item.quantity * shopInventory[self.shop][self.item.name])
            card_string = ''
        return (f"Bought {self.item.quantity} {self.item.displayName}{'s' if self.item.quantity > 1 else ''}"
                f"{card_string} from the {self.shop.value} for "
                f"{price} "
                f"{shopCurrency[self.shop].value} "
                f"(before discounts)")

    def updatePlayer(self, player):
        # Put the bought items into the trainer's inventory
        player.addItem(self.item)

        # Calculate the discount
        discount, aceDiscountUsed = player.calculateDiscount(item=self.item.name, quantity=self.item.quantity)
        if aceDiscountUsed:
            player.aceDiscounts -= 1

        # Take the paid currency from the trainer's wallet
        if self.shop == Shop.Card:
            price = int(self.item.quantity * shopInventory[self.shop][self.item.card])
            if not self.item.cardName.endswith(' BREAK'):
                price += 500 * player.exCardsBought
            price = int(price * (100 - discount)/100)
            player.currency[shopCurrency[self.shop]] -= price
        else:
            player.currency[shopCurrency[self.shop]] -= int(self.item.quantity * shopInventory[self.shop][self.item.name]
                                                            * (100 - discount)//100)

        # If what they bought was an ex card, raise the price of future ex purchases
        if self.item.card and not self.item.cardName.endswith(' BREAK'):
            player.exCardsBought += 1

        # If the item is something you can only buy once from that shop, add it to the player's file
        if self.shop in shopUniqueList and self.item.name in shopUniqueList[self.shop]:
            if self.shop in player.uniqueShopBuys:
                player.uniqueShopBuys[self.shop].append(self.item.name)
            else:
                player.uniqueShopBuys[self.shop] = [self.item.name]

        # If the item is otherwise something you can only a certain # of from that shop, add it to the player's file
        if self.shop in shopLimitedList and self.item.name in shopLimitedList[self.shop]:
            if self.shop in player.limitedShopBuys:
                player.limitedShopBuys[self.shop][self.item.name] += self.item.quantity
            else:
                player.limitedShopBuys[self.shop] = {self.item.name: self.item.quantity}

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "item": self.item.toJson(),
            "shop": self.shop.value}

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        item = Item.fromJson(jsonObj["item"])
        shop = Shop(jsonObj["shop"])
        return cls(actionId=actionId,
                   turn=turn,
                   item=item,
                   shop=shop)

# Use TM

class UseTMAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 tm: Item,
                 pkmnId: str,
                 pkmnName: str,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.tm = tm
        self.pkmnId = pkmnId
        self.pkmnName = pkmnName
        self.actionType = ActionType.UseTM

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Used {self.tm.displayName} on {self.pkmnName}"

    def updatePlayer(self, player):
        pkmn: Pokemon = player.getPokemon(self.pkmnId)
        moveName = self.tm.name.replace("-tm","")
        pkmn.moves.append(moveName)
        pkmn.tmsUsed += 1
        player.removeItem(self.tm)

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "tm": self.tm.toJson(),
            "pkmnId": self.pkmnId,
            "pkmnName": self.pkmnName
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        tm = Item.fromJson(jsonObj["tm"])
        pkmnId = jsonObj["pkmnId"]
        pkmnName = jsonObj["pkmnName"]
        return cls(actionId=actionId,
                   turn=turn,
                   tm=tm,
                   pkmnId=pkmnId,
                   pkmnName=pkmnName)

# Use Consumable

class UseConsumableAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 consumable: Item,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.consumable = consumable
        self.actionType = ActionType.UseConsumable

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Consumed {self.consumable.displayName}"

    def updatePlayer(self, player):
        if self.turn not in player.consumedItems:
            player.consumedItems[self.turn] = []
        player.consumedItems[self.turn].append(self.consumable)
        player.removeItem(self.consumable)

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "consumable": self.consumable.toJson()
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        consumable = Item.fromJson(jsonObj["consumable"])
        return cls(actionId=actionId,
                   turn=turn,
                   consumable=consumable)


# Voucher

class RedeemVoucherAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 voucher: Voucher,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.voucher = voucher
        self.actionType = ActionType.RedeemVoucher

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Redeemed a {ItemCatalog[self.voucher.name].displayName}"

    def updatePlayer(self, player):
        for item in self.voucher.reward:
            player.addItem(item)

        toRemoveItemList = self.voucher.toRemove()
        for item in toRemoveItemList:
            player.removeItem(item)

        # QUICK FIX: give player extra movement if they got a mach bike
        if self.voucher == 'bike-voucher' and any(item.name == 'mach-bike' for item in self.voucher.reward):
            player.movement += 1
            player.routeMovement += 2

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "voucher": self.voucher.toJson()
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        voucher = Voucher.fromJson(jsonObj["voucher"])
        return cls(actionId=actionId,
                   turn=turn,
                   voucher=voucher)

# Old Voucher Action
class VoucherAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 voucher: str,
                 reward: list[Item],
                 toRemove: list[Item],
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.voucher = voucher
        self.reward = reward
        self.toRemove = toRemove
        self.actionType = ActionType.Voucher

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Redeemed a {VoucherType(self.voucher).name} Voucher"

    def updatePlayer(self, player):
        for item in self.reward:
            player.addItem(item)

        for item in self.toRemove:
            player.removeItem(item)

        # QUICK FIX: give player extra movement if they got a mach bike
        if self.voucher == 'bike-voucher' and any(item.name == 'mach-bike' for item in self.reward):
            player.movement += 1
            player.routeMovement += 2

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "voucher": self.voucher,
            "reward": [item.toJson() for item in self.reward],
            "toRemove": [item.toJson() for item in self.toRemove]
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        voucher = jsonObj["voucher"]
        reward = [Item.fromJson(item) for item in jsonObj["reward"]]
        toRemove = [Item.fromJson(item) for item in jsonObj["toRemove"]]
        return cls(actionId=actionId,
                   turn=turn,
                   voucher=voucher,
                   reward=reward,
                   toRemove=toRemove)

# Heart Scale

class HeartScaleAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 pkmnId: str,
                 pkmnName: str,
                 move: str,
                 cost: int,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.pkmnId = pkmnId
        self.pkmnName = pkmnName
        self.move = move
        self.cost = cost
        self.actionType = ActionType.HeartScale

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        moveName = MoveNameMap[self.move]
        costPlural = "Scale" if self.cost == 1 else "Scales"
        return f"Taught {moveName} to {self.pkmnName} (cost {self.cost} Heart {costPlural})"

    def updatePlayer(self, player):
        pkmn: Pokemon = player.getPokemon(self.pkmnId)
        pkmn.moves.append(self.move)
        pkmn.tmsUsed += 1
        heartScale = Item(name="heart-scale", quantity=self.cost)
        player.removeItem(heartScale)

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "pkmnId": self.pkmnId,
            "pkmnName": self.pkmnName,
            "move": self.move,
            "cost": self.cost
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pkmnId = jsonObj["pkmnId"]
        pkmnName = jsonObj["pkmnName"]
        move = jsonObj["move"]
        cost = jsonObj["cost"]
        return cls(actionId=actionId,
                   turn=turn,
                   pkmnId=pkmnId,
                   pkmnName=pkmnName,
                   move=move,
                   cost=cost)

# Delete Move

class DeleteMoveAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 pkmnId: str,
                 pkmnName: str,
                 moveKept: str,
                 moveDeleted: str,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.pkmnId = pkmnId
        self.pkmnName = pkmnName
        self.moveKept = moveKept
        self.moveDeleted = moveDeleted
        self.actionType = ActionType.DeleteMove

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
        keptMove = MoveNameMap[self.moveKept]
        deletedMove = MoveNameMap[self.moveDeleted]
        return f"Chose {keptMove} over {deletedMove} for {self.pkmnName}"

    def updatePlayer(self, player):
        pkmn: Pokemon = player.getPokemon(self.pkmnId)
        pkmn.moves = [m for m in pkmn.moves if m != self.moveDeleted]

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "pkmnId": self.pkmnId,
            "pkmnName": self.pkmnName,
            "moveKept": self.moveKept,
            "moveDeleted": self.moveDeleted
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pkmnId = jsonObj["pkmnId"]
        pkmnName = jsonObj["pkmnName"]
        moveKept = jsonObj["moveKept"]
        moveDeleted = jsonObj["moveDeleted"]
        return cls(actionId=actionId,
                   turn=turn,
                   pkmnId=pkmnId,
                   pkmnName=pkmnName,
                   moveKept=moveKept,
                   moveDeleted=moveDeleted)


# Daycare

class DaycareAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 pokemonName: str,
                 pokemonId: str,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.pokemonName = pokemonName
        self.pokemonId = pokemonId
        self.actionType = ActionType.Daycare

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Gave {self.pokemonName} some time at the daycare"

    def updatePlayer(self, player):
        pokemon: Pokemon = player.getPokemon(self.pokemonId)
        oldLevel = pokemon.level
        newLevel = player.pokemonLevel
        pokemon.updateMoves(oldLevel, newLevel - oldLevel)
        pokemon.level = newLevel
        player.currency[Currency.LeaguePoints] -= 1000

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "pokemonName": self.pokemonName,
            "pokemonId": self.pokemonId,
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pokemonName = jsonObj["pokemonName"]
        pokemonId = jsonObj["pokemonId"]
        return cls(actionId=actionId,
                   turn=turn,
                   pokemonName=pokemonName,
                   pokemonId=pokemonId)

# Haul

class HaulAction(PlayerAction):
    def __init__(self,
                 coords: str,
                 pokemon: str,
                 wildPoints: int,
                 anglerCoins: int,
                 weight: float,
                 turn: int,
                 professionAction: bool = False,
                 success: bool = True,
                 resolved: bool = True,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.coords = coords
        self.pokemon = pokemon
        self.wildPoints = wildPoints
        self.anglerCoins = anglerCoins
        self.weight = weight
        self.professionAction = professionAction
        self.success = success
        self.resolved = resolved
        self.actionType = ActionType.Haul

    @property
    def actionCost(self) -> int:
        return 0 if self.professionAction else 1

    @property
    def professionActionCost(self) -> int:
        return 1 if self.professionAction else 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        displayName = SpeciesMap[self.pokemon].displayName
        tileName = Tile.fromCoords(self.coords).getDisplayString()
        return (f"Fished in {tileName} for the fishing contest, "
                f"earning {self.wildPoints} Wild Points, and found "
                f"{displayName} (weighing {self.weight:.2f} kg, and "
                f"worth {self.anglerCoins} Angler Coins)")

    def updatePlayer(self, player):
        if self.resolved:
            player.level += 1
            if self.professionAction:
                player.addPokemonLevel()
            player.surveyHistory.append((self.turn, self.coords))
            if not player.fishingContestData:
                player.fishingContestData = FishingContestData()
            if self.success:
                player.currency[Currency.WildsPoints] += self.wildPoints
                player.currency[Currency.AnglerCoins] += self.anglerCoins
                player.fishingContestData.waterRouteMovement = 0
                player.fishingContestData.oceanMovement = 0
                player.fishingContestData.whirlpoolMovement = 0
                if self.weight > player.fishingContestData.heaviestWeight:
                    player.fishingContestData.heaviestWeight = self.weight
            else:
                player.currency[Currency.AnglerCoins] += self.anglerCoins//2
                reduced_weight = self.weight / player.fishingContestData.getWeightMultiplier()
                if reduced_weight > player.fishingContestData.heaviestWeight:
                    player.fishingContestData.heaviestWeight = reduced_weight


    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["coords"] = self.coords
        jsonObj["pokemon"] = self.pokemon
        jsonObj["wildPoints"] = self.wildPoints
        jsonObj["anglerCoins"] = self.anglerCoins
        jsonObj["weight"] = self.weight
        jsonObj["turn"] = self.turn
        jsonObj["professionAction"] = self.professionAction
        jsonObj["success"] = self.success
        jsonObj["resolved"] = self.resolved
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        coords = jsonObj["coords"]
        pokemon = jsonObj["pokemon"]
        wildPoints = jsonObj["wildPoints"]
        anglerCoins = jsonObj["anglerCoins"]
        weight = jsonObj["weight"]
        turn = jsonObj["turn"]
        professionAction = jsonObj["professionAction"]
        success = jsonObj["success"]
        resolved = jsonObj["resolved"]
        return cls(coords=coords,
                   pokemon=pokemon,
                   wildPoints=wildPoints,
                   anglerCoins=anglerCoins,
                   weight=weight,
                   turn=turn,
                   professionAction=professionAction,
                   success=success,
                   resolved=resolved,
                   actionId=actionId)


# Refund Gimmick Cards

class RefundGimmickAction(PlayerAction):
    def __init__(self,
                 cards: list[str],
                 turn: int,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.cards = cards
        self.actionType = ActionType.RefundGimmick

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return (f"Traded in {format_list_with_and(self.cards)} for a booster pack")

    def updatePlayer(self, player):
        for card in self.cards:
            cardObj = Item(name='trading-card', quantity=1, card=card)
            player.removeItem(cardObj)
        player.addItem(Item(name='booster-pack', quantity=1))

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["cards"] = self.cards
        jsonObj["actionId"] = self.actionId
        jsonObj["turn"] = self.turn
        jsonObj["actionType"] = self.actionType
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        cards = jsonObj["cards"]
        turn = jsonObj["turn"]
        return cls(cards=cards,
                   turn=turn,
                   actionId=actionId)


# Sell Card

class SellCardAction(PlayerAction):
    def __init__(self,
                 card: str,
                 quantity: int,
                 turn: int,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.card = card
        self.quantity = quantity
        self.actionType = ActionType.SellCard

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Sold {self.quantity} {'copy' if self.quantity == 1 else 'copies'} of {self.card}"

    def updatePlayer(self, player):
        cardObj = Item(name='trading-card', quantity=self.quantity, card=self.card)
        player.removeItem(cardObj)
        player.currency[Currency.LeaguePoints] += 10 * self.quantity

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["card"] = self.card
        jsonObj["quantity"] = self.quantity
        jsonObj["actionId"] = self.actionId
        jsonObj["turn"] = self.turn
        jsonObj["actionType"] = self.actionType
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        card = jsonObj["card"]
        quantity = jsonObj["quantity"]
        turn = jsonObj["turn"]
        return cls(card=card,
                   quantity=quantity,
                   turn=turn,
                   actionId=actionId)


# Turn In Starter

class TurnInStarterAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 pokemonName: str,
                 pokemonId: str,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.pokemonName = pokemonName
        self.pokemonId = pokemonId
        self.actionType = ActionType.TurnInStarter

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return f"Gave {self.pokemonName} back to the Gym"

    def updatePlayer(self, player):
        pokemon: Pokemon = player.getPokemon(self.pokemonId)
        if pokemon in player.team:
            player.team = [p for p in player.team if p.id != pokemon.id]
        if pokemon in player.box:
            player.box = [p for p in player.box if p.id != pokemon.id]
        if pokemon in player.pendingFromBox:
            player.pendingFromBox = [p for p in player.pendingFromBox if p.id != pokemon.id]
        player.turnedInStarter = True

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "pokemonName": self.pokemonName,
            "pokemonId": self.pokemonId,
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pokemonName = jsonObj["pokemonName"]
        pokemonId = jsonObj["pokemonId"]
        return cls(actionId=actionId,
                   turn=turn,
                   pokemonName=pokemonName,
                   pokemonId=pokemonId)


# Summer

class SummerAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.actionType = ActionType.Summer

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
        return f"Summer started!"

    def updatePlayer(self, player):
        player.currency[Currency.LeaguePoints] += 1001

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        return cls(actionId=actionId,
                   turn=turn)

# Excavate

class ExcavateAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 coords: str,
                 items: list[str],
                 wildPoints: int,
                 fossil: str = None,
                 pokemon: Pokemon = None,
                 species: str = "",
                 secondSpecialization: EnergyType | None = None,
                 movesOverride: list[str] | None = None,
                 evoSpecified: bool = True,
                 evoLevelsSpecified: bool = True,
                 freeAction: bool = False,
                 profession: bool = False,
                 resolved: bool = True,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.coords = coords
        self.items = items
        self.wildPoints = wildPoints
        self.fossil = fossil
        self.pokemon = pokemon
        self.species = species
        self.secondSpecialization = secondSpecialization
        self.movesOverride = movesOverride if movesOverride else []
        self.evoSpecified = evoSpecified
        self.evoLevelsSpecified = evoLevelsSpecified
        self.freeAction = freeAction
        self.profession = profession
        self.resolved = resolved
        self.actionType = ActionType.Excavate

    @property
    def actionCost(self) -> int:
        return 0 if self.freeAction or self.profession else 1

    @property
    def professionActionCost(self) -> int:
        return 1 if self.profession else 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        if not self.resolved:
            return f"Excavating on {self.coords}..."
        foundItems = self.items
        if self.fossil:
            foundItems.append(self.fossil)
        foundStr = ""
        if self.items:
            itemStr = format_list_with_and([ItemCatalog[i].displayName for i in foundItems])
            foundStr = f" and found {itemStr}"
        pokemonStr = ""
        if self.pokemon:
            pokemonStr = f" and caught {self.pokemon.displayName}"
        return f"Excavated on {self.coords}{foundStr}{pokemonStr}"

    def updatePlayer(self, player):
        if self.resolved:
            initialLevel = player.explorerLevel
            player.searchHistory.append((self.turn, self.coords))
            if player.explorerLevel == 5 and initialLevel == 4:
                player.freeExplores += 1
            player.addPokemonLevel()
            if self.profession:
                player.level += 1
            if self.secondSpecialization:
                player.types.append(self.secondSpecialization)
            for item in self.items:
                itemObj = Item(item, quantity=1)
                player.addItem(itemObj)
            player.currency[Currency.WildsPoints] += self.wildPoints
            if self.fossil:
                fossilObj = Item(self.fossil, quantity=1)
                player.addItem(fossilObj)
                player.excavatesSinceFossil = 0
            else:
                player.excavatesSinceFossil += 1
            if not self.items:
                player.currency[Currency.ArchaeologicalCredit] += 10
            if self.pokemon:
                if self.movesOverride:
                    self.pokemon.moves = self.movesOverride
                if self.pokemon.registration == PkmnRegStatus.Trade:
                    player.box.append(self.pokemon)
                elif self.pokemon.registration == PkmnRegStatus.Utility:
                    if player.utilitySlotOpen:
                        player.team.append(self.pokemon)
                    else:
                        player.box.append(self.pokemon)
                else:
                    if player.openBattlePartySlots:
                        player.team.append(self.pokemon)
                    else:
                        player.box.append(self.pokemon)

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["turn"] = self.turn
        jsonObj["coords"] = self.coords
        jsonObj["items"] = self.items.copy()
        jsonObj["wildPoints"] = self.wildPoints
        if self.fossil:
            jsonObj["fossil"] = self.fossil
        if self.pokemon:
            jsonObj["pokemon"] = self.pokemon.toJson()
        if self.species:
            jsonObj["species"] = self.species
        if self.secondSpecialization:
            jsonObj["secondSpecialization"] = self.secondSpecialization.value
        if self.movesOverride:
            jsonObj["movesOverride"] = self.movesOverride
        if not self.evoSpecified:
            jsonObj["evoSpecified"] = self.evoSpecified
        if not self.evoLevelsSpecified:
            jsonObj["evoLevelsSpecified"] = self.evoLevelsSpecified
        jsonObj["freeAction"] = self.freeAction
        jsonObj["profession"] = self.profession
        jsonObj["resolved"] = self.resolved
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        coords = jsonObj["coords"]
        items = jsonObj["items"]
        wildPoints = jsonObj["wildPoints"]
        fossil = jsonObj.get("fossil", None)
        pokemon = None
        if "pokemon" in jsonObj:
            pokemon = Pokemon.fromJson(jsonObj["pokemon"])
        species = jsonObj.get("species", "")
        secondSpecialization = None
        if "secondSpecialization" in jsonObj:
            secondSpecialization = EnergyType(jsonObj["secondSpecialization"])
        movesOverride = jsonObj.get("movesOverride", [])
        evoSpecified = jsonObj.get("evoSpecified", True)
        evoLevelsSpecified = jsonObj.get("evoLevelsSpecified", True)
        freeAction = jsonObj["freeAction"]
        profession = jsonObj["profession"]
        resolved = jsonObj["resolved"]
        return cls(actionId=actionId,
                   turn=turn,
                   coords=coords,
                   items=items,
                   wildPoints=wildPoints,
                   fossil=fossil,
                   pokemon=pokemon,
                   species=species,
                   secondSpecialization=secondSpecialization,
                   movesOverride=movesOverride,
                   evoSpecified=evoSpecified,
                   evoLevelsSpecified=evoLevelsSpecified,
                   freeAction=freeAction,
                   profession=profession,
                   resolved=resolved)

# Choose Ace Pokemon
class ChooseAcePokemonAction(PlayerAction):
    def __init__(self,
                    turn: int,
                    pokemonName: str,
                    pokemonId: str,
                    actionId: str = None):
            super().__init__(turn, actionId)
            self.pokemonName = pokemonName
            self.pokemonId = pokemonId
            self.actionType = ActionType.ChooseAcePokemon

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False
            
    @property
    def displayString(self) -> str:
        return f"You have chosen {self.pokemonName} as your Ace Pokémon!"

    def updatePlayer(self, player):
        pokemon: Pokemon = player.getPokemon(self.pokemonId)
        pokemon.ace = True
        player.previouslyDeclaredAce += 1
        
    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "pokemonName": self.pokemonName,
            "pokemonId": self.pokemonId,
        }
        
    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pokemonName = jsonObj["pokemonName"]
        pokemonId = jsonObj["pokemonId"]
        return cls(actionId=actionId,
                    turn=turn,
                    pokemonName=pokemonName,
                    pokemonId=pokemonId)


# Choose Hotshot Pokémon

class ChooseHotshotPokemonAction(PlayerAction):
    def __init__(self,
                    turn: int,
                    pokemonName: str,
                    pokemonId: str,
                    actionId: str = None):
            super().__init__(turn, actionId)
            self.pokemonName = pokemonName
            self.pokemonId = pokemonId
            self.actionType = ActionType.ChooseHotshotPokemon

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False
            
    @property
    def displayString(self) -> str:
        return f"You have chosen {self.pokemonName} as your Hotshot Pokémon!"

    def updatePlayer(self, player):
        pokemon: Pokemon = player.getPokemon(self.pokemonId)
        pokemon.hotshot = True
        player.previouslyDeclaredHotshot += 1
        
    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "pokemonName": self.pokemonName,
            "pokemonId": self.pokemonId,
        }
        
    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        pokemonName = jsonObj["pokemonName"]
        pokemonId = jsonObj["pokemonId"]
        return cls(actionId=actionId,
                    turn=turn,
                    pokemonName=pokemonName,
                    pokemonId=pokemonId)

# Excavate Trade

class ExcavateTradeAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 item: str,
                 quantity: str,
                 credit: int,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.item = item
        self.quantity = quantity
        self.credit = credit
        self.actionType = ActionType.ExcavateTrade

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        itemName = ItemCatalog[self.item].displayName
        return f"Traded in {self.quantity} {itemName} for {self.credit} Archaeological Credit"

    def updatePlayer(self, player):
        tradeItem = Item(name=self.item, quantity=self.quantity)
        player.removeItem(tradeItem)
        player.currency[Currency.ArchaeologicalCredit] += self.credit

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "actionId": self.actionId,
            "turn": self.turn,
            "item": self.item,
            "quantity": self.quantity,
            "credit": self.credit
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        item = jsonObj["item"]
        quantity = jsonObj["quantity"]
        credit = jsonObj["credit"]
        return cls(actionId=actionId,
                   turn=turn,
                   item=item,
                   quantity=quantity,
                   credit=credit)

# Restore

class RestoreAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 usedItem: Item,
                 restoredItem: Item = None,
                 restoredSpecies: str = "",
                 restoredPokemon: Pokemon = None,
                 secondSpecialization: EnergyType = None,
                 resolved: bool = True,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.usedItem = usedItem
        self.restoredItem = restoredItem
        self.restoredSpecies = restoredSpecies
        self.restoredPokemon = restoredPokemon
        self.secondSpecialization = secondSpecialization
        self.resolved = resolved
        self.actionType = ActionType.Restore

    def __eq__(self, value):
        return self.actionId == value.actionId

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        if self.resolved:
            article1 = "an" if self.usedItem.displayName.lower() in "aeiou" else "a"
            if self.restoredPokemon:
                article2 = "an" if self.restoredPokemon.speciesName.lower() in "aeiou" else "a"
                return f"Restored {article1} {self.usedItem.displayName} into {article2} {self.restoredPokemon.speciesName}"
            else:
                article2 = "an" if self.restoredItem.displayName.lower() in "aeiou" else "a"
                return f"Restored {article1} {self.usedItem.displayName} into {article2} {self.restoredItem.displayName}"
        else:
            return "Restoring an ancient artifact..."

    def updatePlayer(self, player):
        if self.resolved:
            player.removeItem(self.usedItem)
            if self.secondSpecialization:
                player.types.append(self.secondSpecialization)
            if self.restoredItem:
                player.addItem(self.restoredItem)
                player.currency[Currency.ArchaeologicalCredit] -= 9
            elif self.restoredPokemon:
                if self.restoredPokemon.registration == PkmnRegStatus.Battle:
                    if player.openBattlePartySlots > 0:
                        player.team.append(self.restoredPokemon)
                    else:
                        player.box.append(self.restoredPokemon)
                elif self.restoredPokemon.registration == PkmnRegStatus.Utility:
                    if player.utilitySlotOpen:
                        player.team.append(self.restoredPokemon)
                    else:
                        player.box.append(self.restoredPokemon)
                else:
                    player.box.append(self.restoredPokemon)

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["turn"] = self.turn
        jsonObj["usedItem"] = self.usedItem.toJson()
        if self.restoredItem:
            jsonObj["restoredItem"] = self.restoredItem.toJson()
        if self.restoredSpecies:
            jsonObj["restoredSpecies"] = self.restoredSpecies
        if self.restoredPokemon:
            jsonObj["restoredPokemon"] = self.restoredPokemon.toJson()
        if self.secondSpecialization:
            jsonObj["secondSpecialization"] = self.secondSpecialization.value
        jsonObj["resolved"] = self.resolved
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        usedItem = Item.fromJson(jsonObj["usedItem"])
        restoredItem = None
        if "restoredItem" in jsonObj:
            restoredItem = Item.fromJson(jsonObj["restoredItem"])
        restoredSpecies = jsonObj.get("restoredSpecies", "")
        restoredPokemon = None
        if "restoredPokemon" in jsonObj:
            restoredPokemon = Pokemon.fromJson(jsonObj["restoredPokemon"])
        secondSpecialization = None
        if "secondSpecialization" in jsonObj:
            secondSpecialization = EnergyType(jsonObj["secondSpecialization"])
        resolved = jsonObj["resolved"]
        return cls(actionId=actionId,
                   turn=turn,
                   usedItem=usedItem,
                   restoredItem=restoredItem,
                   restoredSpecies=restoredSpecies,
                   restoredPokemon=restoredPokemon,
                   secondSpecialization=secondSpecialization,
                   resolved=resolved)


# Ultra Expedition

class UltraExpeditionAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 resolved: bool = False,
                 result: ResultReport = ResultReport.Unreported,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.resolved = resolved
        self.result = result
        self.actionType = ActionType.UltraExpedition

    @property
    def actionCost(self) -> int:
        return 1

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return True

    @property
    def displayString(self) -> str:
        if self.resolved:
            if self.result == ResultReport.Win:
                return "Emerged victorious from the Ultra Jungle"
            if self.result == ResultReport.Loss:
                return "Braved the Ultra Jungle and came out mostly unscathed"
        else:
            return f"Entered the Ultra Jungle..."

    def updatePlayer(self, player):
        player.useAnyMovement(1)
        if self.result != ResultReport.Unreported:
            player.level += 1
            # Give the player packs to open and money
            player.currency[Currency.LeaguePoints] += 250
            player.addItem(Item(name='booster-pack', quantity=2))
            if player.teamBreakLevel >= 4:
                player.addItem(Item(name='booster-pack', quantity=1))

    def toJson(self) -> dict:
        return {
            "actionType": self.actionType,
            "resolved": self.resolved,
            "result": self.result.value,
            "actionId": self.actionId,
            "turn": self.turn
        }

    @classmethod
    def fromJson(cls, jsonObj: dict):
        resolved = jsonObj["resolved"]
        result = ResultReport(jsonObj["result"])
        actionId = jsonObj["actionId"]
        turn = jsonObj["turn"]
        return cls(resolved=resolved,
                   result=result,
                   actionId=actionId,
                   turn=turn)


# Executive Perk

class ExecutivePerkAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 cards: list[Item],
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.cards = cards
        self.actionType = ActionType.ExecutivePerk

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return "Used your Break Executive privilege to requisition supplies"

    def updatePlayer(self, player):
        # Add the cards to the player's inventory
        for card in self.cards:
            player.addItem(card)

        # Mark the player as having used their executive perk
        player.execPerkUsed = True

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["cards"] = [card.toJson() for card in self.cards]
        jsonObj["turn"] = self.turn
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        cards = [Item.fromJson(card) for card in jsonObj["cards"]]
        turn = jsonObj["turn"]
        return cls(actionId=actionId,
                   cards=cards,
                   turn=turn)


# UB Reward

class UBRewardAction(PlayerAction):
    def __init__(self,
                 turn: int,
                 card: Item,
                 actionId: str = None):
        super().__init__(turn, actionId)
        self.card = card
        self.actionType = ActionType.UBReward

    @property
    def actionCost(self) -> int:
        return 0

    @property
    def professionActionCost(self) -> int:
        return 0

    @property
    def skippable(self) -> bool:
        return False

    @property
    def isActionLocked(self) -> bool:
        return False

    @property
    def displayString(self) -> str:
        return "Got a reward for your aid in the battle against the Ultra Beasts"

    def updatePlayer(self, player):
        # Add the card to the player's inventory
        player.addItem(self.card)

        # Mark the player as having used their executive perk
        player.ubRewardUsed = True

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["actionType"] = self.actionType
        jsonObj["actionId"] = self.actionId
        jsonObj["card"] = self.card.toJson()
        jsonObj["turn"] = self.turn
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict):
        actionId = None
        if "actionId" in jsonObj:
            actionId = jsonObj["actionId"]
        card = Item.fromJson(jsonObj["card"])
        turn = jsonObj["turn"]
        return cls(actionId=actionId,
                   card=card,
                   turn=turn)
