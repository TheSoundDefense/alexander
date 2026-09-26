from enum import StrEnum

class ActionType(StrEnum):
    NormalBattle = "Unrated Battle"
    NormalMultiBattle = "Unrated Multi Battle"
    RatedBattle = "Rated Battle"
    Duel = "Duel"
    DuelReceive = "Receive Duel"
    PromotionDuel = "Promotion Duel"
    Move = "Move"
    Survey = "Survey"
    Challenge = "Challenge"
    CompletedChallenge = "Challenge (complete!)"
    Fishing = "Fishing"
    Search = "Search"
    RewardPokemon = "Reward Pokemon"
    OpenPack = "Open Pack"
    Catch = "Catch"
    Task = "Task"