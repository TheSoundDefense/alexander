from math import ceil
from random import choices, randint, random

from interactions import Embed, spread_to_rows

from coreclasses.Action import ExcavateAction, ExcavateTradeAction
from coreclasses.GameState import GameState
from coreclasses.Item import ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import Pokemon, SpeciesMap
from coreclasses.Tile import Tile
from enums.actions import ActionType
from enums.items import ItemType
from enums.messages import CardType, ReturnField
from enums.pokemon import EnergyType, PkmnRegStatus
from enums.world import Terrain
from info.state_files import GAME_STATE_FILE
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.easy_button import build_easy_button
from utils.ez_modal import ModalBuilder
from utils.locks import GetStateLock
from utils.message_utils import clean_and_split, error_embed, format_list_with_and, unreachable_code_embed

tradeableItems = {
    "damp-rock": 15,
    "heat-rock": 15,
    "icy-rock": 15,
    "smooth-rock": 15,
    "anc-fire-stone": 8,
    "anc-water-stone": 8,
    "anc-thunder-stone": 8,
    "anc-leaf-stone": 8,
    "anc-moon-stone": 8,
    "anc-sun-stone": 8,
    "anc-shiny-stone": 8,
    "anc-dusk-stone": 8,
    "anc-dawn-stone": 8,
    "anc-ice-stone": 8,
    "inc-blank-plate": 3,
    "inc-fist-plate": 3,
    "inc-sky-plate": 3,
    "inc-toxic-plate": 3,
    "inc-earth-plate": 3,
    "inc-stone-plate": 3,
    "inc-insect-plate": 3,
    "inc-spooky-plate": 3,
    "inc-iron-plate": 3,
    "inc-flame-plate": 3,
    "inc-splash-plate": 3,
    "inc-meadow-plate": 3,
    "inc-zap-plate": 3,
    "inc-mind-plate": 3,
    "inc-icicle-plate": 3,
    "inc-draco-plate": 3,
    "inc-dread-plate": 3,
    "inc-pixie-plate": 3,
    "red-fragment": 1,
    "green-fragment": 1,
    "yellow-fragment": 1,
    "blue-fragment": 1,
    "antique": 10,
    "helix-fossil": 21,
    "dome-fossil": 21,
    "old-amber": 21,
    "root-fossil": 21,
    "claw-fossil": 21,
    "skull-fossil": 21,
    "armor-fossil": 21,
    "cover-fossil": 21,
    "plume-fossil": 21,
    "fossilized-bird": 21,
    "fossilized-fish": 21,
    "fossilized-drake": 21,
    "fossilized-dino": 21
}

fragments = [
    "red-fragment",
    "green-fragment",
    "yellow-fragment",
    "blue-fragment"
]

ancientStones = [
    "anc-fire-stone",
    "anc-water-stone",
    "anc-thunder-stone",
    "anc-leaf-stone",
    "anc-moon-stone",
    "anc-sun-stone",
    "anc-shiny-stone",
    "anc-dusk-stone",
    "anc-dawn-stone",
    "anc-ice-stone"
]

incompletePlates = [
    "inc-blank-plate",
    "inc-fist-plate",
    "inc-sky-plate",
    "inc-toxic-plate",
    "inc-earth-plate",
    "inc-stone-plate",
    "inc-insect-plate",
    "inc-spooky-plate",
    "inc-iron-plate",
    "inc-flame-plate",
    "inc-splash-plate",
    "inc-meadow-plate",
    "inc-zap-plate",
    "inc-mind-plate",
    "inc-icicle-plate",
    "inc-draco-plate",
    "inc-dread-plate",
    "inc-pixie-plate"
]

weatherRocks = [
    "damp-rock",
    "heat-rock",
    "icy-rock",
    "smooth-rock"
]

fossils = {
    "31,2": ["helix-fossil", "dome-fossil", "old-amber"],
    "12,3": ["root-fossil", "claw-fossil"],
    "17,17": ["skull-fossil", "armor-fossil"],
    "30,16": ["cover-fossil", "plume-fossil"],
    "21,11": ["fossilized-bird", "fossilized-fish", "fossilized-drake", "fossilized-dino"]
}

antiques = [
    "Chipped Teapots",
    "Ancient Arrowhead",
    "Jade Teacup",
    "500 Ancient Coins"
]

