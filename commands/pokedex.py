from interactions import Embed

from coreclasses.GameState import GameState
from coreclasses.Pokemon import SpeciesMap
from enums.messages import ReturnField
from enums.pokemon import MoveSource
from enums.world import Terrain
from info.pokemon import MoveNameMap
from info.world import AltCatchRates, CatchRates
from utils.message_utils import clean_and_split, error_embed
from utils.user import isAdmin

def getCatchRate(species: str, biome: Terrain) -> int:
    gameState = GameState.load()
    if gameState.bugContestComplete:
        return AltCatchRates[biome][species]
    return CatchRates[biome][species]

def pokedex_backend(species: str):
    if species not in SpeciesMap:
        return error_embed(f"No results found in the Pokedex for {species}.")
    speciesData = SpeciesMap[species]
    speciesBiomes = GameState.load().pokemonBiomes(species)

    typeString = "/".join([t.value for t in speciesData.types])
    dexEmbed = Embed(title=speciesData.displayName,
                     description=f"{typeString} Pokemon")
    dexEmbed.set_thumbnail(speciesData.defaultSprite)

    biomeInfo = []
    for biome in speciesBiomes:
        if biome == Terrain.ExcavationSite:
            biomeInfo.append(biome.value)
            continue
        catchRate = getCatchRate(species, biome)
        biomeInfo.append(f"{biome.value} (Catch Rate: {catchRate})")
    biomeString = ("\n".join(biomeInfo)
                   if speciesBiomes
                   else "No locations reported")
    dexEmbed.add_field("Known Locations", biomeString)

    if speciesData.evolvesFrom:
        dexEmbed.add_field("Evolves From",
                           SpeciesMap[speciesData.evolvesFrom].displayName)
    if speciesData.evolutions:
        evoStr = "\n".join([(f"{SpeciesMap[e.evolves_into].displayName} "
                             f"({e.getShortDisplayString()})")
                            for e in speciesData.evolutions])
        dexEmbed.add_field("Evolves Into", evoStr)

    if speciesData.rideTypes:
        rideStr = ", ".join([r.name for r in speciesData.rideTypes])
        dexEmbed.add_field("Utility", rideStr)

    stats = "\n".join([f"{s.value}: {v}" for s, v in speciesData.stats.items()])
    dexEmbed.add_field("Stats", stats)

    weightStr = str(speciesData.weight)
    weight = weightStr[:-1] + "." + weightStr[-1] + " kg"
    if weight[0] == ".":
        weight = f"0{weight}"
    dexEmbed.add_field("Weight", weight)

    # Move method priority:
    # LevelUp/LevelOneOf
    # Evolution
    # Form Change
    # Remembered
    # Egg
    # Tutor
    # TM
    priorityKey = {
        MoveSource.Level: 0,
        MoveSource.LevelOneOf: 0,
        MoveSource.Evolution: 1,
        MoveSource.FormChange: 2,
        MoveSource.Remembered: 3,
        MoveSource.Egg: 4,
        MoveSource.Tutor: 5,
        MoveSource.TM: 6
    }
    moveLists = [[], [], [], [], [], [], []]
    moveSets = [set(), set(), set(), set(), set(), set(), set()]

    for move in speciesData.moves:
        listIndex = priorityKey[move.move_learn_method]
        moveLists[listIndex].append(move)
        moveSets[listIndex].add(move.name)

    finalLists = [
        moveLists[0],
        moveLists[1],
        moveLists[2],
        moveLists[3],
        moveLists[4],
        moveLists[5],
        []
    ]
    # Filter out TM moves that exist in higher-priority groups.
    for move in moveLists[6]:
        moveFound = False
        for j in range(6):
            if move.name in moveSets[j]:
                moveFound = True
                break
        if moveFound:
            continue
        finalLists[6].append(move)
    # Now construct the actual move lists.
    if finalLists[0]:
        # Sort the moves by name.
        sortedMoves = sorted(finalLists[0], key=lambda m: m.name)
        # Sort the moves by level.
        sortedMoves = sorted(sortedMoves, key=lambda m: m.level_learned_at)
        chooseOne = " (choose one)"
        noChooseOne = ""
        moveString = "\n".join([(f"Level {m.level_learned_at}"
                                 f"{chooseOne if m.move_learn_method == MoveSource.LevelOneOf else noChooseOne}"
                                 f": {MoveNameMap[m.name]}")
                                for m in sortedMoves])
        dexEmbed.add_field("Level-Up Moves", moveString)
    # Do the remaining move lists.
    listNameKey = {
        1: "Evolution",
        2: "Form Change",
        3: "Remembered",
        4: "Egg",
        5: "Tutor",
        6: "TM"
    }
    for i in range(1,7):
        if not finalLists[i]:
            continue
        # Sort the moves by name.
        sortedMoves = sorted(finalLists[i], key=lambda m: m.name)
        moveString = "\n".join([MoveNameMap[m.name] for m in sortedMoves])
        dexEmbed.add_field(f"{listNameKey[i]} Moves", moveString)

    return {
        ReturnField.Embeds: [dexEmbed]
    }

def allpokemon4autocomplete(userid: str):
    listUnsearchable = isAdmin(userid)
    gameState = GameState.load()
    options = []
    for species, speciesData in SpeciesMap.items():
        if not listUnsearchable and speciesData.unsearchable:
            baseForm = speciesData.getBaseForm()
            if not gameState.isPokemonInPokedex(baseForm.name):
                continue
        name = speciesData.displayName
        if "-reward" in species:
            name += " (Reward)"
        value = species
        match_words = clean_and_split(name)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options
