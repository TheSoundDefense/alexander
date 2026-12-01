from interactions import Embed
import json
import os
from pathlib import Path
from random import choices
from coreclasses.Item import Item, InsufficientItemException, NegativeNumberException, ItemCatalog
from coreclasses.Pokemon import Pokemon, SpeciesMap
from coreclasses.Action import PlayerAction, RatedBattleAction, ChallengeAction, CompletedChallengeAction
from coreclasses.Battle import BattleResult, ResultReport
from coreclasses.Contest import BugContestData, FishingContestData
from coreclasses.GameState import GameState
from coreclasses.Tile import Tile
from enums.actions import ActionType
from enums.items import Badge, Plushie, ItemType, Shop
from enums.player import Start, Profession, BreakPromotionReq, Currency
from enums.pokemon import EnergyType, PkmnRegStatus
from enums.world import Terrain
from info.gyms import badge_level_caps, badge_info
from info.professions import *
from info.world import Cities
from utils.cache import LockableCache
from utils.item_utils import addItem2List
from utils.locks import GetFileLock, GetStateLock
from utils.message_utils import CardType
from utils.state_io import read_state_json


##########
# Player #
##########

class PlayerNotFoundException(Exception):
    pass


class CurrentPlayerException(Exception):
    pass


class PokemonNotFoundException(Exception):
    pass


class MovementException(Exception):
    pass


class MultipleSaveException(Exception):
    pass