pokemonItems = {
    "Broken Ceramic Doll": "golett",
    "Shattered Mask": "yamask-galar",
    "Intact Mask": "yamask",
    "Tarnished Disk": "bronzor",
    "Odd Keystone": "spiritomb",
    "Weird Artifact": "elgyem",
    "Submerged Carapace": "relicanth"
}

searchTable: dict[str, tuple[list | dict, float]] = {
    "fragments": (fragments, 0.51),
    "ancientStones": (ancientStones, 0.08),
    "incompletePlates": (incompletePlates, 0.2),
    "antiques": (antiques, 0.05),
    "weatherRocks": (weatherRocks, 0.06),
    "pokemonItems": (pokemonItems, 0.1)
}

def getBonuses(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    explorerLevel = currentPlayer.explorerLevel
    bonusPoints = 0
    if explorerLevel >= 2:
        bonusPoints += 1
    if explorerLevel >= 3:
        bonusPoints += 1
    if explorerLevel >= 5:
        bonusPoints += 3
    if explorerLevel >= 6:
        bonusPoints += 1

    return bonusPoints

def getExcavatedItemList():
    roll = random()
    runningSum = 0.0
    for category, searchInfo in searchTable.items():
        chance = searchInfo[1]
        runningSum += chance
        if roll <= runningSum:
            return category
    # If we get here, a precision-related error likely happened.
    # Return the final list.
    return "pokemonItems"

def getRolledItems(itemList: list[str], quantity: int) -> list[str]:
    return choices(itemList, k=quantity)

def isFreeAction(player: BasePlayer, profession: bool):
    if profession:
        return False
    for action in player.queuedActions:
        if isinstance(action, ExcavateAction) and action.freeAction:
            return False
    return True

def excavate_checks(userid: str, coords: str, profession: bool):
    basePlayer = BasePlayer.load(userid)
    checks = [ActionGuard.MidAction(exceptFor=ActionType.Excavate)]
    if not isFreeAction(basePlayer, profession):
        checks.append(ActionGuard.ActionsRemaining)
    if profession:
        checks.append(ActionGuard.ProfessionActionsRemaining)
    ok, err = execute_single_player_checks(userid, checks)
    if not ok:
        return False, err

    gameState = GameState.load()
    if not gameState.fossilContestActive:
        return False, "The fossil event is not currently active."

    if coords not in fossils:
        return False, ("There's no excavation happening here! Go to an "
                       "area where people are actually digging things up!")
    return True, ''

def getLastExcavateAction(basePlayer: BasePlayer) -> ExcavateAction | None:
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, ExcavateAction) and not action.resolved:
            return action
    return None

def excavate_backend(userid: str, profession: bool):
    basePlayer = BasePlayer.load(userid)
    lastExcavateAction = getLastExcavateAction(basePlayer)
    if lastExcavateAction:
        # Do they still need to accept a Pokemon?
        if not lastExcavateAction.species:
            return excavate_prompt_for_pokemon(lastExcavateAction)
        # Do they need to select an evolution?
        if not lastExcavateAction.evoSpecified:
            currentPlayer = CurrentPlayer.load(userid)
            level = currentPlayer.level
            if lastExcavateAction.profession:
                level += 1
            evolutions = SpeciesMap[lastExcavateAction.species].getLevelEvolutions(level)
            return excavate_prompt_for_evolution(lastExcavateAction,
                                                 evolutions)
        # Does the player need to specify evolution levels for the
        # Pokemon?
        if not lastExcavateAction.evoLevelsSpecified:
            return excavate_prompt_for_evo_levels(userid=userid,
                                                  action=lastExcavateAction)
        # Does the player still need to select a function for the
        # Pokemon?
        if not lastExcavateAction.pokemon:
            return excavate_prompt_for_slot(userid=userid,
                                            action=lastExcavateAction)
        # Does the player still need to choose a second
        # specialization?
        else:
            return excavate_prompt_for_specialization(action=lastExcavateAction)

    coords = CurrentPlayer.load(userid).currentTile.getCoordsString()
    ok, err = excavate_checks(userid, coords, profession)
    if not ok:
        return error_embed(err)

    normalizedCoords = coords.replace("-","_").replace(",","__")
    confText = ("An excavate action cannot be undone. If you proceed with "
                "this action, all your actions up to this point will be "
                "locked in.\n\n"
                "Do you wish to proceed with excavating?")
    message = createConfirmationMessage("excavateconfirmation",
                                        confText,
                                        normalizedCoords,
                                        "True" if profession else "False")
    return message

