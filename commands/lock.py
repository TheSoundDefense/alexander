from coreclasses.Player import BasePlayerCache, CurrentPlayerCache
from enums.messages import ReturnField
from utils.cache import TimeoutException
from utils.registry import PlayerRegistry

def lock_player_backend(userid: str, lockingPlayer: bool) -> dict:
    try:
        if lockingPlayer:
            BasePlayerCache.lock(userid)
            CurrentPlayerCache.lock(userid)
        else:
            BasePlayerCache.unlock(userid)
            CurrentPlayerCache.unlock(userid)
    except TimeoutException:
        errMessage = ("Timed out while waiting to lock player. "
                      "Please try again.")
        return {
            ReturnField.Message: errMessage
        }
    
    if lockingPlayer:
        successMessage = "Player has been locked."
    else:
        successMessage = "Player has been unlocked."
    return {
        ReturnField.Message: successMessage
    }


def lock_all_players_backend(lockingPlayers: bool) -> dict:
    try:
        lockMsg = "locked"
        if lockingPlayers:
            BasePlayerCache.lockAll()
            CurrentPlayerCache.lockAll()
        else:
            BasePlayerCache.unlockAll()
            CurrentPlayerCache.unlockAll()
            lockMsg = "unlocked"
    except TimeoutException:
        errMessage = ("Timed out while waiting to lock all players. "
                      "Some player locks could not be acquired. "
                      "Please try again.")
        return {
            ReturnField.Message: errMessage
        }
    
    successMessage = f"All players have been {lockMsg}."
    return {
        ReturnField.Message: successMessage
    }


def lockedplayers4autocomplete() -> list[dict]:
    """Autocomplete: return a list of all locked players."""
    registry = PlayerRegistry.load()
    lockedPlayerIds = BasePlayerCache.getLockedKeys()

    options = []
    for playerId in lockedPlayerIds:
        registryEntry = registry[playerId]
        discordName = ""
        if registryEntry.discordName:
            discordName = f" ({registryEntry.discordName})"
        nameStr = f"{registryEntry.playerName}{discordName}"
        options.append({
            "name": nameStr,
            "value": playerId,
            "match_words": nameStr.split(" ")
        })
    return options
