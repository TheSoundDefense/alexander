# Any global game state, shared by everyone, belongs here.
from info.state_files import GAME_STATE_FILE
from utils.state_io import read_state_json, write_state_json

class WrongPeriodException(Exception):
    pass

class GameState:
    # This class can only be instantiated from JSON.
    def __init__(self, jsonObj):
        self.turn: int = jsonObj["turn"]

    def getTurn(self) -> int:
        return self.turn
    
    def advanceTurn(self):
        """Move the turn to the next period."""
        self.turn += 1

    # Only use this in case of emergency.
    def setTurn_BreakGlass(self, turn: int):
        """Manually set the turn. Only use in case of emergency."""
        self.turn = turn

    def toJson(self):
        jsonObj = {}
        jsonObj["turn"] = self.turn
        return jsonObj
    
    def save(self):
        write_state_json(GAME_STATE_FILE, self.toJson())
    
    @classmethod
    def load(cls) -> 'GameState':
        gameStateJson = read_state_json(GAME_STATE_FILE)
        return cls(gameStateJson)
