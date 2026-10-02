from enums.world import Terrain

Cities = {
    "16,4": "Whiterock",
    "29,6": "Azur City",
    "28,9": "Emerald City",
    "18,10": "Halley Town",
    "22,10": "Split Peaks",
    "11,14": "Torne",
    "33,14": "Breenth",
    "16,16": "Lysen"
}

MovementCostMap = {
    Terrain.AscendantPlane: 4,
    Terrain.Boneyard: 1,
    Terrain.City: 1,
    Terrain.Coastal: 4,
    Terrain.CoastalCliffs: 6,
    Terrain.CoastalDesert: 3,
    Terrain.CoralReef: 3,
    Terrain.DeepDesert: 4,
    Terrain.DenseRainforest: 2,
    Terrain.DesertRoute: 1,
    Terrain.DesiccatedForest: 2,
    Terrain.DesiccatedMountains: 6,
    Terrain.DocileGrasslands: 1,
    Terrain.DriedForest: 2,
    Terrain.EmptyDesert: 4,
    Terrain.Foothills: 5,
    Terrain.ForestHills: 5,
    Terrain.GreenMountains: 6,
    Terrain.HiddenRealm: 6,
    Terrain.HollowWorld: 6,
    Terrain.LushHills: 5,
    Terrain.Marshlands: 3,
    Terrain.MirrorZone: 6,
    Terrain.MistyGlade: 5,
    Terrain.Ocean: 5,
    Terrain.PineForest: 2,
    Terrain.PolarTundra: 3,
    Terrain.Rainforest: 2,
    Terrain.RockyShores: 4,
    Terrain.SacredSite: 4,
    Terrain.SafariPark: 4,
    Terrain.SandDunes: 5,
    Terrain.Sandstorm: 4,
    Terrain.Snowcaps: 6,
    Terrain.SteelixHive: 5,
    Terrain.Swamp: 3,
    Terrain.TamedGrasslands: 1,
    Terrain.TangledNest: 2,
    Terrain.TemperateRainforest: 2,
    Terrain.Town: 1,
    Terrain.TropicalRainforest: 2,
    Terrain.Tundra: 3,
    Terrain.Whirlpool: 4,
    Terrain.WildGrasslands: 1,
}

hiddenBiomeOnly = {'zygarde-10': "Hollow World",
                   'brute-bonnet': "Hollow World",
                   'sandy-shocks': "Hollow World",
                   'slither-wing': "Hollow World",
                   'nihilego': "Mirror Zone",
                   'aerodactyl': "Hollow World",
                   'lileep': "Hollow World",
                   'anorith': "Hollow World",
                   'omanyte': "Hollow World",
                   'kabuto': "Hollow World",
                   'tirtouga': "Hollow World",
                   'archen': "Hollow World",
                   'cranidos': "Hollow World",
                   'heracross': "Tangled Nest... late in the season",
                   'nymble': "Tangled Nest... late in the season"}

TaxiRoutes = {
    "16,4": ["18,10"],
    "29,6": ["28,9", "22,10"],
    "28,9": ["29,6", "22,10", "33,14"],
    "18,10": ["16,4", "22,10", "11,14", "16,16"],
    "22,10": ["29,6", "28,9", "18,10", "33,14"],
    "11,14": ["18,10"],
    "33,14": ["28,9", "22,10"],
    "16,16": ["18,10"]
}

Flyways = {
    "29,6": ["27,8"],
    "27,8": ["29,6"],
    "22,10": ["25,10", "19,12"],
    "25,10": ["22,10"],
    "27,10": ["27,13"],
    "19,12": ["22,10"],
    "9,13": ["11,14"],
    "27,13": ["27,10"],
    "11,14": ["9,13"],
    "17,14": ["16,16"],
    "16,16": ["17,14"]
}

Ferries = {
    "16,4": ["29,6"],
    "29,6": ["16,4"],
    "9,13": ["11,14"],
    "11,14": ["9,13", "16,16"],
    "33,14": ["16,16"],
    "16,16": ["11,14", "33,14"]
}

SurveyChances = {}
AltSurveyChances = {}
FishingChances = {}
EventFishingChances = {}

SearchTable = {}
CatchRates: dict[Terrain, dict[str, int]] = {}
AltCatchRates: dict[Terrain, dict[str, int]] = {}

MoveNameMap = {}
