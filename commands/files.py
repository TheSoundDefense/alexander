import json
from pathlib import Path

from interactions import Attachment

from coreclasses.Player import BasePlayer, BasePlayerCache, CurrentPlayer
from enums.messages import ReturnField
from utils.files import convertJsonToFile, getPlayerFilePath, getTextAttachment
from utils.locks import GetFileLock
from utils.message_utils import error_embed
from utils.state_io import read_state_json, StateCache, write_state_json

async def update_player_file_backend(userid: str, playerFile: Attachment):
    fileStatus, fileText = await getTextAttachment(playerFile)
    if not fileText:
        err = f"Unable to read attachment text. Status code: {fileStatus}"
        return error_embed(err)

    # Ensure the player is locked.
    if not BasePlayerCache.isLocked(userid):
        return error_embed("You must lock the player first.")

    # Verify the correctness of the file.
    try:
        playerJson = json.loads(fileText)
    except json.decoder.JSONDecodeError as e:
        err = ("JSON is malformed. Please fix errors and try again.\n\n"
               f"{str(e)}")
        return error_embed(err)
    try:
        testBasePlayer = BasePlayer.fromJson(playerJson)
    except Exception as e:
        err = ("Error in BasePlayer. Please fix errors and try again.\n\n"
               f"{str(e)}")
    try:
        _ = CurrentPlayer.fromBasePlayer(testBasePlayer)
    except Exception as e:
        err = ("Error in CurrentPlayer. Please fix errors and try again.\n\n"
               f"{str(e)}")

    playerFilePath = getPlayerFilePath(userid)
    with GetFileLock(str(playerFilePath)):
        # Copy the original file, to be sent back to the command user.
        with open(playerFilePath, "r", encoding="utf-8") as f:
            backupPlayerJson = json.load(f)
        backupPlayerFile = convertJsonToFile(backupPlayerJson, f"{userid}_original.json")

        # Replace the player file.
        with open(playerFilePath, "w", encoding="utf-8") as f:
            json.dump(playerJson, f, indent=4)

    # Send the response.
    msg = (f"The player file for user {userid} has been replaced. "
           "The original file is attached to this response.")
    return {
        ReturnField.Message: msg,
        ReturnField.File: backupPlayerFile
    }

def download_state_file_backend(fileName: str):
    stateJson = read_state_json(fileName, bypassCache=True)
    stateFile = convertJsonToFile(stateJson, fileName)
    return {ReturnField.File: stateFile}

async def update_state_file_backend(fileName: str, stateFile: Attachment):
    fileStatus, fileText = await getTextAttachment(stateFile)
    if not fileText:
        err = f"Unable to read attachment text. Status code: {fileStatus}"
        return error_embed(err)

    # Ensure the player is locked.
    cacheLockPath = Path("gamestate") / fileName
    if not StateCache.isLocked(cacheLockPath):
        return error_embed("You must lock the state file first.")

    # Verify the correctness of the file.
    try:
        stateJson = json.loads(fileText)
    except json.decoder.JSONDecodeError as e:
        err = ("JSON is malformed. Please fix errors and try again.\n\n"
               f"{str(e)}")
        return error_embed(err)

    # Copy the original file, to be sent back to the command user.
    backupState = read_state_json(fileName, bypassCache=True)
    backupStateFileName = fileName.split(".")[0]
    backupStateFile = convertJsonToFile(backupState, f"{backupStateFileName}_original.json")

    # Replace the state file.
    write_state_json(fileName, stateJson, bypassCache=True)

    # Send the response.
    msg = (f"The state file for {fileName} has been replaced. "
           "The original file is attached to this response.")
    return {
        ReturnField.Message: msg,
        ReturnField.File: backupStateFile
    }
