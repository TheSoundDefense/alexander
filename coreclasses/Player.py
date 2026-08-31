import json
import os
from pathlib import Path
from coreclasses.Item import Item, InsufficientItemException, NegativeNumberException
from coreclasses.Pokemon import Pokemon
from coreclasses.Action import PlayerAction
from coreclasses.Battle import BattleResult
from coreclasses.GameState import GameState
from enums.player import Start, Profession, BreakPromotionReq
from enums.pokemon import EnergyType
from utils.cache import LockableCache
from utils.locks import GetFileLock, GetStateLock
from utils.state_io import read_state_json


##########
# Player #
##########

class PlayerNotFoundException(Exception):
    pass


class CurrentPlayerException(Exception):
    pass


class BasePlayer:
    def __init__(self,
                 discordId: str,
                 discordName: str,
                 playerName: str,
                 start: Start,
                 # currentTile: str,
                 types: list[EnergyType],
                 money: int = 500,
                 team: list[Pokemon] = None,
                 box: list[Pokemon] = None,
                 portrait_url: str = "",
                 queuedActions: list[PlayerAction] = None,
                 inventory: list[Item] = None,
                 basicTasksCompleted: list[str] = None,
                 intermediateTasksCompleted: list[str] = None,
                 advancedTasksCompleted: list[str] = None,
                 badges: list[str] = None,
                 ratedBattleHistory: list[BattleResult] = None,
                 duelHistory: list[BattleResult] = None,
                 breakPromotion: BreakPromotionReq = None,
                 exploreCount: int = 0
                 ):
        if team is None:
            team = []
        if box is None:
            team = []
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
        self.discordId = discordId
        self.discordName = discordName
        self.playerName = playerName
        self.start = start
        # self.currentTile = currentTile
        self.types = types
        self.money = money
        self.team = team
        self.box = box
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

    @classmethod
    def fromCurrentPlayer(cls, currentPlayer: 'CurrentPlayer'):
        """Convert a CurrentPlayer to a BasePlayer in order to save it to
        file. This should only be done on turn end, when we are sure we want
        to commit all player actions.
        """
        return cls.fromJson(currentPlayer.toJson())
        
    @property
    def baseActions(self) -> int:
        return 3
    
    @property
    def actionsRemaining(self) -> int:
        actionsLeft = self.baseActions
        for action in self.queuedActions:
            actionsLeft -= action.actionCost
        return actionsLeft

    @property
    def labAssistantLevel(self) -> int:
        basics2level = {10: 8,
                        8: 6,
                        6: 5,
                        5: 4,
                        4: 3,
                        2: 2,
                        0: 1}
        intermediates2level = {10: 8,
                               8: 6,
                               6: 5,
                               3: 4,
                               0: 3}
        advanceds2level = {7: 8,
                           4: 7,
                           0: 6}
        level = 1
        for tier in basics2level:
            if len(self.basicTasksCompleted) >= tier:
                level = basics2level[tier]
                break
        for tier in intermediates2level:
            if len(self.intermediateTasksCompleted) >= tier and intermediates2level[tier] < level:
                level = intermediates2level[tier]
                break
        for tier in advanceds2level:
            if len(self.advancedTasksCompleted) >= tier and advanceds2level[tier] < level:
                level = advanceds2level[tier]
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
        battles2level = {7: 8,
                         5: 3,
                         3: 2,
                         0: 1}
        wins2level = {24: 8,
                      18: 7,
                      14: 6,
                      8: 5,
                      3: 4,
                      2: 3,
                      1: 2,
                      0: 1}

        level = 1
        battles = len(self.ratedBattleHistory)
        wins = sum([1 for battle in self.ratedBattleHistory if battle.wasWon == True])

        for tier in battles2level:
            if battles >= tier and battles2level[tier]:
                level = battles2level[tier]
                break
        for tier in wins2level:
            if wins >= tier and wins2level[tier] < level:
                level = wins2level[tier]
                break
        return level

    @property
    def explorerLevel(self) -> int:
        actions = self.exploreCount
        if self.start == Start.Inexperienced:
            actions -= 3

        actions2level = {36: 8,
                         32: 7,
                         28: 6,
                         22: 5,
                         15: 4,
                         8: 3,
                         4: 2,
                         0: 1}
        level = 0
        for tier in actions2level:
            if actions >= tier:
                level = actions2level[tier]
                break
        return level

    @property
    def teamBreakLevel(self) -> int:
        wins = sum([1 for battle in self.duelHistory if battle.wasWon == True])
        if wins < 1:
            return 1
        if wins < 3:
            return 2
        level = 3
        if self.breakPromotion:
            level = self.breakPromotion.value
        return level

    def queueAction(self, action: PlayerAction):
        """Add a PlayerAction to the player's action queue."""
        self.queuedActions.append(action)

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
        jsonObj["types"] = [t.value for t in self.types]
        jsonObj["money"] = self.money
        jsonObj["team"] = [pkmn.toJson() for pkmn in self.team]
        jsonObj["box"] = [] if not self.box else [pkmn.toJson() for pkmn in self.box]
        jsonObj["portraitURL"] = self.portrait_url
        jsonObj["queuedActions"] = [a.toJson() for a in self.queuedActions]
        jsonObj["inventory"] = [i.toJson() for i in self.inventory]
        jsonObj["basicTasksCompleted"] = self.basicTasksCompleted
        jsonObj["intermediateTasksCompleted"] = self.intermediateTasksCompleted
        jsonObj["advancedTasksCompleted"] = self.advancedTasksCompleted
        jsonObj["badges"] = self.badges
        jsonObj["ratedBattleHistory"] = [battle.toJson() for battle in self.ratedBattleHistory]
        jsonObj["duelHistory"] = [duel.toJson() for duel in self.duelHistory]
        jsonObj["breakPromotion"] = None if not self.breakPromotion else self.breakPromotion.value
        jsonObj["exploreCount"] = self.exploreCount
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
    def fromJson(cls, jsonObj: dict):
        discordId = jsonObj["discordId"]
        discordName = jsonObj["discordName"]
        playerName = jsonObj["playerName"]
        start = Start(jsonObj["start"])
        types = [EnergyType(t) for t in jsonObj["types"]]
        money = jsonObj["money"]
        team = [Pokemon.fromJson(pkmn) for pkmn in jsonObj["team"]]
        box = [Pokemon.fromJson(pkmn) for pkmn in jsonObj["box"]]
        portrait_url = jsonObj["portraitURL"]
        queuedActions = [PlayerAction.fromJson(a) for a in jsonObj["queuedActions"]]
        inventory = [Item.fromJson(i) for i in jsonObj["inventory"]]
        basicTasksCompleted = jsonObj["basicTasksCompleted"]
        intermediateTasksCompleted = jsonObj["intermediateTasksCompleted"]
        advancedTasksCompleted = jsonObj["advancedTasksCompleted"]
        badges = jsonObj["badges"]
        ratedBattleHistory = [BattleResult.fromJson(battle) for battle in jsonObj["ratedBattleHistory"]]
        duelHistory = [BattleResult.fromJson(duel) for duel in jsonObj["duelHistory"]]
        breakPromotion = None if not jsonObj["breakPromotion"] else BreakPromotionReq(jsonObj["breakPromotion"])
        exploreCount = jsonObj["exploreCount"]
        return cls(discordId=discordId,
                   discordName=discordName,
                   playerName=playerName,
                   start=start,
                   types=types,
                   money=money,
                   team=team,
                   box=box,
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
                   exploreCount=exploreCount)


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
