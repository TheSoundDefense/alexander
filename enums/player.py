from enum import StrEnum, IntEnum, auto

class Profession(StrEnum):
    LabAssistant = "Lab Assistant"
    GymTrainer = "Gym Trainer"
    AceTrainer = "Ace Trainer"
    Explorer = "Explorer"
    TeamBreak = "Team Break"

class Start(StrEnum):
    Rookie = "Rookie"
    Inexperienced = "Inexperienced"
    GymTrainer = "Gym Trainer"

class BreakPromotionReq(IntEnum):
    BreakSummon = 4
    ChiefDuel = auto()
    ExecutiveDuel = auto()
    AdminDuel = auto()
    BossDuel = auto()

class Currency(StrEnum):
    LeaguePoints = "League Points"
    WildsPoints = "Wilds Points"
    AnglerCoins = "Angler Coins"
    BugCatcherPoints = "Bug Catcher Points"
    ArchaeologicalCredit = "Archaeological Credit"

class JsonType(StrEnum):
    BasePlayer = "Base Player json"
    CurrentPlayer = "Current Player json"
    ActionHistory = "Action History json"
