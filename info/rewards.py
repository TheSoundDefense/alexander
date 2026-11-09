from coreclasses.Item import BikeVoucher, CompetitiveItemVoucher
from enums.items import VoucherType, Badge
from enums.pokemon import EnergyType


dexCompletionGoals = {40: 0, 80: 1, 120: 2, 160: 3, 200: 4, 240: 5, 280: 6, 320: 7, 360: 8}


dexRewardMessages = {0: "Running shoes for enhanced mobility (+1 movement per turn)",
                     1: "A fishing rod for aid in surveying aquatic biomes",
                     2: "A bicycle for enhanced mobility",
                     3: "A Soothe Bell for aid in befriending pokemon",
                     4: "A one-time-use voucher to upgrade your bicycle to an Acro or Mach model (use `/voucher`)",
                     5: "An improved fishing rod for aid in further surveying aquatic biomes",
                     6: "A toolkit for aid in crafting (+1 items per crafting action)",
                     7: "An expansion to your basic taxi subsidy voucher (+1 free taxi ride per turn)",
                     8: "A top-of-the-line Rotom-powered agenda (+1 basic action per turn)"}


badge3_reward_pkmn = {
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
    EnergyType.Fairy: ['snubbull', 'mawile', 'spritzee']
}


badge3_utility_pkmn = {
    Badge.Morgan: 'golurk',
    Badge.Frederick: 'golisopod',
    Badge.Antonio: 'feraligatr',
    Badge.Florence: 'azumarill',
    Badge.Ivan: 'eelektross',
    Badge.Eloise: 'solrock',
    Badge.Callum: 'houndoom',
    Badge.Daphne: 'mantine'
}


profession_lv2_reward_pkmn = {
    EnergyType.Normal: ['whismur', 'zigzagoon', 'bidoof'],
    EnergyType.Fighting: ['crabrawler', 'clobbopus', 'poliwag-reward'],
    EnergyType.Flying: ['doduo', 'pikipek', 'natu'],
    EnergyType.Poison: ['bellsprout', 'nidoran-purple', 'grimer'],
    EnergyType.Ground: ['sandshrew', 'yamask-galar', 'cubone-reward'],
    EnergyType.Rock: ['geodude-alola', 'slugma', 'anorith'],
    EnergyType.Bug: ['blipbug', 'sewaddle', 'surskit'],
    EnergyType.Ghost: ['duskull', 'drifloon', 'sandygast'],
    EnergyType.Steel: ['meowth-galar', 'burmy-reward', 'stunfisk-galar'],
    EnergyType.Fire: ['pansear', 'ponyta', 'numel'],
    EnergyType.Water: ['lotad', 'wailmer', 'panpour'],
    EnergyType.Grass: ['fomantis', 'pansage', 'hoppip'],
    EnergyType.Electric: ['mareep', 'yamper', 'chinchou'],
    EnergyType.Psychic: ['munna', 'chingling', 'ponyta-galar'],
    EnergyType.Ice: ['seel', 'bergmite', 'snorunt'],
    EnergyType.Dragon: ['exeggcute-reward', 'swablu', 'noibat'],
    EnergyType.Dark: ['houndour', 'poochyena', 'purrloin'],
    EnergyType.Fairy: ['swirlix', 'milcery', 'mime-jr-reward']
}


vouchers = {
    VoucherType.Bike: BikeVoucher,
    VoucherType.CompetitiveItem: CompetitiveItemVoucher
}