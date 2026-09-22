from interactions import Embed
import json
import os
from pathlib import Path
from coreclasses.Item import Item, InsufficientItemException, NegativeNumberException
from coreclasses.Pokemon import Pokemon
from coreclasses.Action import PlayerAction, RatedBattleAction, ChallengeAction
from coreclasses.Battle import BattleResult
from coreclasses.GameState import GameState
from coreclasses.Tile import Tile
from enums.items import Badge, Plushie
from enums.player import Start, Profession, BreakPromotionReq, Currency
from enums.pokemon import EnergyType
from utils.cache import LockableCache
from utils.locks import GetFileLock, GetStateLock
from utils.message_utils import CardType
from utils.state_io import read_state_json
from info.professions import *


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


class BasePlayer:
    def __init__(self,
                 discordId: str,
                 discordName: str,
                 playerName: str,
                 start: Start,
                 currentTile: Tile,
                 types: list[EnergyType],
                 level: int = 5,
                 pokemonLevel: int = 5,
                 movement: int = 6,
                 routeMovement: int = 2,
                 rideBonusUsed: bool = False,
                 currency = None,
                 team: list[Pokemon] = None,
                 box: list[Pokemon] = None,
                 pendingFromBox: list[Pokemon] = None,
                 portrait_url: str = "",
                 queuedActions: list[PlayerAction] = None,
                 inventory: list[Item] = None,
                 basicTasksCompleted: list[str] = None,
                 intermediateTasksCompleted: list[str] = None,
                 advancedTasksCompleted: list[str] = None,
                 badges: list[Badge] = None,
                 ratedBattleHistory: list[BattleResult] = None,
                 duelHistory: list[BattleResult] = None,
                 breakPromotion: BreakPromotionReq = None,
                 exploreCount: int = 0,
                 aceStanding: int = 0,
                 streamerFollowing: int = 0,
                 aceHotshotWins: int = 0,
                 aceNewStarCount: int = 0,
                 stipend: bool = False,
                 packsToOpen: int = 0,
                 plushies: list[Plushie] = None,
                 challenge: ChallengeAction = None,
                 gymHandicap: dict[Badge, int] = None
                 ):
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
            gymHandicap = []
        self.discordId = discordId
        self.discordName = discordName
        self.playerName = playerName
        self.start = start
        self.currentTile = currentTile
        self.types = types
        self.level = level
        self.pokemonLevel = pokemonLevel
        self.currency = currency
        self.movement = movement
        self.routeMovement = routeMovement
        self.rideBonusUsed = rideBonusUsed
        self.team = team
        self.box = box
        self.pendingFromBox = pendingFromBox
        self.portrait_url = portrait_url
        self.queuedActions = queuedActions if queuedActions else []
        self.inventory = inventory if inventory else []
        self.basicTasksCompleted = basicTasksCompleted
        self.intermediateTasksCompleted = intermediateTasksCompleted
        self.advancedTasksCompleted = advancedTasksCompleted
        self.badges = badges
        self.ratedBattleHistory = ratedBattleHistory
        self.duelHistory = duelHistory
        self.breakPromotion = breakPromotion
        self.exploreCount = exploreCount
        self.aceStanding = aceStanding
        self.streamerFollowing = streamerFollowing
        self.aceHotshotWins = aceHotshotWins
        self.aceNewStarCount = aceNewStarCount
        self.stipend = stipend
        self.packsToOpen = packsToOpen
        self.plushies = plushies
        self.challenge = challenge
        self.gymHandicap = gymHandicap

    @classmethod
    def fromCurrentPlayer(cls, currentPlayer: 'CurrentPlayer'):
        """Convert a CurrentPlayer to a BasePlayer in order to save it to
        file. This should only be done on turn end, when we are sure we want
        to commit all player actions.
        """
        return cls.fromJson(currentPlayer.toJson())
        
    @property
    def baseActions(self) -> int:
        return 2

    @property
    def baseProfessionActions(self) -> int:
        return 2
    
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
        return actionsLeft + professionActionsLeft

    @property
    def professionActionsRemaining(self) -> int:
        professionActionsLeft = self.baseProfessionActions
        for action in self.queuedActions:
            professionActionsLeft -= action.professionActionCost
        return professionActionsLeft

    @property
    def baseMovement(self) -> int:
        return 6

    @property
    def baseRouteMovement(self) -> int:
        return 2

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
    def ratedBattles(self) -> int:
        battles = len(self.ratedBattleHistory)
        # battles_this_turn = sum([1 for action in self.queuedActions
        #                          if isinstance(action, RatedBattleAction) and action.result != ResultReport.Unreported])
        return battles

    @property
    def ratedWins(self) -> int:
        wins = sum([1 for battle in self.ratedBattleHistory if battle.wasWon == True])
        # wins_this_turn = sum([1 for action in self.queuedActions
        #                       if isinstance(action, RatedBattleAction) and action.result == ResultReport.Win])
        return wins

    @property
    def duelWins(self) -> int:
        wins = sum([1 for battle in self.duelHistory if battle.wasWon == True])
        return wins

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
        return level

    @property
    def gymTrainerLevel(self) -> int:
        badges = len(self.badges)
        if badges == 0:
            level = 1
        elif badges == 1:
            level = 2
        elif badges > 8:
            level = 8
        else:
            level = badges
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
        wins = self.duelWins
        if wins < 1:
            return 1
        if wins < 3:
            return 2
        level = 3
        if self.breakPromotion:
            level = self.breakPromotion.value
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
        return payout

    def queueAction(self, action: PlayerAction):
        """Add a PlayerAction to the player's action queue."""
        self.queuedActions.append(action)

    def getPokemon(self, pokemonId: str) -> Pokemon:
        for pkmn in (self.team + self.box + self.pendingFromBox):
            if pkmn.id == pokemonId:
                return pkmn
        raise PokemonNotFoundException("No Pokemon with this ID was found "
                                       f"on the team or in the box: {pokemonId}")

    # Retrieves this item from the Player's inventory.
    # If the Player doesn't have any, None is returned.
    def getItem(self, itemName: str) -> Item | None:
        for ownedItem in self.inventory:
            if ownedItem.name == itemName:
                return ownedItem
        return None

    def addItem(self, item: Item):
        if item.quantity <= 0:
            raise NegativeNumberException("Tried to add a number 0 or less")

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
            if ownedItem.name == item.name:
                itemFound = True
                if ownedItem.quantity < item.quantity:
                    raise InsufficientItemException(f"Player only has {ownedItem.quantity} {item.displayName}, but needs {item.quantity}.")
                ownedItem.quantity -= item.quantity
                if ownedItem.quantity == 0:
                    self.inventory.remove(ownedItem)
                break
        if not itemFound:
            raise InsufficientItemException(f"Player does not have any {item.displayName}.")
        self.items = [item for item in self.inventory if item.quantity > 0]

    def generateTrainerCard(self) -> Embed:
        # # Establish the current location, converting coordinates to names where possible
        # location = player.currentTile
        # if location in location_names:
        #     location = location_names[location]
        # else:
        #     location = f"Tile {location}"

        # Gather the win/loss record from the battle results list
        # win, loss = self.getWinLossRecord()

        descriptionString = f"LP: {self.currency[Currency.LeaguePoints]}"  # TODO: add location, battle history summary, and wild points

        # Create string for Lab Assistant info
        labLevel = self.labAssistantLevel

        basic = len(self.basicTasksCompleted)
        med = len(self.intermediateTasksCompleted)
        advanced = len(self.advancedTasksCompleted)
        if basic >= max(labBasicTasks2Level) or labLevel+1 not in labBasicTasks2Level.values():
            basics2nextRank = ''
        else:
            basics2nextRank = '/' + str(next(k for k, v in labBasicTasks2Level.items() if v == labLevel+1))
        if med >= max(labIntermediateTasks2Level) or labLevel+1 not in labIntermediateTasks2Level.values():
            meds2nextRank = ''
        else:
            meds2nextRank = '/' + str(next(k for k, v in aceBattles2Level.items() if v == labLevel+1))
        if advanced >= max(labAdvancedTasks2Level) or labLevel+1 not in labAdvancedTasks2Level.values():
            advanceds2nextRank = ''
        else:
            advanceds2nextRank = '/' + str(next(k for k, v in aceBattles2Level.items() if v == labLevel+1))
        labAssistant_string = (f"Rank {labLevel} - {labTitle[labLevel]}\n"
                               f"Basic tasks: {basic}{basics2nextRank}\n"
                               f"Intermediate tasks: {med}{meds2nextRank}\n"
                               f"Advanced tasks: {advanced}{advanceds2nextRank}")

        # Create string for Gym Trainer info
        gymLevel = self.gymTrainerLevel
        gymTrainer_string = f"Rank {gymLevel} - {gymTitle[gymLevel]}\n" + '\n'.join([b.name for b in self.badges])

        # Create string for Ace Trainer info
        aceLevel = self.aceTrainerLevel
        battles = len(self.ratedBattleHistory)
        wins = self.ratedWins
        standing_str = f"\nAce Standing: {self.aceStanding}" if self.aceStanding else ''
        following_str = f"\nStream Following: {self.streamerFollowing}" if self.streamerFollowing else ''
        funding_str = f"\nLP per turn: {60*self.aceHotshotWins + 50*self.aceNewStarCount}" if self.aceHotshotWins else ''
        if battles >= max(aceBattles2Level) or aceLevel+1 not in aceBattles2Level.values():
            battles2nextRank = ''
        else:
            battles2nextRank = '/' + str(next(k for k, v in aceBattles2Level.items() if v == aceLevel+1))
        if wins >= max(aceWins2Level) or aceLevel+1 not in aceWins2Level.values():
            wins2nextRank = ''
        else:
            wins2nextRank = '/' + str(next(k for k, v in aceWins2Level.items() if v == aceLevel+1))
        aceTrainer_string = (f"Rank {aceLevel} - {aceTitle[aceLevel]}\n"
                             f"Battles fought: {battles}{battles2nextRank}\n"
                             f"Battles won: {wins}{wins2nextRank}"
                             f"{standing_str}{following_str}{funding_str}")

        # Create string for Explorer info
        explorerLevel = self.explorerLevel
        if self.exploreCount >= max(exploreActions2Level):
            explorations2nextRank = ''
        else:
            if self.start == Start.Inexperienced:
                explorations2nextRank = '/' + str(next(k for k, v in exploreActions2Level.items() if v == explorerLevel+1)+3)
            else:
                explorations2nextRank = '/' + str(next(k for k, v in exploreActions2Level.items() if v == explorerLevel+1))
        explorer_string = (f"Rank {explorerLevel} - {explorerTitle[explorerLevel]}\n"
                             f"Explorations: {self.exploreCount}{explorations2nextRank}")

        # Create string for Team Break info
        breakLevel = self.teamBreakLevel
        nextRank_string = "Complete"
        if breakLevel == 1:
            nextRank_string = "0/1 duel wins"
        elif breakLevel == 2:
            nextRank_string = f"{self.duelWins}/3 duel wins"
        elif breakLevel == 3:
            nextRank_string = f"Execute Break Summon"
        elif breakLevel < 8:
            nextRank_string = f"{breakTitle[breakLevel+1]} Promotion Duel"
        teamBreak_string = (f"Rank {breakLevel} - {breakTitle[breakLevel]}\n"
                            f"Next Rank: {nextRank_string}")

        # Create the embed, which summarizes the trainer's status
        trainer_embed = Embed(
            title=f"{self.playerName} [Level {self.level}]",
            description=descriptionString,
            color=CardType.Trainer)
        trainer_embed.add_field(name='Lab Assistant', value=labAssistant_string+' ', inline=True)
        trainer_embed.add_field(name='Explorer', value=explorer_string+' ', inline=True)
        trainer_embed.add_field(name='Team Break', value=teamBreak_string+' ', inline=True)
        trainer_embed.add_field(name='Gym Trainer', value=gymTrainer_string+' ', inline=True)
        trainer_embed.add_field(name='Ace Trainer', value=aceTrainer_string+' ', inline=True)

        if self.portrait_url:
            trainer_embed.set_thumbnail(self.portrait_url)

        return trainer_embed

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

    # Return the player state after all end-of-turn updates are applied.
    def getTurnEndPlayer(self) -> 'BasePlayer':
        pass

    def writeBackupToFile(self):
        """Writes the Player object to a backup file, labeled with the current
        turn.
        
        If this method tries to write a current Player to file (e.g. a
        Player that came from Player.getCurrentPlayer()), it will raise an
        exception. The current player should never be written to file.
        """
        gamestate = GameState.load()
        filePath = Path("players") / self.discordId / f"{self.discordId}_turn{gamestate.turn}_{gamestate.period.name}_end.json"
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
            # Append the player's action queue to their action history.
            actionHistory += [a.toJson() for a in self.queuedActions]
            # Write it back out to file.
            with open(filePath, "w", encoding="utf-8") as f:
                json.dump(actionHistory, f, indent=4)

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["discordId"] = self.discordId
        jsonObj["discordName"] = self.discordName
        jsonObj["playerName"] = self.playerName
        jsonObj["start"] = self.start.value
        jsonObj["currentTile"] = self.currentTile.getCoordsString()
        jsonObj["types"] = [t.value for t in self.types]
        jsonObj["level"] = self.level
        jsonObj["pokemonLevel"] = self.pokemonLevel
        jsonObj["movement"] = self.movement
        jsonObj["routeMovement"] = self.routeMovement
        jsonObj["rideBonusUsed"] = self.rideBonusUsed
        jsonObj["currency"] = {k.value: v for k, v in self.currency.items()}
        jsonObj["team"] = [pkmn.toJson() for pkmn in self.team]
        jsonObj["box"] = [] if not self.box else [pkmn.toJson() for pkmn in self.box]
        jsonObj["pendingFromBox"] = [] if not self.pendingFromBox else [pkmn.toJson() for pkmn in self.pendingFromBox]
        if self.portrait_url:
            jsonObj["portraitURL"] = self.portrait_url
        jsonObj["queuedActions"] = [a.toJson() for a in self.queuedActions]
        jsonObj["inventory"] = [i.toJson() for i in self.inventory]
        jsonObj["basicTasksCompleted"] = self.basicTasksCompleted
        jsonObj["intermediateTasksCompleted"] = self.intermediateTasksCompleted
        jsonObj["advancedTasksCompleted"] = self.advancedTasksCompleted
        jsonObj["badges"] = [b.value for b in self.badges]
        jsonObj["ratedBattleHistory"] = [battle.toJson() for battle in self.ratedBattleHistory]
        jsonObj["duelHistory"] = [duel.toJson() for duel in self.duelHistory]
        jsonObj["breakPromotion"] = None if not self.breakPromotion else self.breakPromotion.value
        jsonObj["exploreCount"] = self.exploreCount
        if self.aceStanding:
            jsonObj["aceStanding"] = self.aceStanding
        if self.streamerFollowing:
            jsonObj["streamerFollowing"] = self.streamerFollowing
        if self.aceHotshotWins:
            jsonObj["aceHotshotWins"] = self.aceHotshotWins
        if self.aceNewStarCount:
            jsonObj["aceNewStarCount"] = self.aceNewStarCount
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
        currency = {Currency(k): v for k, v in jsonObj["currency"].items()}
        team = [Pokemon.fromJson(pkmn) for pkmn in jsonObj["team"]]
        box = [Pokemon.fromJson(pkmn) for pkmn in jsonObj["box"]]
        pendingFromBox = [Pokemon.fromJson(pkmn) for pkmn in jsonObj["pendingFromBox"]]
        portrait_url = ''
        if 'portrait_url' in jsonObj:
            portrait_url = jsonObj["portraitURL"]
        queuedActions = [PlayerAction.fromJson(a) for a in jsonObj["queuedActions"]]
        inventory = [Item.fromJson(i) for i in jsonObj["inventory"]]
        basicTasksCompleted = jsonObj["basicTasksCompleted"]
        intermediateTasksCompleted = jsonObj["intermediateTasksCompleted"]
        advancedTasksCompleted = jsonObj["advancedTasksCompleted"]
        badges = [Badge(b) for b in jsonObj["badges"]]
        ratedBattleHistory = [BattleResult.fromJson(battle) for battle in jsonObj["ratedBattleHistory"]]
        duelHistory = [BattleResult.fromJson(duel) for duel in jsonObj["duelHistory"]]
        breakPromotion = None if not jsonObj["breakPromotion"] else BreakPromotionReq(jsonObj["breakPromotion"])
        exploreCount = jsonObj["exploreCount"]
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
        stipend = False
        if 'stipend' in jsonObj:
            stipend = jsonObj["stipend"]
        packsToOpen = 0
        if 'packsToOpen' in jsonObj:
            packsToOpen = jsonObj["packsToOpen"]
        plushies = []
        if 'plushies' in jsonObj:
            plushies = [Plushie(p) for p in jsonObj["plushies"]]
        challenge = None
        if 'challenge' in jsonObj:
            challenge = ChallengeAction.fromJson(jsonObj["challenge"])
        gymHandicap = None
        if 'gymHandicap' in jsonObj:
            gymHandicap = {Badge(k): v for k, v in jsonObj["gymHandicap"].items()}
        return cls(discordId=discordId,
                   discordName=discordName,
                   playerName=playerName,
                   start=start,
                   currentTile=currentTile,
                   types=types,
                   level=level,
                   pokemonLevel=pokemonLevel,
                   currency=currency,
                   movement=movement,
                   routeMovement=routeMovement,
                   rideBonusUsed=rideBonusUsed,
                   team=team,
                   box=box,
                   pendingFromBox=pendingFromBox,
                   portrait_url=portrait_url,
                   queuedActions=queuedActions,
                   inventory=inventory,
                   basicTasksCompleted=basicTasksCompleted,
                   intermediateTasksCompleted=intermediateTasksCompleted,
                   advancedTasksCompleted=advancedTasksCompleted,
                   badges=badges,
                   ratedBattleHistory=ratedBattleHistory,
                   duelHistory=duelHistory,
                   breakPromotion=breakPromotion,
                   exploreCount=exploreCount,
                   aceStanding=aceStanding,
                   streamerFollowing=streamerFollowing,
                   aceHotshotWins=aceHotshotWins,
                   aceNewStarCount=aceNewStarCount,
                   stipend=stipend,
                   packsToOpen=packsToOpen,
                   plushies=plushies,
                   challenge=challenge,
                   gymHandicap=gymHandicap)


class CurrentPlayer(BasePlayer):
    """The CurrentPlayer class acts as a projection of the current state
    of a BasePlayer object, with all actions applied. It cannot be saved
    or have actions queued onto it.
    """
    @classmethod
    def load(cls, discordId: str):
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
    def fromBasePlayer(cls, basePlayer: BasePlayer):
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
