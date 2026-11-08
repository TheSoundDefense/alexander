import aiohttp
from io import BytesIO
import json
from pathlib import Path

from interactions import Attachment, File

async def getTextAttachment(textFile: Attachment) -> tuple[int, str]:
    async with aiohttp.ClientSession() as session:
        async with session.get(textFile.url) as resp:
            if resp.status == 200:
                return resp.status, await resp.text()
            else:
                return resp.status, ""
    return None

def convertJsonToFile(contents: dict, fileName: str):
    fileText = json.dumps(contents, indent=4)
    fileBytes = BytesIO(fileText.encode("utf-8"))
    return File(file=fileBytes, file_name=fileName)

def getPlayerFilePath(userid: str) -> Path:
    return Path("players") / userid / f"{userid}.json"
