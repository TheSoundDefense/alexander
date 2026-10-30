from coreclasses.Exceptions import DataNotLoadedException
from coreclasses.GameState import GameState
from enums.world import Direction, Terrain
from info.world import MovementCostMap

class Tile:
    def __init__(self,
                 row: int,
                 column: int,
                 terrain: Terrain,
                 isRoute: bool,
                 isOceanRoute: bool,
                 name: str = "",
                 isHidden: bool = False):
        self.name = name
        self.row = row
        self.column = column
        self.isRoute = isRoute
        self.isOceanRoute = isOceanRoute
        self.terrain = terrain
        self.isHidden = isHidden

    def __eq__(self, value: 'Tile'):
        return self.getCoordsString() == value.getCoordsString()
        
    def getCoordsString(self) -> str:
        """Returns the coordinate string for the tile."""
        hiddenSuffix = "-h" if self.isHidden else ""
        return f"{self.column},{self.row}{hiddenSuffix}"
    
    def getDisplayString(self, spoilerProof: bool = False) -> str:
        """Returns a nicely-formatted name for the tile. If spoilerProof, hide the coordinates."""
        coordsString = f"{self.column},{self.row}"
        if spoilerProof:
            if self.isHidden:
                return f"REDACTED ({self.terrain.value})"
            if self.name:
                return f"{self.name} ({self.terrain.value})"
            return f"{coordsString} ({self.terrain.value})"
        if self.name:
            return f"{self.name} ({coordsString})"
        else:
            return f"{coordsString} ({self.terrain.value})"

    @property
    def entryCost(self) -> int:
        return MovementCostMap[self.terrain]

    def getCounterpart(self) -> Tile | None:
        """If this tile has a hidden/non-hidden counterpart, return it."""
        if self.isHidden:
            counterCoords = self.getCoordsString().replace("-h","")
            return Tile.fromCoords(counterCoords)
        hiddenCoords = f"{self.getCoordsString()}-h"
        if hiddenCoords in WorldMap:
            if not GameState.load().isHiddenBiomeDiscovered(hiddenCoords):
                return None
            return Tile.fromCoords(hiddenCoords)
        return None

    def getCoordsInDirection(self, direction: Direction) -> str:
        # Return the coordinates of the tile in that direction.
        if not WorldMap:
            raise DataNotLoadedException("Tried to access a tile before the WorldMap was loaded.")
        row = self.row
        column = self.column
        if direction == Direction.N:
            row -= 1
        elif direction == Direction.S:
            row += 1
        else:
            if direction.facingEast:
                column += 1
            elif direction.facingWest:
                column -= 1
            columnIsEven = self.column % 2 == 0
            if columnIsEven:
                if direction.facingSouth:
                    row += 1
            else:
                if direction.facingNorth:
                    row -= 1
        if column > 37 or row > 21:
            raise ValueError(f"Cannot travel in direction {direction.name} from tile {self.column},{self.row}.")
        return f"{column},{row}"

    def getNeighbor(self, direction: Direction) -> 'Tile':
        # Return the tile in that direction.
        neighborCoords = self.getCoordsInDirection(direction)
        return WorldMap[neighborCoords]

    def getHiddenNeighbor(self, direction: Direction) -> 'Tile' | None:
        # Search for a hidden neighbor tile in that direction.
        neighborCoords = self.getCoordsInDirection(direction)
        hiddenCoords = f"{neighborCoords}-h"
        if hiddenCoords not in WorldMap:
            return None
        if not GameState.load().isHiddenBiomeDiscovered(hiddenCoords):
            return None
        return WorldMap[hiddenCoords]
    
    def getAllNeighbors(self) -> list[tuple[Direction, 'Tile']]:
        neighbors = []
        for direction in Direction:
            try:
                neighbors.append((direction, self.getNeighbor(direction)))
                hiddenNeighbor = self.getHiddenNeighbor(direction)
                if hiddenNeighbor:
                    neighbors.append((direction, hiddenNeighbor))
            except KeyError:
                continue
            except ValueError:
                continue
        return neighbors

    def isNeighborOf(self, otherTile: 'Tile') -> bool:
        neighbors = [t for _, t in self.getAllNeighbors()]
        for neighbor in neighbors:
            if neighbor == otherTile:
                return True
        return False

    @classmethod
    def fromCoords(cls, coords: str) -> 'Tile':
        return WorldMap[coords]

    @classmethod
    def fromJson(cls, jsonObj: dict) -> 'Tile':
        name = ""
        if "name" in jsonObj:
            name = jsonObj["name"]
        row = jsonObj["row"]
        column = jsonObj["column"]
        isRoute = jsonObj["isRoute"]
        isOceanRoute = jsonObj["isOceanRoute"]
        terrain = Terrain(jsonObj["terrain"])
        isHidden = False
        if "isHidden" in jsonObj:
            isHidden = jsonObj["isHidden"]
        return cls(name=name,
                   row=row,
                   column=column,
                   isRoute=isRoute,
                   isOceanRoute=isOceanRoute,
                   terrain=terrain,
                   isHidden=isHidden)

WorldMap: dict[str, Tile] = {}