def excavate_confirmed(userid: str, coords: str, profession: bool):
    ok, err = excavate_checks(userid, coords, profession)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    excavateTile = Tile.fromCoords(coords)
    if excavateTile != currentPlayer.currentTile:
        return error_embed("Your character appears to have moved since "
                           "initiating this excavate action. The action "
                           "has been cancelled.")

    # Determine the excavated item(s).
    chosenCategory = getExcavatedItemList()
    if chosenCategory == "antiques":
        rolledItems = ["antique"]
    else:
        if chosenCategory == "pokemonItems":
            itemList = list(pokemonItems.keys())
        else:
            itemList = searchTable[chosenCategory][0]
        quantity = 2 if chosenCategory == "fragments" else 1
        rolledItems = getRolledItems(itemList, quantity)

    # Determine if a fossil was rolled.
    fossilChance = 0.02
    excavatesSinceFossil = currentPlayer.excavatesSinceFossil
    for _ in range(excavatesSinceFossil):
        fossilChance *= 2
    fossilRoll = random()
    if fossilRoll <= fossilChance:
        fossil = getRolledItems(fossils[coords], 1)[0]
    else:
        fossil = None

    wildPoints = randint(1, 6) + getBonuses(userid)
    wildPoints = ceil(wildPoints * 1.5)

    # Create the action.
    basePlayer = BasePlayer.load(userid)
    freeAction = isFreeAction(basePlayer, profession)
    action = ExcavateAction(turn=GameState.load().turn,
                            coords=coords,
                            items=rolledItems,
                            wildPoints=wildPoints,
                            fossil=fossil,
                            freeAction=freeAction,
                            profession=profession)
    basePlayer.queueAction(action)
    basePlayer.save()

    # If the player did not roll a Pokemon, we can move right to
    # finalizing the action.
    if chosenCategory != "pokemonItems":
        return excavate_finalize(action)

    # Otherwise, we need to start the process of prompting for
    # Pokemon information.
    action.resolved = False
    action.evoSpecified = False
    action.evoLevelsSpecified = False
    basePlayer.save()

    return excavate_prompt_for_pokemon(action)

def excavate_prompt_for_pokemon(action: ExcavateAction):
    rolledItems = action.items

    rolledItem = rolledItems[0]
    species = pokemonItems[rolledItems[0]]
    speciesName = SpeciesMap[species].displayName
    normalizedSpecies = species.replace("-","_")

    buttons = [
        build_easy_button("excavateselectpokemon",
                            "Yes, catch it",
                            normalizedSpecies),
        build_easy_button("excavateselectpokemon",
                            "No, don't catch it",
                            "no_catch")
    ]

    article = "an" if rolledItem.lower()[0] in "aeiou" else "a"
    pokeMessage = ("While excavating, you found what you thought was "
                    f"{article} {rolledItem}, but when you looked more "
                    f"closely, it turns out it was a Pokemon - a {speciesName}!\n\n"
                    "Along with the Pokemon, you uncovered a dusty, "
                    "ancient-looking Poke Ball, which the Pokemon seems "
                    "rather attracted to.\n\n"
                    "Do you want to catch the Pokemon in the ball?")
    return {
        ReturnField.Message: pokeMessage,
        ReturnField.Components: spread_to_rows(*buttons)
    }

