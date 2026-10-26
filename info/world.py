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

HiddenBiomes = {
    "Tangled Nest": "24,2-h",
    "Mirror Zone": "21,6-h",
    "Ascendant Plane": "14,7-h",
    "Boneyard": "18,10-h",
    "Hidden Realm": "23,11-h",
    "Hollow World": "24,15-h"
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

UniqueCatches = {
    "zygarde-10": ("As you search the Hollow World, your eyes come across a creature that makes your hair stand on end. A canine being, made of green and black hexagons, is staring at you. Staring _into_ you.\n\n"
                   "You feel the weight of the world, the weight of history, suddenly land on your chest. You've never seen this creature before, but you somehow understand its importance. You freeze in place as the being sizes you up.\n\n"
                   "The canine eventually gives you a curt nod, and bounds off, looking back to see if you follow.\n\n"
                   "You don't know what test you were just given, but somehow, you passed. You have been given the blessing of this creature, and everything it represents.\n\n"
                   "You, and you alone, may `/catch` Zygarde."),
    "nihilego": ("As you search the Mirror Zone, "
                 "\u0258\u027f\u03c5\u0248\u0252\u0258\u027f\u0254 \u0258\u0248i\u029cw ,\u0258\u03f1n\u0252\u027f\u0248\u01a8 \u0252"
                 " floats across the edge of your vision.\n\n"
                 "Taking a closer look, you spot something resembling a "
                 "\u029c\u01a8i\u0287\u03b3ll\u0258\u012f \u03f1ni\u03b3l\u0287"
                 ", with stars adorning its "
                 "m\u03c5in\u0252\u027f\u0254 \u0248n\u0258\u0254\u03c5l\u01a8n\u0252\u027f\u0248"
                 ". The creature seems vaguely dangerous, somewhat curious - but more than anything else, it feels "
                 "\u03f1no\u027fw"
                 ".\n\n"
                 "Something about this creature, though you aren't sure what, tells you that it is not of this world.\n\n"
                 "You don't have long to study it before it begins "
                 "\u0258\u0254\u0252lq ni \u03f1ninniq\u01a8"
                 ", and in "
                 "\u0248\u029c\u03f1il \u0287o \u029c\u01a8\u0252l\u0287 \u0252"
                 ", the creature vanishes - though not entirely. As your eyes adjust to the Refractions, you can see a faint trail of energy in the air. Should you dare to follow it, you know what "
                 ".bn\u0258 \u0258\u029c\u0248 \u0248\u0252 \u03c5o\u03b3 \u01a8\u0248i\u0252w\u0252"
                 "\n\n"
                 "You, and you alone, may `/catch` "
                 "o\u03f1\u0258li\u029ci\u0418"
                 "."),
    "brute-bonnet": ("As you venture deeper into the Hollow World, the walls slowly turn green with thick, heavy moss. You reach out to touch it, but the feel of it under your fingers causes your hand to recoil. It's almost as if the moss was feeling you in return.\n\n"
                     "Soon, the moss spreads to cover the ceiling, and after that, the floor. As you step carefully, feeling the moss squish under your feet, the cave opens up into a large, green chamber. Moss covers every surface, with plentiful mushrooms dotting the points where the floor and wall meet.\n\n"
                     "In the center sits a Pokemon, looking like a more monstrous version of an Amoongus. The symbol on its parasol-like head, and its shield-like hands, clearly resembles a Poke Ball. You don't have time to appreciate the moss hanging from its head before it spots you, diving into the moss and out of sight.\n\n"
                     "The creature may think itself hidden, but you've never been more focused in your life. You've seen the subtle difference between the normal moss and this Pokemon's moss. You could pick it out anytime you wanted. The game is afoot. The chase is on.\n\n"
                     "You, and you alone, may `/catch` Brute Bonnet."),
    "slither-wing": ("As you search the Hollow World, you come across a large, circular chamber, with a fuzzy, orange-and-white lump in the center. Taking a step forward, you hear and feel crunching under your feet. Looking down, then around, you realize that you are standing in the center of a giant nest.\n\n"
                     "As the orange-and-white lump rises onto two legs, it occurs to you just whose nest you have disturbed.\n\n"
                     "Six large, orange wings unfurl before beating once in your direction. A powerful gust of wind knocks you off of your feet and onto your back, and it takes you a moment to get back up. As you rise, you find the creature is nowhere to be seen - likely fled into one of the five corridors behind the nest.\n\n"
                     "The creature may have thought it was making a stealthy retreat, but in its haste it has made a critical mistake. Of the five paths before you, only one has a nearly-invisible trail of down on the floor and walls. The creature is yours to find, should you choose to pursue it.\n\n"
                     "You, and you alone, may `/catch` Slither Wing."),
    "sandy-shocks": ("As you explore the Hollow World, the brown, rocky walls give way to black. You reach out to touch it, but you recoil as it reaches right back. The wall is hard, cold, and unusually smooth under your skin - almost metallic.\n\n"
                     "Further in, you discover a large chamber coated in the black iron ore, with three large lumps in the center. You take a few nervous steps closer, only for the lumps to emit an ear-splitting shriek.\n\n"
                     "You cover your ears to block out the noise as the lumps rise, shedding most of the iron ore to reveal a creature that looks somewhat like a Magneton, but different. Rougher. Almost primeval, with iron ore marking up its eyes and forming what looks like wild tufts of hair on its body.\n\n"
                     "The creature flings the ore at you, and you quickly dodge to the side. When you look back, the being is gone. With a sigh, you open up your explorer kit, only to find your compass no longer pointing north, but further into the Hollow World - almost certainly at the creature.\n\n"
                     "You, and you alone, may `/catch` Sandy Shocks.")
}

# This maps weight to coin rewards.
AnglerCoinRewards = {
    0.0: 1,
    10.0: 2,
    25.0: 3,
    50.0: 4,
    80.0: 6,
    150.0: 9,
    300.0: 14
}

SurveyChances = {}
AltSurveyChances = {}
FishingChances = {}
EventFishingChances = {}

SearchTable = {}
AltInvestigateSearchTable = {}

CatchRates: dict[Terrain, dict[str, int]] = {}
AltCatchRates: dict[Terrain, dict[str, int]] = {}