class BasePlayer:
    def __init__(self,
                 discordId: str,
                 discordName: str,
                 playerName: str,
                 start: Start,
                 currentTile: Tile,
                 types: list[EnergyType],
                 showdownName: str = "",
                 level: int = 5,
                 pokemonLevel: int = 5,
                 movement: int = 6,
                 routeMovement: int = 2,
                 rideBonusUsed: bool = False,
                 bonusGymMovementReceived: bool = False,
                 taxisRidden: int = 0,
                 currency = None,
                 team: list[Pokemon] = None,
                 box: list[Pokemon] = None,
                 pendingFromBox: list[Pokemon] = None,
                 portrait_url: str = "",
                 queuedActions: list[PlayerAction] = None,
                 inventory: list[Item] = None,
                 catches: dict[str, dict[Terrain, int]] = None,
                 contestCatches: dict[str, dict[Terrain, int]] = None,
                 basicTasksCompleted: list[str] = None,
                 intermediateTasksCompleted: list[str] = None,
                 advancedTasksCompleted: list[str] = None,
                 badges: list[Badge] = None,
                 ratedBattleHistory: list[BattleResult] = None,
                 duelHistory: list[BattleResult] = None,
                 breakPromotion: BreakPromotionReq = None,
                 surveyHistory: list[tuple[int, str]] = None,
                 searchHistory: list[tuple[int, str]] = None,
                 surveyDiscoveries: dict[str, list[Terrain]] = None,
                 lastInvestigatedTile: Tile | None = None,
                 investigateCount: int = 0,
                 challengeCount: int = 0,
                 aceStanding: int = 0,
                 streamerFollowing: int = 0,
                 aceHotshotWins: int = 0,
                 aceNewStarCount: int = 0,
                 internTaskCount: int = 0,
                 stipend: bool = False,
                 packsToOpen: int = 0,
                 plushies: list[Plushie] = None,
                 challenge: ChallengeAction = None,
                 gymHandicap: dict[Badge, int] = None,
                 unratedWinloss: dict[ResultReport, int] = None,
                 duelReceiveWinloss: dict[ResultReport, int] = None,
                 studyableTrainers: dict[int, list[str]] = None,
                 recentlyStudied: dict[int, str] = None,
                 consumedItems: dict[int, list[Item]] = None,
                 profession2RewardReceived: bool = False,
                 releaseCount: int = 0,
                 exCardsBought: int = 0,
                 freeCrafts: int = 0,
                 freeExplores: int = 0,
                 bankrupt: bool = False,
                 fishingContestData: FishingContestData = None,
                 bugContestData: BugContestData = None,
                 excavatesSinceFossil: int = 0,
                 uniqueShopBuys: dict[Shop, list[str]] = None,
                 limitedShopBuys: dict[Shop, dict[str, int]] = None,
                 turnedInStarter: bool = False,
                 previouslyDeclaredAce: int = 0,
                 previouslyDeclaredHotshot: int = 0,
                 execPerkUsed: bool = False,
                 ubRewardUsed: bool = False,
                 citiesDueled: list[str] = None,
                 aceDiscounts: int = 0):
        if currency is None:
            currency = {
                Currency.LeaguePoints: 0,
                Currency.WildsPoints: 0,
                Currency.AnglerCoins: 0,
                Currency.BugCatcherPoints: 0,
                Currency.ArchaeologicalCredit: 0
            }
        if team is None:
            team = []
        if box is None:
            box = []
        if pendingFromBox is None:
            pendingFromBox = []
        if basicTasksCompleted is None:
            basicTasksCompleted = []
        if intermediateTasksCompleted is None:
            intermediateTasksCompleted = []
        if advancedTasksCompleted is None:
            advancedTasksCompleted = []
        if badges is None:
            badges = []
        if ratedBattleHistory is None:
            ratedBattleHistory = []
        if duelHistory is None:
            duelHistory = []
        if plushies == None:
            plushies = []
        if gymHandicap == None:
            gymHandicap = {}
        if unratedWinloss == None:
            unratedWinloss = {ResultReport.Win: 0, ResultReport.Loss: 0}
        if duelReceiveWinloss == None:
            duelReceiveWinloss = {ResultReport.Win: 0, ResultReport.Loss: 0}
        if studyableTrainers == None:
            studyableTrainers = {}
        if recentlyStudied == None:
            recentlyStudied = {}
        if consumedItems == None:
            consumedItems = {}
        if surveyHistory == None:
            surveyHistory = []
        if searchHistory == None:
            searchHistory = []
        if uniqueShopBuys == None:
            uniqueShopBuys = {}
        if limitedShopBuys == None:
            limitedShopBuys = {}
        if citiesDueled == None:
            citiesDueled = []
        self.discordId = discordId
        self.discordName = discordName
        self.playerName = playerName
        self.showdownName = showdownName
        self.start = start
        self.currentTile = currentTile
        self.types = types
        self.level = level
        self.pokemonLevel = pokemonLevel
        self.currency = currency
        self.movement = movement
        self.routeMovement = routeMovement
        self.rideBonusUsed = rideBonusUsed
        self.bonusGymMovementReceived = bonusGymMovementReceived
        self.taxisRidden = taxisRidden
        self.team = team
        self.box = box
        self.pendingFromBox = pendingFromBox
        self.portrait_url = portrait_url
        self.queuedActions = queuedActions if queuedActions else []
        self.inventory = inventory if inventory else []
        self.catches = catches if catches else {}
        self.contestCatches = contestCatches if contestCatches else {}
        self.basicTasksCompleted = basicTasksCompleted
        self.intermediateTasksCompleted = intermediateTasksCompleted
        self.advancedTasksCompleted = advancedTasksCompleted
        self.badges = badges
        self.ratedBattleHistory = ratedBattleHistory
        self.duelHistory = duelHistory
        self.breakPromotion = breakPromotion
        self.surveyHistory = surveyHistory
        self.searchHistory = searchHistory
        self.surveyDiscoveries = surveyDiscoveries if surveyDiscoveries else {}
        self.lastInvestigatedTile = lastInvestigatedTile
        self.investigateCount = investigateCount
        self.challengeCount = challengeCount
        self.aceStanding = aceStanding
        self.streamerFollowing = streamerFollowing
        self.aceHotshotWins = aceHotshotWins
        self.aceNewStarCount = aceNewStarCount
        self.internTaskCount = internTaskCount
        self.stipend = stipend
        self.packsToOpen = packsToOpen
        self.plushies = plushies
        self.challenge = challenge
        self.gymHandicap = gymHandicap
        self.unratedWinloss = unratedWinloss
        self.duelReceiveWinloss = duelReceiveWinloss
        self.studyableTrainers = studyableTrainers
        self.recentlyStudied = recentlyStudied
        self.consumedItems = consumedItems
        self.profession2RewardReceived = profession2RewardReceived
        self.releaseCount = releaseCount
        self.exCardsBought = exCardsBought
        self.freeCrafts = freeCrafts
        self.freeExplores = freeExplores
        self.bankrupt = bankrupt
        self.fishingContestData = fishingContestData
        self.bugContestData = bugContestData
        self.excavatesSinceFossil = excavatesSinceFossil
        self.uniqueShopBuys = uniqueShopBuys
        self.limitedShopBuys = limitedShopBuys
        self.turnedInStarter = turnedInStarter
        self.previouslyDeclaredAce = previouslyDeclaredAce
        self.previouslyDeclaredHotshot = previouslyDeclaredHotshot
        self.execPerkUsed = execPerkUsed
        self.ubRewardUsed = ubRewardUsed
        self.citiesDueled = citiesDueled
        self.aceDiscounts = aceDiscounts

    @classmethod
    def fromCurrentPlayer(cls, currentPlayer: 'CurrentPlayer'):
        """Convert a CurrentPlayer to a BasePlayer in order to save it to
        file. This should only be done on turn end, when we are sure we want
        to commit all player actions.
        """
        return cls.fromJson(currentPlayer.toJson())
        
    @property
    def baseActions(self) -> int:
        actions = 2
        if GameState.load().getPokedexCount() >= 360:
            actions += 1
        if self.gymTrainerLevel >= 8 and any(action for action in self.queuedActions
                                             if action.actionType == CompletedChallengeAction
                                                and action.result == ResultReport.Loss):
            actions += 1
        return actions

    @property
    def baseProfessionActions(self) -> int:
        return 2

    @property
    def freeBugActionAvailable(self) -> bool:
        if not GameState.load().bugContestActive:
            return False
        for action in self.queuedActions:
            if action.actionType == ActionType.Catch and action.freeAction:
                return False
        return True

    @property
    def freeFossilActionAvailable(self) -> bool:
        if not GameState.load().fossilContestActive:
            return False
        for action in self.queuedActions:
            if action.actionType == ActionType.Excavate and action.freeAction:
                return False
        return True

    @property
    def freeRatedBattleAvailable(self) -> bool:
        if self.aceTrainerLevel < 3:
            return False
        ratedBattleActions = [action for action in self.queuedActions if action.actionType == ActionType.RatedBattle]
        if not ratedBattleActions:
            return False
        if any(action.bonus == True for action in ratedBattleActions):
            return False
        return True

    @property
    def freeBerryCraftAvailable(self) -> bool:
        if self.queuedActions:
            queuedActions = self.queuedActions
        else:
            queuedActions = BasePlayer.load(self.discordId).queuedActions
        if any(action.actionType == ActionType.CompletedChallenge for action in queuedActions):
            if self.gymTrainerLevel >= 3:
                if not any(action.actionType == ActionType.Craft and action.freeBerry for action in queuedActions):
                    return True
        return False

    @property
    def freeSearchAvailable(self) -> bool:
        if self.queuedActions:
            queuedActions = self.queuedActions
        else:
            queuedActions = BasePlayer.load(self.discordId).queuedActions
        if any(action.actionType == ActionType.Duel for action in queuedActions):
            if self.teamBreakLevel >= 5:
                if not any(action.actionType == ActionType.Search and action.duelFree for action in queuedActions):
                    return True
        return False

    @property
    def duelRefundsRemaining(self) -> int:
        if self.teamBreakLevel < 7:
            return 0
        baseRefunds = 3 if GameState.load().turn >= 18 else 1
        refundsUsed = len(self.citiesDueled)
        return baseRefunds - refundsUsed

    @property
    def duelRefundableNow(self) -> bool:
        if self.duelRefundsRemaining < 1:
            return False
        if self.currentTile.terrain != Terrain.City:
            return False
        if self.currentTile.getCoordsString() in self.citiesDueled:
            return False
        return True

    @property
    def actionsRemaining(self) -> int:
        actionsLeft = self.baseActions
        professionActionsLeft = self.baseProfessionActions
        for action in self.queuedActions:
            actionsLeft -= action.actionCost
            if professionActionsLeft > 0:
                professionActionsLeft -= action.professionActionCost
            else:
                actionsLeft -= action.professionActionCost
        gymBonusAction = 1 if self.gymTrainerLevel == 8 and any(action.actionType == ActionType.CompletedChallenge
                                                                and action.result == ResultReport.Loss
                                                                for action in self.queuedActions) \
            else 0
        return actionsLeft + professionActionsLeft + gymBonusAction

    @property
    def professionActionsRemaining(self) -> int:
        professionActionsLeft = self.baseProfessionActions
        for action in self.queuedActions:
            professionActionsLeft -= action.professionActionCost
        return professionActionsLeft

    @property
    def baseSummerActions(self) -> int:
        if GameState.load().summer:
            return 2
        return 0

    @property
    def summerActionsRemaining(self) -> int:
        if not GameState.load().summer:
            return 0
        if self.actionsRemaining >= 0:
            return self.baseSummerActions
        return self.baseSummerActions + self.actionsRemaining

    @property
    def allActionsRemaining(self) -> int:
        actions = self.actionsRemaining
        if GameState.load().summer:
            actions += self.baseSummerActions
        return actions

    def getBaseMovement(self, gameState: GameState) -> int:
        movement = 6
        if gameState.getPokedexCount() >= 40:
            movement += 1
        if self.getItem('bike'):
            movement += 1
        elif self.getItem('acro-bike'):
            movement += 1
        elif self.getItem('mach-bike'):
            movement += 2
        if self.explorerLevel >= 4:
            movement += 1
        return movement

    @property
    def baseRouteMovement(self) -> int:
        movement = 2
        if self.getItem('bike'):
            movement += 1
        elif self.getItem('acro-bike'):
            movement += 1
        elif self.getItem('mach-bike'):
            movement += 3
        return movement

    @property
    def taxiPrice(self) -> int:
        freeRides = 2
        if GameState.load().getPokedexCount() >= 320:
            freeRides += 1
        price = 0
        if self.taxisRidden >= freeRides:
            price = 600 * (self.taxisRidden - freeRides + 1)
        return price

    @property
    def rideBonusAvailable(self) -> bool:
        return self.ride and not self.rideBonusUsed

    @property
    def totalMovement(self) -> int:
        availableMovement = self.movement + self.routeMovement
        if self.rideBonusAvailable:
            availableMovement += 1
        return availableMovement

    def useMovement(self, movement: int):
        if movement > self.movement:
            raise MovementException(f"Player cannot use {movement} movement as "
                                    f"they only have {self.totalMovement} movement.")
        self.movement -= movement

    def useRideBonus(self):
        if self.rideBonusUsed:
            raise MovementException(f"Player has already used their Ride Pokemon bonus.")
        self.rideBonusUsed = True

    def useRouteMovement(self, routeMovement: int):
        if routeMovement > self.routeMovement:
            raise MovementException(f"Player cannot use {routeMovement} route movement as "
                                    f"they only have {self.routeMovement} route movement.")
        self.routeMovement -= routeMovement

    def useAnyMovement(self, totalMovement):
        if totalMovement > self.totalMovement:
            raise MovementException(f"Player cannot use {totalMovement} movement as "
                                    f"they only have {self.totalMovement} movement.")
        # If movement alone can cover it, do so.
        if self.movement >= totalMovement:
            self.movement -= totalMovement
            return
        totalMovement -= self.movement
        self.movement = 0
        # Try using the ride bonus.
        if self.rideBonusAvailable:
            totalMovement -= 1
            self.rideBonusUsed = True
        # Take the rest (which may be 0) out of route movement.
        self.routeMovement -= totalMovement

    @property
    def ride(self) -> bool:
        return any([p for p in self.team if p.ride])

    @property
    def fly(self) -> bool:
        return any([p for p in self.team if p.fly])

    @property
    def surf(self) -> bool:
        return any([p for p in self.team if p.surf])

    @property
    def battleParty(self) -> list[Pokemon]:
        return [p for p in self.team if p.registration == PkmnRegStatus.Battle]

    @property
    def openBattlePartySlots(self) -> int:
        return 6 - len([p for p in self.team + self.pendingFromBox
                        if p.registration == PkmnRegStatus.Battle])

    @property
    def utilityPokemon(self) -> Pokemon | None:
        for pokemon in self.team:
            if pokemon.registration == PkmnRegStatus.Utility:
                return pokemon
        return None

    @property
    def utilitySlotOpen(self) -> bool:
        return not any([p for p in self.team + self.pendingFromBox
                        if p.registration == PkmnRegStatus.Utility])

    @property
    def tradePokemon(self) -> list[Pokemon]:
        return [p for p in self.box if p.registration == PkmnRegStatus.Trade]

    @property
    def boxedPokemon(self) -> list[Pokemon]:
        return [p for p in self.box if p.registration != PkmnRegStatus.Trade]

    @property
    def ratedBattles(self) -> int:
        battles = len(self.ratedBattleHistory)
        # battles_this_turn = sum([1 for action in self.queuedActions
        #                          if isinstance(action, RatedBattleAction) and action.result != ResultReport.Unreported])
        return battles

    @property
    def ratedWins(self) -> int:
        wins = sum([1 for battle in self.ratedBattleHistory if battle.wasWon == True])
        return wins

    @property
    def ratedLosses(self) -> int:
        losses = sum([1 for battle in self.ratedBattleHistory if battle.wasWon == False])
        return losses

    @property
    def progressDuelWins(self) -> int:
        """Only includes duels the player initiated themselves"""
        wins = sum([1 for battle in self.duelHistory if battle.wasWon == True])
        return wins

    @property
    def totalDuelWins(self) -> int:
        """Includes all initiated duels and received duels"""
        wins = sum([1 for battle in self.duelHistory if battle.wasWon == True])
        wins += self.duelReceiveWinloss[ResultReport.Win]
        return wins

    @property
    def totalDuelLosses(self) -> int:
        """Includes all initiated duels and received duels"""
        wins = sum([1 for battle in self.duelHistory if battle.wasWon == False])
        wins += self.duelReceiveWinloss[ResultReport.Loss]
        return wins

    @property
    def totalWins(self) -> int:
        wins = self.totalDuelWins + self.ratedWins + self.unratedWinloss[ResultReport.Win]
        return wins

    @property
    def totalLosses(self) -> int:
        losses = self.totalDuelLosses + self.ratedLosses + self.unratedWinloss[ResultReport.Loss]
        return losses

    @property
    def exploreCount(self) -> int:
        return len(self.surveyHistory) + len(self.searchHistory)

    @property
    def labAssistantLevel(self) -> int:
        level = 1
        for tier in labBasicTasks2Level:
            if len(self.basicTasksCompleted) >= tier:
                level = labBasicTasks2Level[tier]
                break
        for tier in labIntermediateTasks2Level:
            if len(self.intermediateTasksCompleted) >= tier:
                if labIntermediateTasks2Level[tier] < level:
                    level = labIntermediateTasks2Level[tier]
                break
        for tier in labAdvancedTasks2Level:
            if len(self.advancedTasksCompleted) >= tier:
                if labAdvancedTasks2Level[tier] < level:
                    level = labAdvancedTasks2Level[tier]
                break
        if level > 4 and GameState.load().turn < 11:
            level = 4
        return level

    @property
    def gymTrainerLevel(self) -> int:
        level = len(self.badges) + 1
        if len(self.badges) == 4:
            level = 6
        if level > 5 and GameState.load().turn < 11:
            level = 5
        return level

    @property
    def aceTrainerLevel(self) -> int:
        level = 1
        battles = self.ratedBattles
        wins = self.ratedWins

        for tier in aceBattles2Level:
            if battles >= tier and aceBattles2Level[tier]:
                level = aceBattles2Level[tier]
                break
        for tier in aceWins2Level:
            if wins >= tier:
                if aceWins2Level[tier] < level:
                    level = aceWins2Level[tier]
                break
        if level > 4 and GameState.load().turn < 11:
            level = 4
        return level

    @property
    def explorerLevel(self) -> int:
        actions = self.exploreCount
        if self.start == Start.Inexperienced:
            actions -= 3

        level = 0
        for tier in exploreActions2Level:
            if actions >= tier:
                level = exploreActions2Level[tier]
                break
        return level

    @property
    def teamBreakLevel(self) -> int:
        wins = self.progressDuelWins
        if wins < 1:
            return 1
        if wins < 3:
            return 2
        level = 3
        if self.breakPromotion:
            level = self.breakPromotion.value
        if level > 4 and GameState.load().turn < 11:
            level = 4
        return level

    @property
    def stipendPayout(self) -> int:
        payout = 0
        if not self.stipend:
            gymLevel = self.gymTrainerLevel
            for tier in stipends:
                if gymLevel >= tier:
                    payout = stipends[tier]
                    break
            if self.aceTrainerLevel >= 4:
                payout = int(payout * 1.5)
        return payout

    def calculateDiscount(self, item: str, quantity: int) -> tuple[int, bool]:
        discount = 0
        aceDiscountUsed = False
        if item in ItemCatalog and ItemType.AceStarter in ItemCatalog[item].types and self.aceDiscounts > 0:
            discount = 50//quantity
            aceDiscountUsed = True
        if item in ['poke-ball', 't1-tm-disc', 't2-tm-disc'] and self.labAssistantLevel >= 7:
            discount = 100
        return discount, aceDiscountUsed

    def queueAction(self, action: PlayerAction):
        """Add a PlayerAction to the player's action queue."""
        self.queuedActions.append(action)

    def addPokemonLevel(self):
        """Increase the player's pokemon level and the levels of all their pokemon at the same time"""
        self.pokemonLevel += 1
        for pkmn in self.team:
            pkmn.updateMoves(pkmn.level, 1)
            pkmn.level += 1

    def getPokemon(self, pokemonId: str) -> Pokemon:
        for pkmn in (self.team + self.box + self.pendingFromBox):
            if pkmn.id == pokemonId:
                return pkmn
        raise PokemonNotFoundException(f"No Pokemon with this ID was found "
                                       f"on the team or in the box: {pokemonId}")

    # Retrieves this item from the Player's inventory.
    # If the Player doesn't have any, None is returned.
    def getItem(self, itemName: str) -> Item | None:
        for ownedItem in self.inventory:
            if ownedItem.name == itemName:
                return ownedItem
        return None

    # Retrieves a trading card from the Player's inventory.
    # If the Player doesn't have any, None is returned.
    # The provided ID is the ID of the card, the last segment of the
    # card info (after the | separator.)
    def getCard(self, cardId: str) -> Item | None:
        for ownedItem in self.inventory:
            if (ownedItem.name == "trading-card" and
                cardId == ownedItem.card.split(" | ")[1]):
                return ownedItem
        return None

    def addItem(self, item: Item):
        if item.quantity <= 0:
            raise NegativeNumberException("Tried to add a number 0 or less")

        if item.name == 'trading-card':
            for ownedItem in self.inventory:
                if ownedItem.card == item.card:
                    ownedItem.quantity += item.quantity
                    ownedItem.untradeableQuantity += item.untradeableQuantity
                    return
            self.inventory.append(item)
            return

        for ownedItem in self.inventory:
            if ownedItem.name == item.name:
                ownedItem.quantity += item.quantity
                ownedItem.untradeableQuantity += item.untradeableQuantity
                return
        item = Item.fromJson(item.toJson())
        self.inventory.append(item)

    def removeItem(self, item: Item):
        if item.quantity <= 0:
            raise NegativeNumberException("Tried to remove a number 0 or less")

        itemFound = False
        for ownedItem in self.inventory:
            if ownedItem.name == item.name and ownedItem.card == item.card:
                itemFound = True
                if ownedItem.quantity < item.quantity:
                    raise InsufficientItemException(f"Player only has {ownedItem.quantity} {item.displayName}, but needs {item.quantity}.")
                ownedItem.quantity -= item.quantity
                if ownedItem.quantity == 0:
                    self.inventory.remove(ownedItem)
                break
        if not itemFound:
            raise InsufficientItemException(f"Player does not have any {item.displayName}.")
        self.inventory = [item for item in self.inventory if item.quantity > 0]

    def generateTrainerCard(self) -> Embed:
        gameState = GameState.load()
        basePlayer = BasePlayer.load(self.discordId)
        if any(action.actionType == ActionType.UltraExpedition and not action.resolved
               for action in basePlayer.queuedActions):
            location = "The Ultra Jungle"
        else:
            location = self.currentTile.getDisplayString()
        specs = ", ".join([t.value for t in self.types])
        spec_string = f"Specializations: {specs}"
        if self.ride:
            movement_string = (f"Movement(Route): **{self.movement + self.routeMovement + (1 if self.rideBonusAvailable else 0)}**({self.routeMovement}) "
                               f"/ **{self.getBaseMovement(gameState) + self.baseRouteMovement + 1}**({self.baseRouteMovement}) (adjusted for ride pokemon)")
        else:
            movement_string = (f"Movement(Route): **{self.movement + self.routeMovement}**({self.routeMovement}) "
                               f"/ **{self.getBaseMovement(gameState) + self.baseRouteMovement}**({self.baseRouteMovement})")
        actions_string = (f"Actions(Professional): **{basePlayer.allActionsRemaining}**({basePlayer.professionActionsRemaining})"
                          f" / **{self.baseActions + self.baseProfessionActions + self.baseSummerActions}**({self.baseProfessionActions})")

        descriptionString = (f"Bond Level {self.pokemonLevel}\n"
                             f"{spec_string}\n\n"
                             f"{location} - Win/Loss: {self.totalWins}/{self.totalLosses}\n"
                             f"{movement_string}\n"
                             f"{actions_string}")

        # Create a string for listing Monet
        currency_string = ''
        for currency in self.currency:
            currency_string += f"{currency.value}: {self.currency[currency]}\n"

        # Create a string for listing badges earned
        badges_string = '\n'.join([str(b.value) for b in self.badges])

        # Create a string for profession info
        labLevel = self.labAssistantLevel
        labAssistant_string = f"Lab Assistant rank {labLevel} - {labTitle[labLevel]}"
        gymLevel = self.gymTrainerLevel
        gymTrainer_string = f"Gym Trainer rank {gymLevel} - {gymTitle[gymLevel]}"
        aceLevel = self.aceTrainerLevel
        aceTrainer_string = f"Ace Trainer rank {aceLevel} - {aceTitle[aceLevel]}"
        explorerLevel = self.explorerLevel
        explorer_string = f"Explorer rank {explorerLevel} - {explorerTitle[explorerLevel]}"
        breakLevel = self.teamBreakLevel
        teamBreak_string = f"Team Break rank {breakLevel} - {breakTitle[breakLevel]}"

        professions_dict = {explorer_string: explorerLevel,
                            teamBreak_string: breakLevel,
                            aceTrainer_string: aceLevel,
                            labAssistant_string: labLevel,
                            gymTrainer_string: gymLevel}
        professions_string = ''
        for level in reversed(range(10)):
            for profession in professions_dict:
                if professions_dict[profession] == level:
                    professions_string += profession + '\n'

        # Create the embed, which summarizes the trainer's status
        trainer_embed = Embed(
            title=f"{self.playerName} [Level {self.level}]",
            description=descriptionString,
            color=CardType.Trainer)
        if 6 <= gameState.turn <= 9:
            if self.fishingContestData:
                contest_string = f"Heaviest catch: {self.fishingContestData.heaviestWeight:.2f} kg"
            else:
                contest_string = "No catches yet!"
            trainer_embed.add_field(name='Fishing Contest', value=contest_string)
        if gameState.bugContestActive:
            if self.bugContestData:
                bug_contest_string = self.bugContestData.displayString()
            else:
                bug_contest_string = "No catches yet!"
            trainer_embed.add_field(name='Bug Catching Contest', value=bug_contest_string)
        trainer_embed.add_field(name='Currencies', value=currency_string+' ', inline=True)
        trainer_embed.add_field(name='Professions', value=professions_string+' ', inline=True)
        trainer_embed.add_field(name='Badges', value=badges_string+' ')

        if self.portrait_url:
            trainer_embed.set_thumbnail(self.portrait_url)

        return trainer_embed

    def generateBattleCard(self) -> Embed:
        location = self.currentTile.getDisplayString()
        showdown_string = f"Showdown: {self.showdownName}\n\n" if self.showdownName else ""

        descriptionString = (f"{showdown_string}"
                             f"Bond Level {self.pokemonLevel}\n"
                             f"{location} - Win/Loss: {self.totalWins}/{self.totalLosses}")

        # Create a string for listing available held items (including consumables iff they've been consumed)
        items = [item for item in self.inventory if ItemType.HeldItem in item.types and ItemType.Consumable not in item.types]
        consumedItems = list(self.consumedItems.values())
        for consumableList in consumedItems:
            for item in consumableList:
                items = addItem2List(items, item)
        items_string = '\n'.join([f"{item.quantity} {item.displayName}" for item in items])

        # Create a string for listing level caps (verbose iff the trainer has a handicap)
        baseLevelCap = badge_level_caps[len(self.badges) + 1]
        if not self.gymHandicap:
            levelCap_string = f"Level {baseLevelCap}"
        else:
            levelCap_string = '\n'.join([f"{badge_info[badge]['city']}: "
                                         f"{baseLevelCap + (self.gymHandicap[badge] 
                                                            if badge in self.gymHandicap else 0)}"
                                         for badge in Badge])

        # Create the embed, which summarizes the trainer's status
        trainer_embed = Embed(
            title=f"{self.playerName} [Level {self.level}]",
            description=descriptionString,
            color=CardType.Trainer)
        trainer_embed.add_field(name='Available Held Items', value=items_string+' ', inline=True)
        trainer_embed.add_field(name='Gym Level Cap', value=levelCap_string+' ', inline=True)

        if self.portrait_url:
            trainer_embed.set_thumbnail(self.portrait_url)

        return trainer_embed

    def generateProfessionCard(self) -> Embed:
        # Establish the current location, converting coordinates to names where possible
        location = self.currentTile.getCoordsString()
        if location in Cities:
            location = Cities[location]
        else:
            location = f"Tile {location}"

        # Calculate profession levels
        labLevel = self.labAssistantLevel
        gymLevel = self.gymTrainerLevel
        aceLevel = self.aceTrainerLevel
        explorerLevel = self.explorerLevel
        breakLevel = self.teamBreakLevel

        # Figure out professional titles and pick one at random
        lab = labTitle[labLevel]
        gym = gymTitle[gymLevel]
        ace = aceTitle[aceLevel]
        explorer = explorerTitle[explorerLevel]
        teambreak = breakTitle[breakLevel]
        title = choices([lab, gym, ace, explorer, teambreak], k=1,
                        weights=(labLevel, gymLevel, aceLevel, explorerLevel, breakLevel))[0]

        # Create string for Lab Assistant info
        basic = len(self.basicTasksCompleted)
        med = len(self.intermediateTasksCompleted)
        advanced = len(self.advancedTasksCompleted)
        if basic >= max(labBasicTasks2Level) or labLevel+1 not in labBasicTasks2Level.values():
            basics2nextRank = ''
        else:
            basics2nextRank = '/' + str([k for k, v in labBasicTasks2Level.items() if v == labLevel+1][0])
        if med >= max(labIntermediateTasks2Level) or labLevel+1 not in labIntermediateTasks2Level.values():
            meds2nextRank = ''
        else:
            meds2nextRank = '/' + str([k for k, v in labIntermediateTasks2Level.items() if v == labLevel+1][0])
        if advanced >= max(labAdvancedTasks2Level) or labLevel+1 not in labAdvancedTasks2Level.values():
            advanceds2nextRank = ''
        else:
            advanceds2nextRank = '/' + str([k for k, v in labAdvancedTasks2Level.items() if v == labLevel+1][0])
        tasks_completed = f"**[B]** {', '.join(self.basicTasksCompleted)}"
        if self.intermediateTasksCompleted:
            tasks_completed += f" **[I]** {', '.join(self.intermediateTasksCompleted)}"
        if self.advancedTasksCompleted:
            tasks_completed += f" **[A]** {', '.join(self.advancedTasksCompleted)}"
        labAssistant_string = (f"Rank {labLevel} - {lab}\n"
                               f"Basic tasks: {basic}{basics2nextRank}\n"
                               f"Intermediate tasks: {med}{meds2nextRank}\n"
                               f"Advanced tasks: {advanced}{advanceds2nextRank}\n"
                               f"Tasks: {tasks_completed}")

        # Create string for Gym Trainer info
        gymTrainer_string = (f"Rank {gymLevel} - {gym}\n" + f"Challenges: {self.challengeCount}\n"
                             + '\n'.join([str(b.value) for b in self.badges]))

        # Create string for Ace Trainer info
        battles = len(self.ratedBattleHistory)
        wins = self.ratedWins
        standing_str = f"\nAce Standing: {self.aceStanding}" if self.aceStanding else ''
        following_str = f"\nStream Following: {self.streamerFollowing}" if self.streamerFollowing else ''
        funding_str = f"\nLP per turn: {60*self.ratedWins + 20*self.aceNewStarCount}" if self.ratedWins else ''
        if battles >= max(aceBattles2Level) or aceLevel+1 not in aceBattles2Level.values():
            battles2nextRank = ''
        else:
            battles2nextRank = '/' + str([k for k, v in aceBattles2Level.items() if v == aceLevel+1][0])
        if wins >= max(aceWins2Level) or aceLevel+1 not in aceWins2Level.values():
            wins2nextRank = ''
        else:
            wins2nextRank = '/' + str([k for k, v in aceWins2Level.items() if v == aceLevel+1][0])
        aceTrainer_string = (f"Rank {aceLevel} - {ace}\n"
                             f"Battles fought: {battles}{battles2nextRank}\n"
                             f"Battles won: {wins}{wins2nextRank}"
                             f"{standing_str}{following_str}{funding_str}")

        # Create string for Explorer info
        if self.exploreCount >= max(exploreActions2Level):
            explorations2nextRank = ''
        else:
            if self.start == Start.Inexperienced:
                explorations2nextRank = '/' + str([k for k, v in exploreActions2Level.items() if v == explorerLevel+1][0]+3)
            else:
                explorations2nextRank = '/' + str([k for k, v in exploreActions2Level.items() if v == explorerLevel+1][0])
        explorer_string = (f"Rank {explorerLevel} - {explorer}\n"
                           f"Explorations: {self.exploreCount}{explorations2nextRank}\n"
                           f"Investigations: {self.investigateCount}")

        # Create string for Team Break info
        nextRank_string = "Complete"
        if breakLevel == 1:
            nextRank_string = "0/1 duel wins"
        elif breakLevel == 2:
            nextRank_string = f"{self.progressDuelWins}/3 duel wins"
        elif breakLevel == 3:
            nextRank_string = f"Execute Break Summon"
        elif breakLevel < 8:
            nextRank_string = f"{breakTitle[breakLevel+1]} Promotion Duel"
        teamBreak_string = (f"Rank {breakLevel} - {teambreak}\n"
                            f"Next Rank: {nextRank_string}\n"
                            f"Duel Record: {self.totalDuelWins}:{self.totalDuelLosses}")

        # Create the embed, which summarizes the trainer's status
        trainer_embed = Embed(
            title=f"{title} {self.playerName}",
            description=f"{location} - Win/Loss: {self.totalWins}/{self.totalLosses}",
            color=CardType.Profession)
        trainer_embed.add_field(name='Explorer', value=explorer_string+' ', inline=True)
        trainer_embed.add_field(name='Ace Trainer', value=aceTrainer_string+' ', inline=True)
        trainer_embed.add_field(name='Team Break', value=teamBreak_string+' ', inline=True)
        trainer_embed.add_field(name='Gym Trainer', value=gymTrainer_string+' ', inline=True)
        trainer_embed.add_field(name='Lab Assistant', value=labAssistant_string+' ', inline=True)

        if self.portrait_url:
            trainer_embed.set_thumbnail(self.portrait_url)

        return trainer_embed

    def generateTrainerSummary(self) -> Embed:
        gameState = GameState.load()
        basePlayer = BasePlayer.load(self.discordId)
        specs = ", ".join([t.value for t in self.types])
        spec_string = f"Specializations: {specs}"
        descriptionString = (f"Bond Level {self.pokemonLevel}\n"
                             f"{spec_string}\n"
                             f"Win/Loss: {self.totalWins}/{self.totalLosses}")

        # Create a string for listing Monet
        currency_string = ''
        for currency in self.currency:
            currency_string += f"{currency.value}: {self.currency[currency]}\n"

        # Create a string for listing badges earned
        badges_string = ', '.join([str(b.value).replace(' Badge','') for b in self.badges])
        badges_count = len(self.badges)

        # Create a string for listing plushies earned
        plushies = [item.displayName for item in self.inventory if ItemType.Plushie in item.types]
        plushies_string = ', '.join(plushies)
        plushie_count = len(plushies)

        # Create a string for profession info
        labLevel = self.labAssistantLevel
        labAssistant_string = f"Lab Assistant rank {labLevel} - {labTitle[labLevel]}"
        gymLevel = self.gymTrainerLevel
        gymTrainer_string = f"Gym Trainer rank {gymLevel} - {gymTitle[gymLevel]}"
        aceLevel = self.aceTrainerLevel
        aceTrainer_string = f"Ace Trainer rank {aceLevel} - {aceTitle[aceLevel]}"
        explorerLevel = self.explorerLevel
        explorer_string = f"Explorer rank {explorerLevel} - {explorerTitle[explorerLevel]}"
        breakLevel = self.teamBreakLevel
        teamBreak_string = f"Team Break rank {breakLevel} - {breakTitle[breakLevel]}"

        professions_dict = {explorer_string: explorerLevel,
                            teamBreak_string: breakLevel,
                            aceTrainer_string: aceLevel,
                            labAssistant_string: labLevel,
                            gymTrainer_string: gymLevel}
        professions_string = ''
        for level in reversed(range(10)):
            for profession in professions_dict:
                if professions_dict[profession] == level:
                    professions_string += profession + '\n'

        # Create the embed, which summarizes the trainer's status
        trainer_embed = Embed(
            title=f"{self.playerName} [Level {self.level}]",
            description=descriptionString,
            color=CardType.Trainer)
        trainer_embed.add_field(name='Currencies', value=currency_string+' ', inline=True)
        trainer_embed.add_field(name='Professions', value=professions_string+' ', inline=True)
        if len(self.badges) > 0:
            trainer_embed.add_field(name=f'Badges ({badges_count})', value=badges_string+' ', inline=False)
        if plushies_string:
            trainer_embed.add_field(name=f'Plushies ({plushie_count})', value=plushies_string+' ', inline=False)

        if self.portrait_url:
            trainer_embed.set_thumbnail(self.portrait_url)

        return trainer_embed

    def generateTournamentCard(self) -> Embed:
        specs = ", ".join([t.value for t in self.types])
        spec_string = f"Specializations: {specs}"
        descriptionString = (f"{spec_string}\n"
                             f"Win/Loss: {self.totalWins}/{self.totalLosses}")

        # Create a string for listing badges earned
        badges_string = ', '.join([str(b.value).replace(' Badge','') for b in self.badges])
        badges_count = len(self.badges)

        # Create a string for listing available held items (including consumables if they've been consumed)
        items = [item for item in self.inventory if ItemType.HeldItem in item.types and ItemType.Consumable not in item.types]
        consumedItems = list(self.consumedItems.values())
        for consumableList in consumedItems:
            for item in consumableList:
                items = addItem2List(items, item)
        items_string = ', '.join([f"{item.quantity} {item.displayName}" for item in items])

        # Create the embed, which summarizes the trainer's status
        trainer_embed = Embed(
            title=self.playerName,
            description=descriptionString,
            color=CardType.Battle)
        if badges_string:
            trainer_embed.add_field(name=f'Badges ({badges_count})', value=badges_string+' ', inline=False)
        if items_string:
            trainer_embed.add_field(name='Available Held Items', value=items_string+' ', inline=False)

        if self.portrait_url:
            trainer_embed.set_thumbnail(self.portrait_url)

        return trainer_embed

    def actionCount(self, actionTypes: list[ActionType], startIndex: int = 0, endIndex: int = None) -> int:
        return sum(1 for action in self.queuedActions[startIndex:endIndex] if action.actionType in actionTypes)

    def getActionByType(self, actionTypes: list[ActionType], instanceNumber: int = 0,
                        startIndex: int = 0, endIndex: int = None) -> PlayerAction | None:
        actions = [action for action in self.queuedActions[startIndex:endIndex] if action.actionType in actionTypes]
        if actions:
            return actions[instanceNumber]

    def getActionById(self, actionId: str) -> PlayerAction | None:
        actions = [action for action in self.queuedActions if action.actionId == actionId]
        if actions:
            return actions[0]

    def save(self):
        """Saves the Player object to file, and to the cache.

        This method will write the player to file, and store it in
        the PlayerCache.

        Storing the player in the caches happens first, so we can check to
        see if the player's cache entry is locked for manual editing. If it
        is, an exception will be raised.
        """
        BasePlayerCache[self.discordId] = self
        currentSelf = CurrentPlayer.fromBasePlayer(self)
        CurrentPlayerCache[self.discordId] = currentSelf
        self.writeToFile_doNotCall()

    def writeToFile_doNotCall(self):
        """Writes the Player object to file.
        
        If this method tries to write a current Player to file (e.g. a
        Player that came from Player.getCurrentPlayer()), it will raise an
        exception. The current player should never be written to file.

        Do not call this function unless you absolutely must. Prefer to call
        player.save().
        """
        selfCopy = BasePlayer.fromJson(self.toJson())
        filePath = Path("players") / self.discordId / f"{self.discordId}.json"
        with GetFileLock(filePath):
            if not os.path.isdir(Path("players")):
                os.mkdir(Path("players"))
            if not os.path.isdir(Path("players") / self.discordId):
                os.mkdir(Path("players") / self.discordId)
            with open(filePath, "w", encoding="utf-8") as f:
                json.dump(selfCopy.toJson(), f, indent=4)

    # Return the player state after all turn end updates are applied.
    def getTurnEndPlayer(self) -> 'BasePlayer':
        gamestate = GameState.load()
        # Create a deep copy of the player
        updatedPlayer = BasePlayer.fromJson(self.toJson())

        # Clear challenges from last turn. Unresolved gym challenges automatically become losses
        if updatedPlayer.challenge:
            if updatedPlayer.challenge.result == ResultReport.Unreported:
                updatedPlayer.challenge.result = ResultReport.Loss
                newAction = CompletedChallengeAction(badge=updatedPlayer.challenge.badge,
                                                     result=ResultReport.Loss,
                                                     turn=updatedPlayer.challenge.turn + 1)
                updatedPlayer.queuedActions.append(newAction)
            updatedPlayer.challenge = None

        # Challenge actions made this turn move to the challenge attribute
        challengeActions = [a for a in updatedPlayer.queuedActions if a.actionType == ActionType.Challenge]
        if challengeActions:
            updatedPlayer.challenge = challengeActions[0]

        # Push through action queue:
        for action in self.queuedActions:
            action.updatePlayer(updatedPlayer)
        # Add queued actions to action history
        updatedPlayer.appendActionQueueToHistory()
        # Empty the queued actions
        updatedPlayer.queuedActions = []

        # Turn-end level:
        if gamestate.turn % 2 == 1:
            updatedPlayer.level += 1
        else:
            updatedPlayer.addPokemonLevel()

        # Whirlpool teleport
        if 5 <= gamestate.turn <= 9 and updatedPlayer.currentTile.getCoordsString() == '13,7':
            updatedPlayer.currentTile = Tile.fromCoords('6,9')
        elif 5 <= gamestate.turn <= 9 and updatedPlayer.currentTile.getCoordsString() == '6,9':
            updatedPlayer.currentTile = Tile.fromCoords('13,7')

        # Update 4-turn battle history and study history
        if gamestate.turn - 4 in updatedPlayer.studyableTrainers.keys():
            del updatedPlayer.studyableTrainers[gamestate.turn - 4]
        if gamestate.turn - 4 in updatedPlayer.recentlyStudied.keys():
            del updatedPlayer.recentlyStudied[gamestate.turn - 4]

        # Update 2-turn consumable item history
        if gamestate.turn - 2 in updatedPlayer.consumedItems.keys():
            del updatedPlayer.consumedItems[gamestate.turn - 2]

        # Remove expired Ace discounts
        if 0 > updatedPlayer.aceDiscounts or updatedPlayer.aceDiscounts > 2:
            raise ValueError(f"{updatedPlayer.playerName} ({updatedPlayer.discordName}) has an invalid number "
                             f"of ace discounts at turn end: {updatedPlayer.aceDiscounts}.")
        if (updatedPlayer.aceDiscounts <= 1
                and not any(action.actionType == ActionType.RatedBattle and action.result == ResultReport.Win
                            for action in self.queuedActions)):
            updatedPlayer.aceDiscounts = 0
        elif updatedPlayer.aceDiscounts == 2:
            updatedPlayer.aceDiscounts = 1

        # Convert fragments to heart scales
        if gamestate.turn == 14:
            fragmentCount = sum(item.quantity for item in updatedPlayer.inventory if 'fragment' in item.name)
            updatedPlayer.inventory = [item for item in updatedPlayer.inventory if 'fragment' not in item.name]
            heartScaleCount = fragmentCount//3
            if heartScaleCount:
                heartScaleObj = Item(name='heart-scale', quantity=heartScaleCount)
                updatedPlayer.addItem(heartScaleObj)

        # Add turns to Pokemon on the team
        pkmnList = updatedPlayer.team[:]
        for pkmn in pkmnList:
            pkmn.turnsInParty += 1

        # Add pending Pokemon from the box to the team
        for pkmn in updatedPlayer.pendingFromBox:
            updatedPlayer.team.append(pkmn)
        updatedPlayer.pendingFromBox = []

        # Clear the player's unused free craft actions
        updatedPlayer.freeCrafts = 0

        # Clear the player's dueled-in cities
        updatedPlayer.citiesDueled = []

        # Add any start-of-turn free explore actions.
        updatedPlayer.freeExplores = 0
        if updatedPlayer.explorerLevel >= 5:
            updatedPlayer.freeExplores = 1

        # Subtract box fees
        boxFees = 500 * len(updatedPlayer.boxedPokemon)
        if updatedPlayer.currency[Currency.LeaguePoints] - boxFees < 0:
            updatedPlayer.bankrupt = True
        else:
            updatedPlayer.currency[Currency.LeaguePoints] -= boxFees
            updatedPlayer.bankrupt = False

        # Finally, return this player.
        return updatedPlayer

    def writeBackupToFile(self):
        """Writes the Player object to a backup file, labeled with the current
        turn.
        
        If this method tries to write a current Player to file (e.g. a
        Player that came from Player.getCurrentPlayer()), it will raise an
        exception. The current player should never be written to file.
        """
        gamestate = GameState.load()
        filePath = Path("players") / self.discordId / f"{self.discordId}_turn{gamestate.turn}_end.json"
        with GetFileLock(filePath):
            if not os.path.isdir(Path("players")):
                os.mkdir(Path("players"))
            if not os.path.isdir(Path("players") / self.discordId):
                os.mkdir(Path("players") / self.discordId)
            if os.path.isfile(filePath):
                print(f"Did not back up {self.playerName} ({self.discordName}, {self.discordId}) as it would "
                      f"overwrite the already existing backup.")
                return
            with open(filePath, "w", encoding="utf-8") as f:
                json.dump(self.toJson(), f, indent=4)

    def appendActionQueueToHistory(self):
        filePath = Path("players") / self.discordId / f"{self.discordId}_actionhistory.json"
        actionHistory = []
        # Read the existing action history, if there is one.
        with GetFileLock(filePath):
            if not os.path.isdir(Path("players")):
                os.mkdir(Path("players"))
            if not os.path.isdir(Path("players") / self.discordId):
                os.mkdir(Path("players") / self.discordId)
            if os.path.isfile(filePath):
                with open(filePath, "r", encoding="utf-8") as f:
                    actionHistory = json.load(f)
            # Append the player's action queue to their action history. But first make sure it's not already there
            jsonedActions = [a.toJson() for a in self.queuedActions]
            if all([action in actionHistory for action in jsonedActions]):
                # raise MultipleSaveException(f"{self.playerName} ({self.discordName} | {self.discordId})'s "
                #                             f"queued actions were already in their action history file.")
                print(f"{self.playerName} ({self.discordName} | {self.discordId})'s queued actions were "
                      f"already in their action history file and so their actions have not been backed up again.")
            else:
                actionHistory += jsonedActions
            # Write it back out to file.
            with open(filePath, "w", encoding="utf-8") as f:
                json.dump(actionHistory, f, indent=4)

    def readActionHistory(self, raw: bool = False) -> list[PlayerAction]:
        filePath = Path("players") / self.discordId / f"{self.discordId}_actionhistory.json"
        with GetFileLock(filePath):
            if not os.path.isdir(Path("players")):
                os.mkdir(Path("players"))
            if not os.path.isdir(Path("players") / self.discordId):
                os.mkdir(Path("players") / self.discordId)
            if os.path.isfile(filePath):
                with open(filePath, "r", encoding="utf-8") as f:
                    actionHistoryJson = json.load(f)
                if raw:
                    return actionHistoryJson
                actionHistory = [PlayerAction.fromJson(a) for a in actionHistoryJson]
                return actionHistory

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["discordId"] = self.discordId
        jsonObj["discordName"] = self.discordName
        jsonObj["playerName"] = self.playerName
        jsonObj["showdownName"] = self.showdownName
        jsonObj["start"] = self.start.value
        jsonObj["currentTile"] = self.currentTile.getCoordsString()
        jsonObj["types"] = [t.value for t in self.types]
        jsonObj["level"] = self.level
        jsonObj["pokemonLevel"] = self.pokemonLevel
        jsonObj["movement"] = self.movement
        jsonObj["routeMovement"] = self.routeMovement
        jsonObj["rideBonusUsed"] = self.rideBonusUsed
        jsonObj["bonusGymMovementReceived"] = self.bonusGymMovementReceived
        jsonObj["taxisRidden"] = self.taxisRidden
        jsonObj["currency"] = {k.value: v for k, v in self.currency.items()}
        jsonObj["team"] = [pkmn.toJson() for pkmn in self.team]
        jsonObj["box"] = [] if not self.box else [pkmn.toJson() for pkmn in self.box]
        jsonObj["pendingFromBox"] = [] if not self.pendingFromBox else [pkmn.toJson() for pkmn in self.pendingFromBox]
        if self.portrait_url:
            jsonObj["portraitURL"] = self.portrait_url
        jsonObj["queuedActions"] = [a.toJson() for a in self.queuedActions]
        jsonObj["inventory"] = [i.toJson() for i in self.inventory]
        jsonObj["catches"] = {p: {t.value: n for t, n in c.items()} for p, c in self.catches.items()}
        jsonObj["contestCatches"] = {p: {t.value: n for t, n in c.items()} for p, c in self.contestCatches.items()}
        jsonObj["basicTasksCompleted"] = self.basicTasksCompleted.copy()
        jsonObj["intermediateTasksCompleted"] = self.intermediateTasksCompleted.copy()
        jsonObj["advancedTasksCompleted"] = self.advancedTasksCompleted.copy()
        jsonObj["badges"] = [b.value for b in self.badges]
        jsonObj["ratedBattleHistory"] = [battle.toJson() for battle in self.ratedBattleHistory]
        jsonObj["duelHistory"] = [duel.toJson() for duel in self.duelHistory]
        jsonObj["breakPromotion"] = None if not self.breakPromotion else self.breakPromotion.value
        if self.surveyHistory:
            jsonObj["surveyHistory"] = [h for h in self.surveyHistory]
        if self.searchHistory:
            jsonObj["searchHistory"] = [h for h in self.searchHistory]
        if self.surveyDiscoveries:
            jsonObj["surveyDiscoveries"] = {p: [t.value for t in l] for p, l in self.surveyDiscoveries.items()}
        if self.lastInvestigatedTile:
            jsonObj["lastInvestigatedTile"] = self.lastInvestigatedTile.getCoordsString()
        jsonObj["investigateCount"] = self.investigateCount
        jsonObj["challengeCount"] = self.challengeCount
        if self.aceStanding:
            jsonObj["aceStanding"] = self.aceStanding
        if self.streamerFollowing:
            jsonObj["streamerFollowing"] = self.streamerFollowing
        if self.aceHotshotWins:
            jsonObj["aceHotshotWins"] = self.aceHotshotWins
        if self.aceNewStarCount:
            jsonObj["aceNewStarCount"] = self.aceNewStarCount
        if self.internTaskCount:
            jsonObj["internTaskCount"] = self.internTaskCount
        if self.stipend:
            jsonObj["stipend"] = self.stipend
        if self.packsToOpen:
            jsonObj["packsToOpen"] = self.packsToOpen
        if self.plushies:
            jsonObj["plushies"] = [p.value for p in self.plushies]
        if self.challenge:
            jsonObj["challenge"] = self.challenge.toJson()
        if self.gymHandicap:
            jsonObj["gymHandicap"] = {k.value: v for k, v in self.gymHandicap.items()}
        jsonObj["unratedWinloss"] = {k.name: v for k, v in self.unratedWinloss.items()}
        jsonObj["duelReceiveWinloss"] = {k.name: v for k, v in self.duelReceiveWinloss.items()}
        if self.studyableTrainers:
            jsonObj["studyableTrainers"] = self.studyableTrainers.copy()
        if self.recentlyStudied:
            jsonObj["recentlyStudied"] = self.recentlyStudied.copy()
        if self.consumedItems:
            jsonObj["consumedItems"] = {t: [i.toJson() for i in il] for t, il in self.consumedItems.items()}
        if self.profession2RewardReceived:
            jsonObj["profession2RewardReceived"] = self.profession2RewardReceived
        jsonObj["releaseCount"] = self.releaseCount
        if self.exCardsBought:
            jsonObj["exCardsBought"] = self.exCardsBought
        if self.freeCrafts:
            jsonObj["freeCrafts"] = self.freeCrafts
        if self.freeExplores:
            jsonObj["freeExplores"] = self.freeExplores
        if self.bankrupt:
            jsonObj["bankrupt"] = self.bankrupt
        if self.fishingContestData:
            jsonObj["fishingContestData"] = self.fishingContestData.toJson()
        if self.bugContestData:
            jsonObj["bugContestData"] = self.bugContestData.toJson()
        if self.excavatesSinceFossil:
            jsonObj["excavatesSinceFossil"] = self.excavatesSinceFossil
        if self.uniqueShopBuys:
            jsonObj["uniqueShopBuys"] = {shop.value: [i for i in items] for shop, items in self.uniqueShopBuys.items()}
        if self.limitedShopBuys:
            jsonObj["limitedShopBuys"] = {shop.value: items.copy() for shop, items in self.limitedShopBuys.items()}
        if self.turnedInStarter:
            jsonObj["turnedInStarter"] = self.turnedInStarter
        if self.previouslyDeclaredAce:
            jsonObj["previouslyDeclaredAce"] = self.previouslyDeclaredAce
        if self.previouslyDeclaredHotshot:
            jsonObj["previouslyDeclaredHotshot"] = self.previouslyDeclaredHotshot
        if self.execPerkUsed:
            jsonObj["execPerkUsed"] = self.execPerkUsed
        if self.ubRewardUsed:
            jsonObj["ubRewardUsed"] = self.ubRewardUsed
        if self.citiesDueled:
            jsonObj["citiesDueled"] = self.citiesDueled
        if self.aceDiscounts:
            jsonObj["aceDiscounts"] = self.aceDiscounts
        return jsonObj
        
    @classmethod
    def load(cls, userid: str, regenerate: bool = False) -> 'BasePlayer':
        """Loads the BasePlayer object.
        
        If the Player object cannot be found in the cache, it will be read
        from file, and then inserted into the cache.

        Args:
          userid (str): The Discord ID of the user to load.
          regenerate (bool): If true, the cache will be bypassed, and
            the current player will be regenerated from actions.
        """
        if not regenerate:
            cachedPlayer = BasePlayerCache[userid]
            if cachedPlayer:
                # Copy the player, to avoid accidentally modifying
                # the cached object.
                return BasePlayer.fromJson(cachedPlayer.toJson())
        basePlayer = cls.readFromFile_doNotCall(userid)
        BasePlayerCache[userid] = basePlayer
        # Copy here as well, to be on the safe side.
        return BasePlayer.fromJson(basePlayer.toJson())
    
    @classmethod
    def readFromFile_doNotCall(cls, userid: str) -> 'BasePlayer':
        """Reads the base Player object from its file in the Players directory.
        
        Do not call this function unless you absolutely must. Prefer to call
        Player.load().
        """
        filePath = Path("players") / userid / f"{userid}.json"
        with GetFileLock(filePath):
            if not os.path.isdir(Path("players")):
                raise PlayerNotFoundException("Directory 'players' does not exist.")
            if not os.path.isdir(Path("players") / userid):
                raise PlayerNotFoundException(f"User {userid} not found in 'players' directory.")
            with open(filePath, "r", encoding="utf-8") as f:
                jsonObj = json.load(f)
        return cls.fromJson(jsonObj)

    @classmethod
    def fromJson(cls, jsonObj: dict) -> BasePlayer:
        discordId = jsonObj["discordId"]
        discordName = jsonObj["discordName"]
        playerName = jsonObj["playerName"]
        showdownName = jsonObj.get("showdownName", "")
        start = Start(jsonObj["start"])
        currentTile = Tile.fromCoords(jsonObj["currentTile"])
        types = [EnergyType(t) for t in jsonObj["types"]]
        level = jsonObj["level"]
        pokemonLevel = 5
        if "pokemonLevel" in jsonObj:
            pokemonLevel = jsonObj["pokemonLevel"]
        movement = jsonObj["movement"]
        routeMovement = jsonObj["routeMovement"]
        rideBonusUsed = jsonObj["rideBonusUsed"]
        bonusGymMovementReceived = jsonObj.get("bonusGymMovementReceived", False)
        taxisRidden = jsonObj["taxisRidden"] if 'taxisRidden' in jsonObj else 0
        currency = {Currency(k): v for k, v in jsonObj["currency"].items()}
        team = [Pokemon.fromJson(pkmn) for pkmn in jsonObj["team"]]
        box = [Pokemon.fromJson(pkmn) for pkmn in jsonObj["box"]]
        pendingFromBox = [Pokemon.fromJson(pkmn) for pkmn in jsonObj["pendingFromBox"]]
        portrait_url = ''
        if 'portraitURL' in jsonObj:
            portrait_url = jsonObj["portraitURL"]
        queuedActions = [PlayerAction.fromJson(a) for a in jsonObj["queuedActions"]]
        inventory = [Item.fromJson(i) for i in jsonObj["inventory"]]
        catches = {}
        if "catches" in jsonObj:
            catches = {p: {Terrain(t): n for t, n in c.items()} for p, c in jsonObj["catches"].items()}
        contestCatches = {}
        if "contestCatches" in jsonObj:
            contestCatches = {p: {Terrain(t): n for t, n in c.items()} for p, c in jsonObj["contestCatches"].items()}
        basicTasksCompleted = jsonObj["basicTasksCompleted"]
        intermediateTasksCompleted = jsonObj["intermediateTasksCompleted"]
        advancedTasksCompleted = jsonObj["advancedTasksCompleted"]
        badges = [Badge(b) for b in jsonObj["badges"]]
        ratedBattleHistory = [BattleResult.fromJson(battle) for battle in jsonObj["ratedBattleHistory"]]
        duelHistory = [BattleResult.fromJson(duel) for duel in jsonObj["duelHistory"]]
        breakPromotion = None if not jsonObj["breakPromotion"] else BreakPromotionReq(jsonObj["breakPromotion"])
        surveyHistory = []
        if 'surveyHistory' in jsonObj:
            surveyHistory = jsonObj["surveyHistory"]
        searchHistory = []
        if 'searchHistory' in jsonObj:
            searchHistory = jsonObj["searchHistory"]
        surveyDiscoveries = {}
        if 'surveyDiscoveries' in jsonObj:
            surveyDiscoveries = {p: [Terrain(t) for t in l] for p, l in jsonObj["surveyDiscoveries"].items()}
        lastInvestigatedTile = None
        if 'lastInvestigatedTile' in jsonObj:
            lastInvestigatedTile = Tile.fromCoords(jsonObj["lastInvestigatedTile"])
        investigateCount = 0
        if "investigateCount" in jsonObj:
            investigateCount = jsonObj["investigateCount"]
        challengeCount = 0
        if "challengeCount" in jsonObj:
            challengeCount = jsonObj["challengeCount"]
        aceStanding = 0
        if 'aceStanding' in jsonObj:
            aceStanding = jsonObj["aceStanding"]
        streamerFollowing = 0
        if 'streamerFollowing' in jsonObj:
            streamerFollowing = jsonObj["streamerFollowing"]
        aceHotshotWins = 0
        if 'aceHotshotWins' in jsonObj:
            aceHotshotWins = jsonObj["aceHotshotWins"]
        aceNewStarCount = 0
        if 'aceNewStarCount' in jsonObj:
            aceNewStarCount = jsonObj["aceNewStarCount"]
        internTaskCount = 0
        if 'internTaskCount' in jsonObj:
            internTaskCount = jsonObj["internTaskCount"]
        stipend = False
        if 'stipend' in jsonObj:
            stipend = jsonObj["stipend"]
        packsToOpen = 0
        if 'packsToOpen' in jsonObj:
            inventory.append(Item(name='booster-pack', quantity=jsonObj["packsToOpen"]))
        plushies = []
        if 'plushies' in jsonObj:
            plushies = [Plushie(p) for p in jsonObj["plushies"]]
        challenge = None
        if 'challenge' in jsonObj:
            challenge = ChallengeAction.fromJson(jsonObj["challenge"])
        gymHandicap = None
        if 'gymHandicap' in jsonObj:
            gymHandicap = {Badge(k): v for k, v in jsonObj["gymHandicap"].items()}
        unratedWinloss = {}
        if "unratedWinloss" in jsonObj:
            unratedWinloss = {ResultReport[k]: v for k, v in jsonObj["unratedWinloss"].items()}
        duelReceiveWinloss = {}
        if "duelReceiveWinloss" in jsonObj:
            duelReceiveWinloss = {ResultReport[k]: v for k, v in jsonObj["duelReceiveWinloss"].items()}
        studyableTrainers = None
        if 'studyableTrainers' in jsonObj:
            studyableTrainers = {int(k): v for k, v in jsonObj["studyableTrainers"].items()}
        recentlyStudied = None
        if 'recentlyStudied' in jsonObj:
            recentlyStudied = {int(k): v for k, v in jsonObj["recentlyStudied"].items()}
        consumedItems = None
        if 'consumedItems' in jsonObj:
            consumedItems = {int(k): [Item.fromJson(v) for v in vl] for k, vl in jsonObj["consumedItems"].items()}
        profession2RewardReceived = False
        if 'profession2RewardReceived' in jsonObj:
            profession2RewardReceived = jsonObj["profession2RewardReceived"]
        releaseCount = 0
        if 'releaseCount' in jsonObj:
            releaseCount = jsonObj["releaseCount"]
        exCardsBought = 0
        if 'exCardsBought' in jsonObj:
            exCardsBought = jsonObj["exCardsBought"]
        freeCrafts = 0
        if 'freeCrafts' in jsonObj:
            freeCrafts = jsonObj["freeCrafts"]
        freeExplores = 0
        if 'freeExplores' in jsonObj:
            freeExplores = jsonObj["freeExplores"]
        bankrupt = False
        if 'bankrupt' in jsonObj:
            bankrupt = jsonObj["bankrupt"]
        fishingContestData = None
        if 'fishingContestData' in jsonObj:
            fishingContestData = FishingContestData.fromJson(jsonObj["fishingContestData"])
        bugContestData = None
        if 'bugContestData' in jsonObj:
            bugContestData = BugContestData.fromJson(jsonObj["bugContestData"])
        excavatesSinceFossil = jsonObj.get("excavatesSinceFossil", 0)
        uniqueShopBuys = {}
        if 'uniqueShopBuys' in jsonObj:
            uniqueShopBuys = {Shop(shop): items for shop, items in jsonObj["uniqueShopBuys"].items()}
        limitedShopBuys = {}
        if 'limitedShopBuys' in jsonObj:
            limitedShopBuys = {Shop(shop): items for shop, items in jsonObj["limitedShopBuys"].items()}
        turnedInStarter = jsonObj.get('turnedInStarter', False)
        #if 'previouslyDeclaredAce' in jsonObj:
        previouslyDeclaredAce = jsonObj.get("previouslyDeclaredAce", 0)
        previouslyDeclaredHotshot = jsonObj.get("previouslyDeclaredHotshot", 0)
        execPerkUsed = jsonObj.get("execPerkUsed", False)
        ubRewardUsed = jsonObj.get("ubRewardUsed", False)
        citiesDueled = jsonObj.get("citiesDueled", [])
        aceDiscounts = jsonObj.get("aceDiscounts", 0)
        return cls(discordId=discordId,
                   discordName=discordName,
                   playerName=playerName,
                   showdownName=showdownName,
                   start=start,
                   currentTile=currentTile,
                   types=types,
                   level=level,
                   pokemonLevel=pokemonLevel,
                   currency=currency,
                   movement=movement,
                   routeMovement=routeMovement,
                   rideBonusUsed=rideBonusUsed,
                   bonusGymMovementReceived=bonusGymMovementReceived,
                   taxisRidden=taxisRidden,
                   team=team,
                   box=box,
                   pendingFromBox=pendingFromBox,
                   portrait_url=portrait_url,
                   queuedActions=queuedActions,
                   inventory=inventory,
                   catches=catches,
                   contestCatches=contestCatches,
                   basicTasksCompleted=basicTasksCompleted,
                   intermediateTasksCompleted=intermediateTasksCompleted,
                   advancedTasksCompleted=advancedTasksCompleted,
                   badges=badges,
                   ratedBattleHistory=ratedBattleHistory,
                   duelHistory=duelHistory,
                   breakPromotion=breakPromotion,
                   surveyHistory=surveyHistory,
                   searchHistory=searchHistory,
                   surveyDiscoveries=surveyDiscoveries,
                   lastInvestigatedTile=lastInvestigatedTile,
                   investigateCount=investigateCount,
                   challengeCount=challengeCount,
                   aceStanding=aceStanding,
                   streamerFollowing=streamerFollowing,
                   aceHotshotWins=aceHotshotWins,
                   aceNewStarCount=aceNewStarCount,
                   internTaskCount=internTaskCount,
                   stipend=stipend,
                   packsToOpen=packsToOpen,
                   plushies=plushies,
                   challenge=challenge,
                   gymHandicap=gymHandicap,
                   unratedWinloss=unratedWinloss,
                   duelReceiveWinloss=duelReceiveWinloss,
                   studyableTrainers=studyableTrainers,
                   recentlyStudied=recentlyStudied,
                   consumedItems=consumedItems,
                   profession2RewardReceived=profession2RewardReceived,
                   releaseCount=releaseCount,
                   exCardsBought=exCardsBought,
                   freeCrafts=freeCrafts,
                   freeExplores=freeExplores,
                   bankrupt=bankrupt,
                   fishingContestData=fishingContestData,
                   bugContestData=bugContestData,
                   excavatesSinceFossil=excavatesSinceFossil,
                   uniqueShopBuys=uniqueShopBuys,
                   limitedShopBuys=limitedShopBuys,
                   turnedInStarter=turnedInStarter,
                   previouslyDeclaredAce=previouslyDeclaredAce,
                   previouslyDeclaredHotshot=previouslyDeclaredHotshot,
                   execPerkUsed=execPerkUsed,
                   ubRewardUsed=ubRewardUsed,
                   citiesDueled=citiesDueled,
                   aceDiscounts=aceDiscounts)