def excavate_pokemon_selected(userid: str, speciesOrNone: str):
    basePlayer = BasePlayer.load(userid)
    lastExcavateAction = getLastExcavateAction(basePlayer)
    if not lastExcavateAction:
        return error_embed("Unresolved excavate action not found.")

    # If the user declined to catch the Pokemon, move on to finalize
    # the action.
    if speciesOrNone == "no_catch":
        lastExcavateAction.items = []
        lastExcavateAction.resolved = True
        lastExcavateAction.evoSpecified = True
        lastExcavateAction.evoLevelsSpecified = True
        basePlayer.save()

        return excavate_finalize(lastExcavateAction)

    lastExcavateAction.species = speciesOrNone
    # Clear the items.
    lastExcavateAction.items = []
    basePlayer.save()

    # Get possible evolution information.
    currentPlayer = CurrentPlayer.load(userid)
    pkmnLevel = currentPlayer.level
    if lastExcavateAction.profession:
        pkmnLevel += 1
    possibleEvolutions = SpeciesMap[speciesOrNone].getLevelEvolutions(pkmnLevel)

    # If this Pokemon could have multiple evolutions, prompt the player
    # to choose one.
    if possibleEvolutions:
        return excavate_prompt_for_evolution(action=lastExcavateAction,
                                             evolutions=possibleEvolutions)
    # Otherwise, mark those choices as made.
    lastExcavateAction.evoSpecified = True
    lastExcavateAction.evoLevelsSpecified = True
    basePlayer.save()

    return excavate_prompt_for_slot(userid, lastExcavateAction)

def excavate_prompt_for_evolution(action: ExcavateAction,
                                  evolutions: list[tuple[str, int]]):
    # The user can choose an evolution, or they can choose to keep it
    # in its base form.
    displayName = SpeciesMap[action.species].displayName
    possibleSpecies = [action.species] + [e[0] for e in evolutions]
    buttons = []
    for species in possibleSpecies:
        evoDisplayName = SpeciesMap[species].displayName
        normalizedSpecies = species.replace("-","_")
        buttons.append(build_easy_button("excavateevolution",
                                         evoDisplayName,
                                         normalizedSpecies))
    buttonMsg = (f"This {displayName} is at a high enough level to "
                 "be caught in an evolved form!\n\n"
                 "Which species would you like to catch it as?")
    return {
        ReturnField.Message: buttonMsg,
        ReturnField.Components: spread_to_rows(*buttons)
    }

def excavate_evolution_selected(userid: str, evolution: str):
    basePlayer = BasePlayer.load(userid)
    lastExcavateAction = getLastExcavateAction(basePlayer)
    if not lastExcavateAction:
        return error_embed("Unresolved excavate action not found.")
    lastExcavateAction.species = evolution
    lastExcavateAction.evoSpecified = True
    basePlayer.save()

    # If they chose an evolution of the base species, we need to prompt
    # the player to specify which levels they evolved at.
    if SpeciesMap[evolution].evolvesFrom:
        return excavate_prompt_for_evo_levels(userid, lastExcavateAction)
    # Otherwise, mark this choice as made.
    lastExcavateAction.evoLevelsSpecified = True
    basePlayer.save()

    return excavate_prompt_for_slot(userid, lastExcavateAction)

def excavate_prompt_for_evo_levels(userid: str, action: ExcavateAction):
    currentPlayer = CurrentPlayer.load(userid)
    pkmnLevel = currentPlayer.level
    if action.profession:
        pkmnLevel += 1
    species = action.species

    # Determine how many evolutionary stages are in this chain.
    evoStages = [species]
    currSpecies = species
    while SpeciesMap[currSpecies].evolvesFrom:
        currSpecies = SpeciesMap[currSpecies].evolvesFrom
        evoStages.insert(0, currSpecies)

    # Get the evolutionary levels of all the non-base stages.
    evoLevels = []
    for preEvo, postEvo in zip(evoStages, evoStages[1:]):
        preEvoSpecies = SpeciesMap[preEvo]
        evoLevel = [e.evolution_level for e in preEvoSpecies.evolutions
                    if e.evolves_into == postEvo][0]
        evoLevels.append((postEvo, evoLevel))

    # Build the modal.
    displayName = SpeciesMap[species].displayName
    modalBuilder = ModalBuilder("excavateevolevels",
                                f"When did {displayName} evolve?")
    for i, evoData in enumerate(evoLevels):
        evoSpecies, evoLevel = evoData
        evoDisplayName = SpeciesMap[evoSpecies].displayName
        modalBuilder.addShortText(f"{evoDisplayName} lv. (max {pkmnLevel}):",
                                  f"evolevel{i+1}",
                                  placeholder=str(evoLevel))
    evoModal = modalBuilder.build()

    return {ReturnField.Modal: evoModal}

