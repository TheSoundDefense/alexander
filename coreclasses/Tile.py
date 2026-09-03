from enum import auto, IntEnum

from coreclasses.Exceptions import DataNotLoadedException
from enums.world import Terrain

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

class Sextant:
    def __init__(self,
                 direction: Direction,
                 isRoute: bool,
                 isOceanRoute: bool):
        self.direction = direction
        self.isRoute = isRoute
        self.isOceanRoute = isOceanRoute

    @classmethod
    def fromJson(cls, jsonObj) -> 'Sextant':
        direction = Direction[jsonObj["direction"]]
        isRoute = jsonObj["isRoute"]
        isOceanRoute = jsonObj["isOceanRoute"]
        return cls(direction=direction,
                   isRoute=isRoute,
                   isOceanRoute=isOceanRoute)

class Tile:
    def __init__(self,
                 row: int,
                 column: int,
                 terrain: Terrain,
                 sextants: list[Sextant],
                 name: str = "",
                 hiddenLocation: str = ""):
        self.name = name
        self.row = row
        self.column = column
        self.sextants = sextants
        self.terrain = terrain
        self.hiddenLocation = hiddenLocation
        
    def getTileString(self) -> str:
        """Returns the coordinate string for the tile."""
        return f"{self.row},{self.column}"
    
    def getDisplayString(self) -> str:
        """Returns a nicely-formatted name for the tile."""
        if self.name:
            return f"{self.name} ({self.getTileString()})"
        else:
            return f"{self.getTileString()} ({self.terrain.value})"

    @classmethod
    def fromJson(cls, jsonObj: dict) -> 'Tile':
        name = ""
        if "name" in jsonObj:
            name = jsonObj["name"]
        hiddenLocation = ""
        if "hiddenLocation" in jsonObj:
            hiddenLocation = jsonObj["hiddenLocation"]
        row = jsonObj["row"]
        column = jsonObj["column"]
        sextants = [Sextant.fromJson(s) for s in jsonObj["sextants"]]
        terrain = Terrain(jsonObj["terrain"])
        return cls(name=name,
                   hiddenLocation=hiddenLocation,
                   row=row,
                   column=column,
                   sextants=sextants,
                   terrain=terrain)

WorldMap: dict[str, Tile] = {}
