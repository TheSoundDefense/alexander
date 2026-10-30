from enums.items import Badge, Plushie
from enums.pokemon import EnergyType

badge_info = {
    Badge.Morgan: {
        'name': Badge.Morgan.value,
        'leader': "Morgan",
        'city': "Halley Town",
        'types': [EnergyType.Ghost, EnergyType.Ice],
        'minorType': EnergyType.Steel},

    Badge.Daphne: {
        'name': Badge.Daphne.value,
        'leader': "Daphne",
        'city': "Split Peaks",
        'types': [EnergyType.Grass, EnergyType.Flying],
        'minorType': EnergyType.Normal},

    Badge.Frederick: {
        'name': Badge.Frederick.value,
        'leader': "Frederick",
        'city': "Whiterock",
        'types': [EnergyType.Bug, EnergyType.Water],
        'minorType': EnergyType.Poison},

    Badge.Antonio: {
        'name': Badge.Antonio.value,
        'leader': "Antonio",
        'city': "Torne",
        'types': [EnergyType.Dragon, EnergyType.Ground],
        'minorType': EnergyType.Fire},

    Badge.Ivan: {
        'name': Badge.Ivan.value,
        'leader': "Ivan",
        'city': "Breenth",
        'types': [EnergyType.Rock, EnergyType.Electric],
        'minorType': EnergyType.Steel},

    Badge.Eloise: {
        'name': Badge.Eloise.value,
        'leader': "Eloise",
        'city': "Emerald City",
        'types': [EnergyType.Ghost, EnergyType.Psychic],
        'minorType': EnergyType.Fire},

    Badge.Callum: {
        'name': Badge.Callum.value,
        'leader': "Callum",
        'city': "Azur City",
        'types': [EnergyType.Dark, EnergyType.Fighting],
        'minorType': EnergyType.Poison},

    Badge.Florence: {
        'name': Badge.Florence.value,
        'leader': "Cora",
        'city': "Lysen",
        'types': [EnergyType.Water, EnergyType.Fairy],
        'minorType': EnergyType.Normal},
}

cities_to_badges = {
    "18,10": Badge.Morgan,
    "22,10": Badge.Daphne,
    "16,4": Badge.Frederick,
    "11,14": Badge.Antonio,
    "33,14": Badge.Ivan,
    "28,9": Badge.Eloise,
    "29,6": Badge.Callum,
    "16,16": Badge.Florence
}

plushie_dict = {
    Badge.Morgan:{
        'plushie1': {
            'plushie': Plushie.Fuecoco,
            'achievement': "Changed or interacted with the weather or terrain"},
        'plushie2': {
            'plushie': Plushie.Rowlet,
            'achievement': "Didn't switch into a sacrifice"},
        'plushie3': {
            'plushie': Plushie.Piplup,
            'achievement': "(unlisted) Survived the timer or beat Morgan's final pokemon"}
    },
    Badge.Daphne:{
        'plushie1': {
            'plushie': Plushie.Turtwig,
            'achievement': "Recovered a total of 100*[badge#/2]% HP"},
        'plushie2': {
            'plushie': Plushie.Chespin,
            'achievement': "Used a move that only supports another pokemon"},
        'plushie3': {
            'plushie': Plushie.Snivy,
            'achievement': "Did not use Covet, Incinerate, Knock Off, or Thief"}
    },
    Badge.Frederick:{
        'plushie1': {
            'plushie': Plushie.Mudkip,
            'achievement': "Won with a pokemon that evolves by level-up at/under lv15"},
        'plushie2': {
            'plushie': Plushie.Sobble,
            'achievement': "Did not give themselves a positive stat stage"},
        'plushie3': {
            'plushie': Plushie.Froakie,
            'achievement': "Did not use any consumable items"}
    },
    Badge.Antonio:{
        'plushie1': {
            'plushie': Plushie.Treecko,
            'achievement': "KOed a gym pokemon that had an offensive type advantage"},
        'plushie2': {
            'plushie': Plushie.Totodile,
            'achievement': "Got a KO with a pokemon that had set up"},
        'plushie3': {
            'plushie': Plushie.Charmander,
            'achievement': "KOed a pokemon at a higher evolution stage"}
    },
    Badge.Ivan:{
        'plushie1': {
            'plushie': Plushie.Grookey,
            'achievement': "Didn't use ground type moves"},
        'plushie2': {
            'plushie': Plushie.Scorbunny,
            'achievement': "Brought a pokemon weak to rock/electric"},
        'plushie3': {
            'plushie': Plushie.Sprigatito,
            'achievement': "Used a Berry Juice"}
    },
    Badge.Eloise:{
        'plushie1': {
            'plushie': Plushie.Oshawott,
            'achievement': "Landed a SE move (not ghost or dark) on a (ally-)switch"},
        'plushie2': {
            'plushie': Plushie.Fennekin,
            'achievement': "Used a move to interact with a held item"},
        'plushie3': {
            'plushie': Plushie.Cyndaquil,
            'achievement': "Got a KO with a status effect or move"}
    },
    Badge.Callum:{
        'plushie1': {
            'plushie': Plushie.Torchic,
            'achievement': "Ended with exactly 1 boost more than leader team"},
        'plushie2': {
            'plushie': Plushie.Tepig,
            'achievement': "Used a recoil move and didn't faint"},
        'plushie3': {
            'plushie': Plushie.Litten,
            'achievement': "Resisted a strong move with a swap"}
    },
    Badge.Florence:{
        'plushie1': {
            'plushie': Plushie.Quaxly,
            'achievement': "Used a water-type move"},
        'plushie2': {
            'plushie': Plushie.Chikorita,
            'achievement': "Every pokemon on both teams used a move"},
        'plushie3': {
            'plushie': Plushie.Popplio,
            'achievement': "Inflicted a status on a gym pokemon (not paralysis)"}
    }
}

badge_level_caps = {
    1: 14,
    2: 21,
    3: 27,
    4: 33,
    5: 39,
    6: 45,
    7: 52,
    8: 59
}

badge_usable_pokemon = {
    1: 2,
    2: 2,
    3: 3,
    4: 3,
    5: 4,
    6: 5,
    7: 6,
    8: 6
}
