import json
import os
from pathlib import Path

from utils.cache import LockableCache
from utils.locks import GetFileLock

StateCache = LockableCache[dict]()

def read_state_json(filename: str, default_value = {}, bypassCache: bool = False) -> dict | list:
    state_path = Path("gamestate") / filename
    # First, look in the cache. If it's there, return a copy.
    if not bypassCache:
        cachedState = StateCache[state_path]
        if cachedState:
            return json.loads(json.dumps(cachedState))
    # If it's not found in the cache, read from file.
    with GetFileLock(state_path):
        if not os.path.isdir(Path("gamestate")):
            os.mkdir(Path("gamestate"))
        if not os.path.isfile(state_path):
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(default_value, f, indent=4)
        with open(state_path, "r", encoding="utf-8") as f:
            state_json = json.load(f)
    # Insert it into the cache, then return a copy.
    if not bypassCache:
        StateCache[state_path] = state_json
    return json.loads(json.dumps(state_json))

def write_state_json(filename: str, jsonObj: dict | list, bypassCache: bool = False):
    state_path = Path("gamestate") / filename
    if not bypassCache:
        # Store both in the cache and in the file.
        StateCache[state_path] = jsonObj
    with GetFileLock(state_path):
        if not os.path.isdir(Path("gamestate")):
            os.mkdir(Path("gamestate"))
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(jsonObj, f, indent=4)

def write_backup_state_json(filename: str, jsonObj: dict | list):
    state_path = Path("gamestate") / "state_backups" / filename
    # Only store the file if it doesn't already exist.
    with GetFileLock(state_path):
        if not os.path.isdir(Path("gamestate")):
            os.mkdir(Path("gamestate"))
        if not os.path.isdir(Path("gamestate") / "state_backups"):
            os.mkdir(Path("gamestate") / "state_backups")
        if os.path.isfile(state_path):
            print(f"Backup file {str(state_path)} already exists. Write cancelled.")
        else:
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(jsonObj, f, indent=4)

def remove_old_state_backups(turn):
    backups_path = Path("gamestate") / "state_backups"
    backups = os.listdir(backups_path)
    for file in backups:
        if f"turn{turn-3}_end" in file:
            os.remove(Path(backups_path / file))
