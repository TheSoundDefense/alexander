from uuid import uuid1

def generateUuid() -> str:
    raise NotImplementedError("You should not use this function yet.")
    return str(uuid1()).replace("-","_")
