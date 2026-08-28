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