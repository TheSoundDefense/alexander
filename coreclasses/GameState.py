# Any global game state, shared by everyone, belongs here. Do not add
# any coreclasses imports here unless absolutely necessary.

from info.state_files import GAME_STATE_FILE
from utils.state_io import read_state_json, write_state_json

class GameState:
    # This class can only be instantiated from JSON.
    def __init__(self, jsonObj):
        self.turn: int = jsonObj["turn"]
        self.bugContestComplete = False
        if "bugContestComplete" in jsonObj:
            self.bugContestComplete = jsonObj["bugContestComplete"]
        # This maps coordinates to the Discord ID of the discoverer.
        self.hiddenDiscoveries = {}
        if "hiddenDiscoveries" in jsonObj:
            self.hiddenDiscoveries = jsonObj["hiddenDiscoveries"]

    def getTurn(self) -> int:
        return self.turn
    
    def advanceTurn(self):
        """Move the turn to the next period."""
        self.turn += 1

    # Only use this in case of emergency.
    def setTurn_BreakGlass(self, turn: int):
        """Manually set the turn. Only use in case of emergency."""
        self.turn = turn

    def isHiddenBiomeDiscovered(self, hiddenCoords: str) -> bool:
        return hiddenCoords in self.hiddenDiscoveries

    def getHiddenBiomeDiscoverer(self, hiddenCoords: str) -> str | None:
        if hiddenCoords not in self.hiddenDiscoveries:
            return None
        return self.hiddenDiscoveries[hiddenCoords]

    def toJson(self):
        jsonObj = {}
        jsonObj["turn"] = self.turn
        jsonObj["bugContestComplete"] = self.bugContestComplete
        jsonObj["hiddenDiscoveries"] = self.hiddenDiscoveries.copy()
        return jsonObj
    
    def save(self):
        write_state_json(GAME_STATE_FILE, self.toJson())
    
    @classmethod
    def load(cls) -> 'GameState':
        gameStateJson = read_state_json(GAME_STATE_FILE)
        return cls(gameStateJson)
