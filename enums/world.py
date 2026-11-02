from enum import IntEnum, StrEnum

class Direction(IntEnum):
    N = 0
    NE = 1
    SE = 2
    S = 3
    SW = 4
    NW = 5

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

class Terrain(StrEnum):
    AscendantPlane = "Ascendant Plane"
    Boneyard = "Boneyard"
    City = "City"
    Coastal = "Coastal"
    CoastalCliffs = "Coastal Cliffs"
    CoastalDesert = "Coastal Desert"
    CoralReef = "Coral Reef"
    DeepDesert = "Deep Desert"
    DenseRainforest = "Dense Rainforest"
    DesertRoute = "Desert Route"
    DesiccatedForest = "Desiccated Forest"
    DesiccatedMountains = "Desiccated Mountains"
    DocileGrasslands = "Docile Grasslands"
    DriedForest = "Dried Forest"
    EmptyDesert = "Empty Desert"
    ExcavationSite = "Excavated from an archaeological dig"
    Foothills = "Foothills"
    ForestHills = "Forest Hills"
    GreenMountains = "Green Mountains"
    HiddenRealm = "Hidden Realm"
    HollowWorld = "Hollow World"
    LushHills = "Lush Hills"
    Marshlands = "Marshlands"
    MirrorZone = "Mirror Zone"
    MistyGlade = "Misty Glade"
    Ocean = "Ocean"
    PineForest = "Pine Forest"
    PolarTundra = "Polar Tundra"
    Rainforest = "Rainforest"
    RockyShores = "Rocky Shores"
    SacredSite = "Sacred Site"
    SafariPark = "Safari Park"
    SandDunes = "Sand Dunes"
    Sandstorm = "Sandstorm"
    Snowcaps = "Snowcaps"
    SteelixHive = "Steelix Hive"
    Swamp = "Swamp"
    TamedGrasslands = "Tamed Grasslands"
    TangledNest = "Tangled Nest"
    TemperateRainforest = "Temperate Rainforest"
    Town = "Town"
    TropicalRainforest = "Tropical Rainforest"
    Tundra = "Tundra"
    Whirlpool = "Whirlpool"
    WildGrasslands = "Wild Grasslands"

class TransportationType(StrEnum):
    DodrioTaxi = "Dodrio Taxi"
    Flyway = "Flyway"
    Ferry = "Ferry"