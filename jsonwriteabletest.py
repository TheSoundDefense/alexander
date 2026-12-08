from dataclasses import dataclass
from typing import Literal

from utils.json import JSONWriteable

@dataclass()
class Move(JSONWriteable):
    name: str
    internalName: str
    num: int
    basePower: int
    appeal: int
    accuracy: int | Literal[True]

newMove = Move("name", "internalName", 1, 2, 3, False)
print(newMove)
moveJson = newMove.toJson()
print(moveJson)
moveBack = Move.fromJson(moveJson)
print(moveBack)