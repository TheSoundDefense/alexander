from enum import auto, IntEnum

from interactions import Embed

from coreclasses.Exceptions import DataNotLoadedException
from enums.pmd_enums import RegionEnum

class Direction(IntEnum):
    N = 0
    NE = auto()
    SE = auto()
    S = auto()
    SW = auto()
    NW = auto()

    @property
    def oppositeDirection(self):
        return Direction((self.value + 3) % 6)
    
    @property
    def facingNorth(self):
        return self.value in [Direction.N, Direction.NE, Direction.NW]
    
    @property
    def facingSouth(self):
        return self.value in [Direction.S, Direction.SE, Direction.SW]
    
    @property
    def facingEast(self):
        return self.value in [Direction.NE, Direction.SE]
    
    @property
    def facingWest(self):
        return self.value in [Direction.NW, Direction.SW]

class Tile:
    def __init__(self,
                 name: str,
                 region: RegionEnum,
                 row: int,
                 column: int):
        self.name = name
        self.region = region
        self.row = row
        self.column = column
        
    def getTileString(self) -> str:
        """Returns the coordinate string for the tile."""
        return f"{self.row}:{self.column}"
    
    def getDisplayString(self) -> str:
        """Returns a nicely-formatted name for the tile."""
        if self.name:
            return f"{self.name} ({self.getTileString()})"
        else:
            return f"{self.getTileString()} ({self.region.value})"
        
    def toEmbed(self) -> Embed:
        # TODO
        pass

    @classmethod
    def fromJson(cls, jsonObj: dict) -> 'Tile':
        name = jsonObj["name"]
        region = RegionEnum.NoRegion
        if jsonObj["region"]:
            region = RegionEnum[jsonObj["region"]]
        row = jsonObj["row"]
        column = jsonObj["column"]
        return cls(name=name,
                   region=region,
                   row=row,
                   column=column)

WorldMap: dict[str, Tile] = {}


def tile_valid(s):
    try:
        x, y = map(int, s.split(":"))
        return x <= 13 and y <= 20 and (x != 13 or y % 2 == 1)
    except:
        return False