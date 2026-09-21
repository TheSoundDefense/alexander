from threading import Lock, RLock

fileLockDict: dict[str, Lock] = {}

def GetFileLock(filename: str) -> Lock:
    if filename not in fileLockDict:
        fileLockDict[filename] = Lock()
    return fileLockDict[filename]

cacheLockDict: dict[str, Lock] = {}

def GetCacheLock(lockid: str) -> Lock:
    if lockid not in cacheLockDict:
        cacheLockDict[lockid] = Lock()
    return cacheLockDict[lockid]

stateLockDict: dict[str, RLock] = {}

def GetStateLock(lockid: str) -> RLock:
    if lockid not in stateLockDict:
        stateLockDict[lockid] = RLock()
    return stateLockDict[lockid]
