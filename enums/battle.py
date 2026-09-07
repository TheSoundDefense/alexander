from enum import StrEnum, IntEnum, auto

class BattleType(StrEnum):
    Unrated = "unrated battle"
    UnratedMulti = "unrated multi battle"
    Rated = "rated battle"
    Duel = "Break duel"

class ResultReport(IntEnum):
    Unreported = 0
    Win = auto()
    Loss = auto()

class ParticipantType(IntEnum):
    Sender = 0
    Opponent = auto()
    Ally = auto()
    Opponent2 = auto()
