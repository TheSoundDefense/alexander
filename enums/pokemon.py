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
    Shed = "shed"
    Spin = "spin"
    TowerOfDarkness = "tower-of-darkness"
    TowerOfWaters = "tower-of-waters"
    ThreeCriticalHits = "three-critical-hits"
    TakeDamage = "take-damage"
    Other = "other"
    AgileStyleMove = "agile-style-move"
    StrongStyleMove = "strong-style-move"
    RecoilDamage = "recoil-damage"
    UseMove = "use-move"
    ThreeDefeatedBisharp = "three-defeated-bisharp"
    GimmighoulCoins = "gimmighoul-coins"
