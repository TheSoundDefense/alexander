from enum import StrEnum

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