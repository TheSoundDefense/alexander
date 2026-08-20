from enum import auto, IntEnum, StrEnum

class EnergyType(StrEnum):
    Normal = "Normal"
    Fire = "Fire"
    Water = "Water"
    Electric = "Electric"
    Grass = "Grass"
    Ice = "Ice"
    Fighting = "Fighting"
    Poison = "Poison"
    Ground = "Ground"
    Flying = "Flying"
    Psychic = "Psychic"
    Bug = "Bug"
    Rock = "Rock"
    Ghost = "Ghost"
    Dragon = "Dragon"
    Dark = "Dark"
    Steel = "Steel"
    Fairy = "Fairy"

class Sex(IntEnum):
    NA = 0
    Male = auto()
    Female = auto()
    Undefined = auto()

class Stat(StrEnum):
    HP = "HP"
    Atk = "Atk"
    Def = "Def"
    SpA = "SpA"
    SpD = "SpD"
    Spe = "Spe"

class MoveSource(StrEnum):
    Level = "L"
    Evolution = "V"
    Remembered = "R"
    TM = "M"
    Egg = "E"
    Tutor = "T"
    NotLevel = "O"

class EvolutionMethod(StrEnum):
    LevelUp = "level-up"
    Trade = "trade"
    UseItem = "use-item"
    TurnsOnTeam = "turns-on-team"
    OpenSlot = "open-slot"
    IvanEvent = "ivan-event"

class RideType(StrEnum):
    Ride = "ride"
    Surf = "surf"
    Fly = "fly"

class StarterType(StrEnum):
    NoStarter = "no-starter"
    Base = "base"
    Inexperienced = "inexperienced"
    GymTrainer = "gym-trainer"