def excavate_evo_levels_selected(userid: str, evoLevels: list[int]):
    basePlayer = BasePlayer.load(userid)
    lastExcavateAction = getLastExcavateAction(basePlayer)
    if not lastExcavateAction:
        return error_embed("Unresolved excavate action not found.")

    species = lastExcavateAction.species
    finalLevel = CurrentPlayer.load(userid).level
    if lastExcavateAction.profession:
        finalLevel += 1

    # Determine how many evolutionary stages are in this chain.
    evoStages = [species]
    currSpecies = species
    while SpeciesMap[currSpecies].evolvesFrom:
        currSpecies = SpeciesMap[currSpecies].evolvesFrom
        evoStages.insert(0, currSpecies)

    # Get the evolutionary levels of all the non-base stages.
    standardEvoLevels = []
    for preEvo, postEvo in zip(evoStages, evoStages[1:]):
        preEvoSpecies = SpeciesMap[preEvo]
        evoLevel = [e.evolution_level for e in preEvoSpecies.evolutions
                    if e.evolves_into == postEvo][0]
        standardEvoLevels.append((postEvo, evoLevel))

    # Validate the player inputs.
    for specifiedLevel, evoLevelData in zip(evoLevels, standardEvoLevels):
        evoSpecies, evoLevel = evoLevelData
        if specifiedLevel < evoLevel:
            evoDisplayName = SpeciesMap[evoSpecies].displayName
            return error_embed(f"{evoDisplayName} cannot evolve earlier than "
                               f"level {evoLevel}! Use the `/excavate` command "
                               "to try inputting levels again.")
        if specifiedLevel > finalLevel:
            return error_embed(f"You can't make {evoDisplayName} evolve at "
                               f"a level any higher than {finalLevel}! Use "
                               "the `/excavate` command to try inputting levels "
                               "again.")
    if len(evoLevels) == 2:
        if evoLevels[0] > evoLevels[1]:
            return error_embed("You can't have a higher evolutionary stage "
                               "evolve at a lower level than a lower "
                               "evolutionary stage! Use the `/excavate` command "
                               "to try inputting levels again.")

    startingLevel = 0
    moveList = []
    # Obtain the moves at each evolutionary stage.
    for evoStage, evoLevel in zip(evoStages, evoLevels):
        newMoves = SpeciesMap[evoStage].getEvolutionMoves()
        newMoves += SpeciesMap[evoStage].getNewMoves(startingLevel, evoLevel)
        for newMove in newMoves:
            if newMove not in moveList:
                moveList.append(newMove)
        startingLevel = evoLevel
    # Then cover the final evolutionary stage.
    newMoves = SpeciesMap[evoStages[-1]].getEvolutionMoves()
    newMoves += SpeciesMap[evoStages[-1]].getNewMoves(startingLevel, finalLevel)
    for newMove in newMoves:
        if newMove not in moveList:
            moveList.append(newMove)

    lastExcavateAction.movesOverride = moveList
    lastExcavateAction.evoLevelsSpecified = True
    basePlayer.save()

    return excavate_prompt_for_slot(userid=userid,
                                    action=lastExcavateAction)

def excavate_prompt_for_slot(userid: str, action: ExcavateAction):
    currentPlayer = CurrentPlayer.load(userid)
    pokemon = action.species

    # If the player already has two specializations, then this Pokemon
    # can only be a Battle Pokemon if one of its types matches one of
    # the player's specializations.
    canBattle = True
    if len(currentPlayer.types) == 2:
        allTypes = SpeciesMap[pokemon].getAllTypes()
        if set(currentPlayer.types).isdisjoint(allTypes):
            canBattle = False

    # Prompt the player for which kind of Pokemon this is: battle,
    # utility or trade.
    battleButton = build_easy_button("excavateregistration",
                                     "Battle",
                                     PkmnRegStatus.Battle.value)
    utilityButton = build_easy_button("excavateregistration",
                                      "Utility",
                                      PkmnRegStatus.Utility.value)
    tradeButton = build_easy_button("excavateregistration",
                                    "Trade",
                                    PkmnRegStatus.Trade.value)
    buttons = ([battleButton, utilityButton, tradeButton]
               if canBattle
               else [utilityButton, tradeButton])
    pokemonName = SpeciesMap[pokemon].displayName
    regMessage = "" if canBattle else ("Because this Pokemon's types are not "
                                        "in your specializations, you cannot "
                                        "battle with this Pokemon.\n\n")
    typesMessage = ("battle, utility, or trade" if canBattle else "utility or trade")
    message = (f"You caught a wild {pokemonName} in the strange Poke Ball!\n\n"
                f"{regMessage}"
                f"Do you want this to be a {typesMessage} Pokemon?")
    return {
        ReturnField.Message: message,
        ReturnField.Components: spread_to_rows(*buttons)
    }

