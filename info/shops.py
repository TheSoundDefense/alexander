from coreclasses.Item import ItemCatalog
from enums.items import Shop
from enums.player import Currency

card_shop = {}

fishing_shop = {}

bug_shop = {}

fossil_shop = {}

fishing_shop_onlyOne = []

bug_shop_onlyOne = []

fossil_shop_onlyOne = []

ace_shop_limited = {
    'heart-scale': 5
}

fishing_shop_untradeables = [
    'heavy-duty-boots'
]

bug_shop_untradeables = [
    'heavy-duty-boots',
    'black-sludge'
]

fossil_shop_untradeables = [
    'rocky-helmet',
    'safety-goggles',
    'helix-fossil',
    'dome-fossil',
    'old-amber',
    'root-fossil',
    'claw-fossil',
    'skull-fossil',
    'armor-fossil',
    'cover-fossil',
    'plume-fossil',
    'fossilized-bird',
    'fossilized-fish',
    'fossilized-drake',
    'fossilized-dino'
]

item_shop_list = [
    'destiny-knot',
    'metal-powder',
    'quick-powder',
    'iron-ball',
    'mental-herb',
    'grip-claw',
    'ability-shield',
    'lagging-tail',
    'full-incense',
    'shell-bell',
    'sticky-barb',
    'mirror-herb',
    'protective-pads',
    'ring-target',
    'blunder-policy',
    'eject-button',
    'eject-pack',
    'wide-lens',
    'luminous-moss',
    'room-service',
    'white-herb',
    'red-card',
    'light-clay',
    'poke-ball',
    't1-tm-disc',
    't2-tm-disc',
    't3-tm-disc',
    't4-tm-disc',
    't5-tm-disc',
    'air-balloon',
    'power-herb',
    'covert-cloak',
    'throat-spray',
    'eviolite',
    'loaded-dice',
    'weakness-policy',
    'choice-scarf',
    'lucky-punch',
    'metronome',
    'punching-glove',
    'razor-claw',
    'scope-lens',
    'muscle-band',
    'wise-glasses',
    'expert-belt',
    'misty-seed',
    'psychic-seed',
    'electric-seed',
    'grassy-seed',
    'absorb-bulb',
    'cell-battery',
    'snowball']

wilds_shop_list = [
    'apricorn',
    'tumblestone',
    'black-tumblestone',
    'pink-chunk',
    'iron-chunk',
    'light-chunk',
    'sky-chunk',
    'tiny-chunk',
    'heavy-chunk',
    'wet-chunk',
    'normal-shard',
    'fighting-shard',
    'flying-shard',
    'poison-shard',
    'ground-shard',
    'rock-shard',
    'bug-shard',
    'ghost-shard',
    'steel-shard',
    'fire-shard',
    'water-shard',
    'grass-shard',
    'electric-shard',
    'psychic-shard',
    'ice-shard',
    'dragon-shard',
    'dark-shard',
    'fairy-shard',
    'support-shard',
    'fire-stone',
    'water-stone',
    'thunder-stone',
    'leaf-stone',
    'moon-stone',
    'sun-stone',
    'shiny-stone',
    'dusk-stone',
    'dawn-stone',
    'ice-stone',
    'black-augurite',
    'galarica-cuff',
    'galarica-wreath',
    'deep-sea-scale',
    'deep-sea-tooth',
    'dubious-disc',
    'kings-rock',
    'metal-alloy',
    'razor-claw',
    'razor-fang',
    'upgrade',
    'sweet-heart',
    'thorns',
    'energy-powder',
    'weakening-powder',
    'strengthening-powder',
    'power-powder',
    'bracing-powder',
    'fleeting-powder',
    'striking-powder',
    'lucky-powder',
    'strength-balm',
    'adrenaline-balm',
    'antidote-balm',
    'soothing-balm',
    'boiling-balm',
    'clearing-balm',
    'heating-balm',
    'grounding-balm',
    'burning-balm',
    'shocking-balm',
    'smothering-balm',
    'ephemeral-balm',
    'freezing-balm',
    'advanced-balm',
    'wet-balm',
    't1-tm-disc',
    't2-tm-disc',
    't3-tm-disc',
    't4-tm-disc',
    't5-tm-disc',]

item_shop = {}

wilds_shop = {}

ace_shop = {}

shopInventory = {
    Shop.Item: item_shop,
    Shop.Wilds: wilds_shop,
    Shop.Card: card_shop,
    Shop.Fishing: fishing_shop,
    Shop.Bug: bug_shop,
    Shop.Fossil: fossil_shop,
    Shop.Ace: ace_shop
}

shopCurrency = {
    Shop.Item: Currency.LeaguePoints,
    Shop.Wilds: Currency.WildsPoints,
    Shop.Card: Currency.LeaguePoints,
    Shop.Fishing: Currency.AnglerCoins,
    Shop.Bug: Currency.BugCatcherPoints,
    Shop.Fossil: Currency.ArchaeologicalCredit,
    Shop.Ace: Currency.LeaguePoints
}

shopUniqueList = {
    Shop.Fishing: fishing_shop_onlyOne,
    Shop.Bug: bug_shop_onlyOne,
    Shop.Fossil: fossil_shop_onlyOne
}

shopUntradeablesList = {
    Shop.Fishing: fishing_shop_untradeables,
    Shop.Bug: bug_shop_untradeables,
    Shop.Fossil: fossil_shop_untradeables
}

shopLimitedList = {
    Shop.Ace: ace_shop_limited
}

basic_ex_cards = [
    'Chansey ex',
    'Electabuzz ex',
    'Hitmonchan ex',
    'Lapras ex',
    'Magmar ex',
    'Mewtwo ex',
    'Scyther ex',
    'Sneasel ex',
    'Aggron ex',
    'Latias ex',
    'Latios ex',
    'Rayquaza ex',
    'Entei ex',
    'Raikou ex',
    'Suicune ex',
    'Groudon ex',
    'Kyogre ex',
    'Regirock ex',
    'Regice ex',
    'Registeel ex',
    'Mr. Mime ex',
    'Snorlax ex',
    'Absol ex',
    'Skarmory ex',
    'Great Tusk ex',
    'Iron Treads ex',
    'Pikachu ex',
    'Dedenne ex',
    'Squawkabilly ex',
    'Esicue ex',
    'Kangaskhan ex',
    'Jynx ex',
    'Iron Valiant ex',
    'Sandy Shocks ex',
    'Roaring Moon ex',
    'Bombirdier ex',
    'Iron Hands ex',
    'Iron Leaves ex',
    'Gouging Fire ex',
    'Walking Wake ex',
    'Iron Crown ex',
    'Iron Boulder ex',
    'Raging Bolt ex',
    'Iron Thorns ex',
    'Scream Tail ex',
    'Bloodmoon Ursaluna ex',
    'Orthworm ex',
    'Durant ex',
    'Tatsugiri ex',
    'Cyclizar ex',
    'Flamigo ex',
    'Eevee ex',
    'Veluza ex',
    'Clefairy ex',
    'Mimikyu ex',
    'Dondozo ex',
    'Bouffalant ex',
    'Pincurchin ex',
    'Oricorio ex',
    'Rotom ex',
    'Voltorb ex',
    'Stunfisk ex',
    'Togedemaru ex',
    'Zangoose ex',
    'Sprigatito ex',
    'Meowth ex',
    'Morpeko ex',
    'Fuecoco ex',
    'Wishiwashi ex'
]
