from enum import StrEnum, IntEnum, auto

class BattleType(StrEnum):
    Normal = "Normal Battle"
    Multi = "Multi Battle"
    Writ = "Writ of Challenge"
    Exhibition = "Coordinator Exhibition"

class ResultReport(IntEnum):
    Unreported = 0
    Win = auto()
    Loss = auto()