def excavate_slot_selected(userid: str, regStatus: str):
    basePlayer = BasePlayer.load(userid)
    lastExcavateAction = getLastExcavateAction(basePlayer)
    if not lastExcavateAction:
        return error_embed("Unresolved excavate action not found.")
    pokemon = lastExcavateAction.species
    ball = "poke-ball"

    currentPlayer = CurrentPlayer.load(userid)

    regStatus = PkmnRegStatus(regStatus)
    level = CurrentPlayer.load(userid).level
    if lastExcavateAction.profession:
        level += 1
    shiny = random() >= 0.95
    # Create a Pokemon and add it to the action.
    newPokemon = Pokemon.createNewCatch(species=pokemon,
                                        level=level,
                                        trainerName=basePlayer.playerName,
                                        registration=regStatus,
                                        ball=ball,
                                        shiny=shiny)
    lastExcavateAction.pokemon = newPokemon
    basePlayer.save()

    # If this is a trade or utility Pokemon, move on.
    if regStatus in [PkmnRegStatus.Utility, PkmnRegStatus.Trade]:
        lastExcavateAction.items = []
        lastExcavateAction.resolved = True
        basePlayer.save()
        return excavate_finalize(lastExcavateAction)

    # If the new Pokemon is for battle, the type needs to match
    # the player's specializations.
    allTypes = SpeciesMap[pokemon].getAllTypes()
    if not set(currentPlayer.types).isdisjoint(allTypes):
        lastExcavateAction.items = []
        lastExcavateAction.resolved = True
        basePlayer.save()
        return excavate_finalize(lastExcavateAction)

    # The player should not have two types at this point.
    if len(currentPlayer.types) == 2:
        return unreachable_code_embed()

    return excavate_prompt_for_specialization(lastExcavateAction)

def excavate_prompt_for_specialization(action: ExcavateAction):
    # Create a button for every type this Pokemon has, and also
    # a cancel button if they change their minds.
    buttons = []
    allTypes = action.pokemon.getAllTypes()
    for energyType in allTypes:
        label = f"Specialize in {energyType.value}"
        newButton = build_easy_button("excavatespecialization",
                                      label,
                                      energyType.value)
        buttons.append(newButton)
    buttons.append(build_easy_button("excavatespecialization",
                                     "Cancel",
                                     "cancel"))

    message = ("You do not share any specializations with this Pokemon. "
               "In order to battle with it, you must add one of its "
               "types to your specializations.\n\n"
               "Which type will you choose? If you don't want to pick "
               "these types, hit Cancel to specify another use for "
               "this Pokemon.")
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def excavate_specialization_selected(userid: str, selection: str):
    basePlayer = BasePlayer.load(userid)
    lastExcavateAction = getLastExcavateAction(basePlayer)
    if not lastExcavateAction:
        return error_embed("Unresolved excavate action not found.")

    if selection == "cancel":
        # Remove this Pokemon and go back to the registration
        # selection stage.
        lastExcavateAction.pokemon = None
        basePlayer.save()
        return excavate_prompt_for_slot(userid, lastExcavateAction)

    energyType = EnergyType(selection)
    lastExcavateAction.items = []
    lastExcavateAction.secondSpecialization = energyType
    lastExcavateAction.resolved = True
    basePlayer.save()

    return excavate_finalize(lastExcavateAction)