class CurrentPlayer(BasePlayer):
    """The CurrentPlayer class acts as a projection of the current state
    of a BasePlayer object, with all actions applied. It cannot be saved
    or have actions queued onto it.
    """
    @classmethod
    def load(cls, discordId: str) -> 'CurrentPlayer':
        """Obtain the CurrentPlayer based on the Discord ID.
        
        This function will attempt to find the player in the cache. If it
        can't, it will be regenerated from the corresponding BasePlayer.
        """
        cachedPlayer = CurrentPlayerCache[discordId]
        if cachedPlayer:
            # Copy the player so we don't modify the contents of the cache.
            return cls.fromJson(cachedPlayer.toJson())
        # The current player is not in the cache. Obtain the base player
        # and generate the current player from that.
        basePlayer = BasePlayer.load(discordId)
        return CurrentPlayer.fromBasePlayer(basePlayer)

    @classmethod
    def fromBasePlayer(cls, basePlayer: BasePlayer) -> 'CurrentPlayer':
        """Generate from the BasePlayer, bypassing the cache."""
        # Deep copy the base player object.
        currentPlayer = cls.fromJson(basePlayer.toJson())
        # Apply all actions.
        for action in currentPlayer.queuedActions:
            action.updatePlayer(currentPlayer)
        currentPlayer.queuedActions = []
        return currentPlayer
    
    def queueAction(self, _):
        raise CurrentPlayerException("Attempted to queue an action on the current player.")

    def save(self):
        raise CurrentPlayerException("Attempted to write the current player.")
    
    def writeToFile_doNotCall(self):
        raise CurrentPlayerException("Attempted to write the current player.")

    def appendActionHistoryToFile(self):
        raise CurrentPlayerException("Attempted to write the current player.")
    
    def writeBackupToFile(self):
        raise CurrentPlayerException("Attempted to write the current player.")


################
# Player Cache #
################


BasePlayerCache = LockableCache[BasePlayer]()
CurrentPlayerCache = LockableCache[CurrentPlayer]()
