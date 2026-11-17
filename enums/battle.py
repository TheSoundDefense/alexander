from enum import StrEnum, IntEnum, auto

class BattleType(StrEnum):
    Unrated = "unrated battle"
    UnratedMulti = "unrated multi battle"
    Rated = "rated battle"
    Duel = "Break duel"
    Skit = "Break skit"

class ResultReport(IntEnum):
    Unreported = 0
    Win = auto()
    Loss = auto()

class ParticipantType(IntEnum):
    # Do not change any of these values!
    Sender = 0
    Opponent = 1
    Ally = 2
    Opponent2 = 3
