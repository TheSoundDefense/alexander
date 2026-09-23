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

dexCompletionGoals = {40: 0, 80: 1, 120: 2, 160: 3, 200: 4, 240: 5, 280: 6, 320: 7, 360: 8}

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

SurveyChances = {}
AltSurveyChances = {}
FishingChances = {}
EventFishingChances = {}

SearchTable = {}
