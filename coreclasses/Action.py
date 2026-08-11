from abc import ABC, abstractmethod
from enum import auto, StrEnum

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
        return NotImplemented


class ActionType(StrEnum):
    pass
