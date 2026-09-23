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
        'types': [EnergyType.Bug, EnergyType.Flying],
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
        'leader': "Florence",
        'city': "Lysen",
        'types': [EnergyType.Water, EnergyType.Fairy],
        'minorType': EnergyType.Normal},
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
            'plushie': Plushie.Treeko,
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
            'plushie': Plushie.Chikorita,
            'achievement': "Used a water-type pokemon"},
        'plushie2': {
            'plushie': Plushie.Popplio,
            'achievement': "Used a two-turn move"},
        'plushie3': {
            'plushie': Plushie.Quaxly,
            'achievement': "Inflicted a status on a gym pokemon (not paralysis)"}
    }
}



badge_lv3_reward_pkmn = {
    EnergyType.Normal: ['kecleon', 'oranguru', 'audino'],
    EnergyType.Fighting: ['mankey', 'shroomish', 'mienfoo'],
    EnergyType.Flying: ['mantyke', 'oricorio', 'chatot'],
    EnergyType.Poison: ['quilfish', 'trubbish', 'toxel'],
    EnergyType.Ground: ['phanpy', 'diglett-alola', 'stunfisk'],
    EnergyType.Rock: ['bonsly', 'chewtle', 'stonjourner'],
    EnergyType.Bug: ['shelmet', 'volbeat', 'pineco'],
    EnergyType.Ghost: ['yamask', 'corsola-galar', 'dhelmise'],
    EnergyType.Steel: ['onix', 'togedemaru', 'cufant'],
    EnergyType.Fire: ['heatmor', 'salandit', 'sizzlipede'],
    EnergyType.Water: ['krabby', 'cramorant', 'barboach'],
    EnergyType.Grass: ['maractus', 'gossifleur', 'deerling'],
    EnergyType.Electric: ['voltorb-hisui', 'emolga', 'pachirisu'],
    EnergyType.Psychic: ['staryu', 'girafarig', 'baltoy'],
    EnergyType.Ice: ['snom', 'sandshrew-alola', 'lapras'],
    EnergyType.Dragon: ['applin', 'skrelp', 'drampa'],
    EnergyType.Dark: ['stunky', 'carvanha', 'nickit'],
    EnergyType.Fairy: ['snubbul', 'mawile', 'spritzee']
}


profession_lv2_reward_pkmn = {
    EnergyType.Normal: ['whismur', 'zigzagoon', 'bidoof'],
    EnergyType.Fighting: ['crabbrawler', 'clobbopus', 'poliwag'],
    EnergyType.Flying: ['doduo', 'pikipek', 'natu'],
    EnergyType.Poison: ['bellsprout', 'nidoran-purple', 'grimer'],
    EnergyType.Ground: ['sandshrew', 'yamask-galar', 'cubone'],
    EnergyType.Rock: ['geodude-alola', 'slugma', 'anorith'],
    EnergyType.Bug: ['blipbug', 'sewaddle', 'surskit'],
    EnergyType.Ghost: ['duskull', 'drifloon', 'sandyghast'],
    EnergyType.Steel: ['meowth-galar', 'burmy', 'stunfisk-galar'],
    EnergyType.Fire: ['pansear', 'ponyta', 'numel'],
    EnergyType.Water: ['lotad', 'wailmer', 'panpour'],
    EnergyType.Grass: ['fomantis', 'pansage', 'hoppip'],
    EnergyType.Electric: ['mareep', 'yamper', 'chinchou'],
    EnergyType.Psychic: ['munna', 'chingling', 'ponyta-galar'],
    EnergyType.Ice: ['seel', 'bergmite', 'snorunt'],
    EnergyType.Dragon: ['exeggcute', 'swablu', 'noibat'],
    EnergyType.Dark: ['houndour', 'poochyena', 'purrloin'],
    EnergyType.Fairy: ['swirlix', 'milcery', 'mime-jr']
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
