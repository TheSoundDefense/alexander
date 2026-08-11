import json
from pathlib import Path

from enums.player import PlayerRole
from info.state_files import REGISTRY_FILE
from utils.cache import LockableCache
from utils.locks import GetFileLock
from utils.state_io import read_state_json, write_state_json

class RegistryEntry:
    def __init__(self,
                 playerName: str,
                 discordName: str):
        self.playerName = playerName
        self.discordName = discordName

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["player_name"] = self.playerName
        jsonObj["discord_name"] = self.discordName
        return jsonObj
    
    @classmethod
    def fromJson(cls, jsonObj) -> 'RegistryEntry':
        playerName = jsonObj["player_name"]
        discordName = jsonObj["discord_name"]
        return cls(playerName=playerName,
                   discordName=discordName)


class PlayerRegistry:
    # The registry can only be created from the JSON read from file.
    def __init__(self, jsonObj):
        jsonUsers = jsonObj["users"]
        self.registryDict: dict[str, RegistryEntry] = {}
        for userid, userObj in jsonUsers.items():
            self.registryDict[userid] = RegistryEntry.fromJson(userObj)

    def __iter__(self):
        for userid, registeredUser in self.registryDict.items():
            yield userid, registeredUser

    def __setitem__(self, userid: str, newUser: RegistryEntry):
        self.registryDict[userid] = newUser

    def __contains__(self, userid: str) -> bool:
        return userid in self.registryDict

    def __getitem__(self, userid: str) -> RegistryEntry | None:
        if userid not in self.registryDict:
            return None
        return self.registryDict[userid]
    
    def save(self):
        jsonObj = {
            "users": {}
        }
        for userid, registeredUser in self.registryDict.items():
            jsonObj["users"][userid] = registeredUser.toJson()
        write_state_json(REGISTRY_FILE, jsonObj)

    @classmethod
    def load(cls):
        registry_json = read_state_json(REGISTRY_FILE, {"users": {}})
        return cls(registry_json)


def read_trainer_data(userid) -> dict:
    file_path = Path('players') / userid / f"{userid}.json"
    with GetFileLock(file_path):
        with file_path.open("r", encoding="utf-8") as f:
            trainer_data = json.load(f)
    return trainer_data