def excavate_finalize(action: ExcavateAction):
    pokemon = action.pokemon
    shiny = pokemon.shiny if pokemon else False
    items = action.items
    fossil = action.fossil
    wildPoints = action.wildPoints
    profession = action.profession

    levelStr = ("You gained one Pokemon level and one Trainer level"
                if profession
                else "You gained one Pokemon level")
    fossilStr = ""
    if fossil:
        fossilName = ItemCatalog[fossil].displayName
        fossilStr = (f"You managed to find a {fossilName}! Maybe you can "
                     "get it restored...\n\n")
    if pokemon:
        newPokemon = False
        with GetStateLock(GAME_STATE_FILE):
            gameState = GameState.load()
            baseForm = pokemon.getBaseForm()
            if gameState.isNewPokemonForBiome(baseForm.name, Terrain.ExcavationSite):
                if gameState.isNewPokemon(baseForm.name):
                    newPokemon = True
                gameState.queueDiscoveredPokemon(baseForm.name, Terrain.ExcavationSite)
                gameState.save()
        newMonStr = (" This species isn't even in the Pokedex yet! What a find!"
                     if newPokemon else "")
        shinyStr = ("\n\nWhat's this?! These colors! You've caught a "
                    "**shiny** Pokemon! What incredible luck!" if shiny else "")
        findStr = ("You went out looking for fossils, but instead you "
                   f"caught a {pokemon.displayName}!{newMonStr}{shinyStr}")
    elif items:
        if items[0] == "antique":
            itemStr = getRolledItems(antiques, 1)[0]
        else:
            itemStr = format_list_with_and([ItemCatalog[i].displayName for i in items])
        article = "an " if itemStr.lower()[0] in "aeiou" else "a "
        if items[0] == "antique" and itemStr[0] in "5c":
            article = ""
        findStr = f"While excavating, you found {article}{itemStr}! Nice digging!"
    else:
        findStr = "While excavating, you found a Pokemon, but decided not to catch it."

    wildPointsStr = f", along with {wildPoints} Wild Points!"
    description = f"{findStr}\n\n{fossilStr}{levelStr}{wildPointsStr}"

    embed = Embed(title="Hopefully you can dig this find!",
                  description=description,
                  color=CardType.Explorer)
    embed.set_thumbnail("https://cdn.discordapp.com/attachments/1054219813788065962/1566237382246932563/3.png?ex=6ae7cfbb&is=6ae67e3b&hm=270872410cba7127769c6287906bfa800b07ad4c3c8bcbf34d890e7fd1f1dc6f&")

    return {ReturnField.Embeds: [embed]}

def fossil_exchange_backend(userid: str, exchangeItem: str, quantity: int):
    ok, err = execute_single_player_checks(userid, [])
    if not ok:
        return error_embed(err)

    if exchangeItem not in tradeableItems:
        return error_embed("You can't trade that item in!")

    if quantity < 1:
        return error_embed(f"You're trying to trade in {quantity} of something? "
                           "Stop being silly. Try taking this more seriously.")

    currentPlayer = CurrentPlayer.load(userid)
    item = currentPlayer.getItem(exchangeItem)
    if not item:
        return error_embed("You don't have that item to trade in!")
    if item.quantity < quantity:
        return error_embed("You don't have that many to trade in!")

    creditPerItem = tradeableItems[exchangeItem]
    credit = creditPerItem * quantity

    action = ExcavateTradeAction(turn=GameState.load().turn,
                                 item=exchangeItem,
                                 quantity=quantity,
                                 credit=credit)
    basePlayer = BasePlayer.load(userid)
    basePlayer.queueAction(action)
    basePlayer.save()

    itemName = ItemCatalog[exchangeItem].displayName
    plural = "s" if quantity > 1 else ""
    embed = Embed(title="That belongs in a museum!",
                  description=(f"You traded in your {quantity} {itemName}{plural} "
                               f"for {credit} Archaeological Credit! Laurum's "
                               "scientists thank you for your contribution to "
                               "their knowledge of the ancient world."),
                  color=CardType.Explorer)
    embed.set_thumbnail("https://mcdn.pokemon.com/pokemon-prod/image/upload/c_limit,w_1920/f_auto/v1/live/pcom-cms/static-assets/cms3/us/img/misc/tiles/2026/fossil-museum/report/inline/01.jpg")

    return {ReturnField.Embeds: [embed]}

def fossileventitems4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item in currentPlayer.inventory:
        if item.name not in tradeableItems:
            continue
        credit = tradeableItems[item.name]
        name = f"{item.displayName} (quantity: {item.quantity}, {credit} credit each)"
        value = item.name
        match_words = clean_and_split(item.displayName)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options
