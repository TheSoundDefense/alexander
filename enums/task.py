from enum import IntEnum, StrEnum

class TaskType(StrEnum):
    Survey = "Survey"
    Search = "Search"
    Catch = "Catch"
    SpeciesCatch = "Species Catch"
    Craft = "Craft"

class TaskDifficulty(StrEnum):
    Basic = "Basic"
    Intermediate = "Intermediate"
    Advanced = "Advanced"

class TaskCompletion(IntEnum):
    Incomplete = 0
    Substitutable = 1
    Complete = 2
