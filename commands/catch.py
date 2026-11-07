from random import random

from interactions import Embed

from coreclasses.Action import CatchAction, MoveAction
from coreclasses.GameState import GameState
from coreclasses.Item import ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import Pokemon, SpeciesMap
from enums.actions import ActionType
from enums.items import ItemType
from enums.messages import CardType, ReturnField
from enums.pokemon import EnergyType, PkmnRegStatus
from enums.world import Terrain
from info.state_files import GAME_STATE_FILE
from info.world import AltCatchRates, CatchRates
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.easy_button import build_easy_button
from utils.ez_modal import ModalBuilder
from utils.locks import GetStateLock
from utils.message_utils import error_embed, unreachable_code_embed

def getCatchRate(userid: str, ball: str, species: str = "") -> int:
    currentPlayer = CurrentPlayer.load(userid)
    if ball == "poke-ball":
        return 1
    if ball in ["great-ball", "friend-ball", "contest-ball"]:
        return 2
    if ball in ["heavy-ball", "level-ball"]:
        return 4
    if ball == "fast-ball":
        basePlayer = BasePlayer.load(userid)
        tilesMoved = len([a for a in basePlayer.queuedActions if isinstance(a, MoveAction)])
        bonusCatch = tilesMoved // 6
        return 2 + bonusCatch
    if ball == "repeat-ball":
        if not species:
            return 2
        baseSpecies = SpeciesMap[species].getBaseForm().name
        pokemonFound = any([p for p in currentPlayer.team + currentPlayer.box + currentPlayer.pendingFromBox
                            if p.getBaseForm().name == baseSpecies])
        return 5 if pokemonFound else 2
    if ball in ["nest-ball", "ultra-ball", "luxury-ball"]:
        return 3
    if ball == "timer-ball":
        basePlayer = BasePlayer.load(userid)
        tilesMoved = len([a for a in basePlayer.queuedActions if isinstance(a, MoveAction)])
        bonusCatch = tilesMoved // 6
        return 3 + bonusCatch
    if ball == "dusk-ball":
        if not species:
            return 3
        allTypes = SpeciesMap[species].getAllTypes()
        if not set([EnergyType.Rock, EnergyType.Ground, EnergyType.Dark]).isdisjoint(allTypes):
            return 5
        return 3
    if ball == "net-ball":
        if not species:
            return 3
        allTypes = SpeciesMap[species].getAllTypes()
        if not set([EnergyType.Water, EnergyType.Ice, EnergyType.Bug]).isdisjoint(allTypes):
            return 5
        return 3
    if ball == "dive-ball":
        currentTile = currentPlayer.currentTile
        if not currentTile.isOceanRoute and currentTile.terrain in [Terrain.Coastal, Terrain.Ocean]:
            return 4
        return 3
    if ball == "quick-ball":
        return 5
    raise ValueError(f"Invalid ball type: {ball}")

def getBaseCatchRate(currentBiome: Terrain, pokemon: str) -> int:
    gameState = GameState.load()
    catchRates = AltCatchRates if gameState.bugContestComplete else CatchRates
    if currentBiome == Terrain.SafariPark:
        catchesLeft = 6
    else:
        catchesLeft = catchRates[currentBiome][pokemon]
    return catchesLeft

def getRemainingCatches(currentPlayer: CurrentPlayer, pokemon: str, contest: bool) -> int:
    currentBiome = currentPlayer.currentTile.terrain
    catches = currentPlayer.contestCatches if contest else currentPlayer.catches
    catchesLeft = getBaseCatchRate(currentBiome, pokemon)
    # For Coastal and Ocean catches, the base catch rate is reduced by
    # 1 if the player has the Good Rod.
    if (currentBiome in [Terrain.Coastal, Terrain.Ocean] and
        not not currentPlayer.getItem("good-rod")):
        catchesLeft = max(1, catchesLeft - 1)
    if pokemon in catches and currentBiome in catches[pokemon]:
        catchesLeft = catches[pokemon][currentBiome]
    return catchesLeft

def getPokemonLevel(currentPlayer: CurrentPlayer, ball: str) -> int:
    if ball in ["nest-ball", "level-ball"]:
        lowestLevel = min([p.level for p in currentPlayer.team])
        return max(1, lowestLevel - 5)
    # Add a level, because the trainer will gain a level from this.
    return currentPlayer.level+1

def catch_checks(userid: str, pokemon: str, ball: str, contest: bool = False, profession: bool = False):
    basePlayer = BasePlayer.load(userid)
    freeAction = isFreeCatchAction(basePlayer, contest, profession)
    checks = [ActionGuard.MidAction(exceptFor=ActionType.Catch),
              ActionGuard.AppliesAction]
    if not freeAction:
        checks.append(ActionGuard.ActionsRemaining)
        if contest:
            checks.append(ActionGuard.IllegalInSummer)
    if profession:
        checks.append(ActionGuard.ProfessionActionsRemaining)
    ok, err = execute_single_player_checks(userid, checks)
    if not ok:
        return False, err

    gameState = GameState.load()
    if contest and not gameState.bugContestActive:
        return False, "The Bug Catching Contest is not currently active."
    if contest and pokemon == "slither-wing":
        return False, ("You want to catch this lost, paradoxical, one-of-a-kind "
                       "Pokemon for a _contest?!_ No! Absolutely not! The contest "
                       "officiators wouldn't even know what to _do_ with this! "
                       "Just catch it yourself! Sheesh!")
    
    currentPlayer = CurrentPlayer.load(userid)
    biome = currentPlayer.currentTile.terrain
    catchablePokemon = []
    for pkmn, biomes in currentPlayer.surveyDiscoveries.items():
        if biome in biomes:
            catchablePokemon.append(pkmn)
    catchablePokemon.extend(getPokemonInBiome(biome))
    if pokemon not in catchablePokemon:
        return False, "That Pokemon has not been reported in this location."

    if not currentPlayer.getItem(ball):
        return False, "You do not have any of this Poke Ball to use."

    if ball == "heavy-ball":
        if currentPlayer.totalMovement < 5:
            return False, ("You can only use a Heavy Ball if you have at "
                           "least 5 movement remaining this turn.")
    if ball == "quick-ball":
        if any(isinstance(action, MoveAction) and action.movementUsed > 0 for action in basePlayer.queuedActions):
            return False, ("You can only use a Quick Ball if you have not "
                           "used any regular movement this turn.")

    if SpeciesMap[pokemon].uniqueCatch and gameState.getUniqueCatchDiscoverer(pokemon) != userid:
        return False, ("Only one trainer may catch this Pokemon, and that "
                       "trainer is not you.")
    if pokemon in gameState.uniqueCatchesCaught:
        return False, ("Only one member of this species has ever been found. "
                       "You will not be able to catch another.")
    return True, ''

def getPokemonInBiome(biome: Terrain) -> list[str]:
    gameState = GameState.load()
    if biome != Terrain.SafariPark:
        return gameState.getPokemonInBiome(biome)
    catchRates = AltCatchRates if gameState.bugContestComplete else CatchRates
    catchablePokemon = set()
    for biome, pokeList in catchRates.items():
        for pokemon, catchRate in pokeList.items():
            if catchRate == 6 and not gameState.isNewPokemon(pokemon):
                catchablePokemon.add(pokemon)
    return list(catchablePokemon)

def isFreeCatchAction(player: BasePlayer, contest: bool, profession: bool):
    if not contest:
        return False
    if profession:
        return False
    for action in player.queuedActions:
        if isinstance(action, CatchAction) and action.freeAction:
            return False
    return True

def catch_backend(userid: str, pokemon: str, ball: str, contest: bool = False, profession: bool = False):
    basePlayer = BasePlayer.load(userid)
    # Look for an unresolved CatchAction.
    lastCatchAction = None
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, CatchAction) and not action.resolved:
            lastCatchAction = action
            break

    if lastCatchAction:
        # Does the player need to select an evolution for the
        # Pokemon?
        if not lastCatchAction.evoSpecified:
            currentPlayer = CurrentPlayer.load(userid)
            level = currentPlayer.level + 1
            evolutions = SpeciesMap[lastCatchAction.species].getLevelEvolutions(level)
            return catch_prompt_for_evolution(action=lastCatchAction,
                                              evolutions=evolutions)
        # Does the player need to specify evolution levels for the
        # Pokemon?
        if not lastCatchAction.evoLevelsSpecified:
            return catch_prompt_for_evo_levels(userid=userid,
                                               action=lastCatchAction)
        # Does the player still need to select a function for the
        # Pokemon?
        if not lastCatchAction.caughtPokemon:
            return catch_prompt_for_slot(userid=userid,
                                         action=lastCatchAction)
        # Does the player still need to choose a second
        # specialization?
        else:
            regStatus = lastCatchAction.caughtPokemon.registration.value
            return catch_select_slot(userid=userid,
                                     regStatus=regStatus)

    ok, err = catch_checks(userid, pokemon, ball, contest, profession)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    catchesLeft = getRemainingCatches(currentPlayer, pokemon, contest)
    catchRate = getCatchRate(userid, ball, pokemon)

    # If the Pokemon would be caught this turn, we need to
    # send a confirmation message.
    if catchRate >= catchesLeft:
        normalizedPokemon = pokemon.replace("-","_")
        normalizedBall = ball.replace("-","_")
        pokemonName = SpeciesMap[pokemon].displayName
        contestStr = ""
        if GameState.load().bugContestActive:
            contestStr = ("**This catch will not count for the Bug Catching contest.** "
                          "To participate in that, use `/dtdcontest bug_catch`.\n\n"
                          if not contest else
                          "This catch will count toward the Bug Catching Contest.\n\n")
        confText = ("You are about to catch this Pokemon. If you proceed, all "
                    "of your actions up to this point will be locked in.\n\n"
                    f"{contestStr}"
                    f"Are you sure you want to catch this {pokemonName}?")
        confMessage = createConfirmationMessage("catchconfirmation",
                                                confText,
                                                normalizedPokemon,
                                                normalizedBall,
                                                "True" if contest else "False",
                                                "True" if profession else "False")
        return confMessage

    # Otherwise, we can create an Action right away.
    freeAction = isFreeCatchAction(basePlayer, contest, profession)
    remainingCatches = catchesLeft - catchRate
    action = CatchAction(resolved=True,
                         turn=GameState.load().turn,
                         species=pokemon,
                         biome=currentPlayer.currentTile.terrain,
                         ball=ball,
                         remainingCatches=remainingCatches,
                         caughtPokemon=None,
                         contest=contest,
                         profession=profession,
                         freeAction=freeAction,
                         locked=False)
    basePlayer.queueAction(action)
    basePlayer.save()

    ballName = ItemCatalog[ball].displayName
    pokemonName = SpeciesMap[pokemon].displayName
    biome = currentPlayer.currentTile.terrain.value
    catchPlural = "catches" if remainingCatches > 1 else "catch"
    contestStr = ""
    if GameState.load().bugContestActive:
        contestStr = ("\n\nThis catch will count for the Bug Catching contest."
                      if contest else
                      "\n\n**This catch will not count for the Bug Catching contest.** "
                      "You may `undo` this action and use `/dtdcontest bug_catch` "
                      "if you want this catch to count for the contest.")
    description = (f"With your {ballName}, you came closer to catching "
                   f"your sought-after {pokemonName}!\n\n"
                   f"You have {remainingCatches} {catchPlural} left in "
                   f"the {biome} biome before you catch this Pokemon."
                   f"{contestStr}")
    embed = Embed(title="One step closer!",
                  description=description,
                  color=CardType.Trainer)
    return {ReturnField.Embeds: [embed]}

def catch_confirmed(userid: str, pokemon: str, ball: str, contest: bool = False, profession: bool = False):
    ok, err = catch_checks(userid, pokemon, ball, contest, profession)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    catchesLeft = getRemainingCatches(currentPlayer, pokemon, contest)
    catchRate = getCatchRate(userid, ball, pokemon)
    gameState = GameState.load()

    if catchesLeft > catchRate:
        return unreachable_code_embed()

    basePlayer = BasePlayer.load(userid)

    # For the contest: is this a free action, and will they get points?
    freeAction = isFreeCatchAction(basePlayer, contest, profession)
    finalScore = 0
    if contest:
        basePointsDict = {
            1: 1,
            2: 2,
            3: 5,
            4: 7,
            5: 9,
            6: 15
        }
        baseCatchRate = getBaseCatchRate(currentPlayer.currentTile.terrain, pokemon)
        basePoints = basePointsDict[baseCatchRate]
        recency = gameState.getBugRecency(pokemon)
        uniqueBonus = 0
        if recency == 0:
            uniqueBonus = 3 if baseCatchRate < 3 else 5
        elif recency > 5:
            uniqueBonus = 1 if baseCatchRate < 3 else 2
        finalScore = basePoints + uniqueBonus

    # Create an unresolved action and save it. Do not create a Pokemon.
    action = CatchAction(resolved=False,
                         turn=gameState.turn,
                         species=pokemon,
                         biome=currentPlayer.currentTile.terrain,
                         ball=ball,
                         remainingCatches=0,
                         caughtPokemon=None,
                         evoSpecified=False,
                         evoLevelsSpecified=False,
                         contest=contest,
                         profession=profession,
                         freeAction=freeAction,
                         contestPoints=finalScore,
                         locked=True)
    basePlayer.queueAction(action)
    basePlayer.save()

    # If this catch was for the contest, skip right to the end.
    if contest:
        action.resolved = True
        basePlayer.save()
        return catch_finalize(action)

    # If this was a unique catch, register in the GameState that it
    # was caught, so it can never be caught again.
    if SpeciesMap[pokemon].uniqueCatch:
        with GetStateLock(GAME_STATE_FILE):
            gameState = GameState.load()
            gameState.catchUniquePokemon(pokemon)
            gameState.save()

    # Get possible evolution information.
    pkmnLevel = currentPlayer.level + 1
    possibleEvolutions = SpeciesMap[pokemon].getLevelEvolutions(pkmnLevel)

    # If this Pokemon could have multiple evolutions, prompt the player
    # to choose one.
    if possibleEvolutions:
        return catch_prompt_for_evolution(action=action,
                                          evolutions=possibleEvolutions)
    # Otherwise, mark those choices as made.
    action.evoSpecified = True
    action.evoLevelsSpecified = True
    basePlayer.save()

    return catch_prompt_for_slot(userid, action)

def catch_prompt_for_evolution(action: CatchAction,
                               evolutions: list[tuple[str, int]]):
    # The user can choose an evolution, or they can choose to keep it
    # in its base form.
    displayName = SpeciesMap[action.species].displayName
    possibleSpecies = [action.species] + [e[0] for e in evolutions]
    buttons = []
    for species in possibleSpecies:
        evoDisplayName = SpeciesMap[species].displayName
        normalizedSpecies = species.replace("-","_")
        buttons.append(build_easy_button("catchevolution",
                                         evoDisplayName,
                                         normalizedSpecies))
    buttonMsg = (f"This {displayName} is at a high enough level to "
                 "be caught in an evolved form!\n\n"
                 "Which species would you like to catch it as?")
    return {
        ReturnField.Message: buttonMsg,
        ReturnField.Components: buttons
    }

def catch_evolution_selected(userid: str, evolution: str):
    basePlayer = BasePlayer.load(userid)
    # Look for the unresolved CatchAction.
    lastCatchAction = None
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, CatchAction) and not action.resolved:
            lastCatchAction = action
            break
    if not lastCatchAction:
        return error_embed("You have no unresolved catch actions.")
    lastCatchAction.species = evolution
    lastCatchAction.evoSpecified = True
    basePlayer.save()

    # If they chose an evolution of the base species, we need to prompt
    # the player to specify which levels they evolved at.
    if SpeciesMap[evolution].evolvesFrom:
        return catch_prompt_for_evo_levels(userid, lastCatchAction)
    # Otherwise, mark this choice as made.
    lastCatchAction.evoLevelsSpecified = True
    basePlayer.save()

    return catch_prompt_for_slot(userid, lastCatchAction)

def catch_prompt_for_evo_levels(userid: str, action: CatchAction):
    currentPlayer = CurrentPlayer.load(userid)
    pkmnLevel = currentPlayer.level + 1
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
    modalBuilder = ModalBuilder("catchevolevels",
                                f"When did {displayName} evolve?")
    for i, evoData in enumerate(evoLevels):
        evoSpecies, evoLevel = evoData
        evoDisplayName = SpeciesMap[evoSpecies].displayName
        modalBuilder.addShortText(f"{evoDisplayName} lv. (max {pkmnLevel}):",
                                  f"evolevel{i+1}",
                                  placeholder=str(evoLevel))
    evoModal = modalBuilder.build()

    return {ReturnField.Modal: evoModal}

def catch_evo_levels_selected(userid: str, evoLevels: list[int]):
    basePlayer = BasePlayer.load(userid)
    # Look for the unresolved CatchAction.
    lastCatchAction = None
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, CatchAction) and not action.resolved:
            lastCatchAction = action
            break
    if not lastCatchAction:
        return error_embed("You have no unresolved catch actions.")
    species = lastCatchAction.species
    finalLevel = CurrentPlayer.load(userid).level + 1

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
                               f"level {evoLevel}! Use the `/catch` command "
                               "to try inputting levels again.")
        if specifiedLevel > finalLevel:
            return error_embed(f"You can't make {evoDisplayName} evolve at "
                               f"a level any higher than {finalLevel}! Use "
                               "the `/catch` command to try inputting levels "
                               "again.")
    if len(evoLevels) == 2:
        if evoLevels[0] > evoLevels[1]:
            return error_embed("You can't have a higher evolutionary stage "
                               "evolve at a lower level than a lower "
                               "evolutionary stage! Use the `/catch` command "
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

    lastCatchAction.movesOverride = moveList
    lastCatchAction.evoLevelsSpecified = True
    basePlayer.save()

    return catch_prompt_for_slot(userid=userid,
                                 action=lastCatchAction)

def catch_prompt_for_slot(userid: str, action: CatchAction):
    currentPlayer = CurrentPlayer.load(userid)
    pokemon = action.species
    ball = action.ball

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
    battleButton = build_easy_button("catchregistration",
                                     "Battle",
                                     PkmnRegStatus.Battle.value)
    utilityButton = build_easy_button("catchregistration",
                                      "Utility",
                                      PkmnRegStatus.Utility.value)
    tradeButton = build_easy_button("catchregistration",
                                    "Trade",
                                    PkmnRegStatus.Trade.value)
    buttons = ([battleButton, utilityButton, tradeButton]
               if canBattle
               else [utilityButton, tradeButton])
    pokemonName = SpeciesMap[pokemon].displayName
    ballName = ItemCatalog[ball].displayName
    regMessage = "" if canBattle else ("Because this Pokemon's types are not "
                                        "in your specializations, you cannot "
                                        "battle with this Pokemon.\n\n")
    typesMessage = ("battle, utility, or trade" if canBattle else "utility or trade")
    uniqueMessage = ("" if not SpeciesMap[pokemon].uniqueCatch else
                     f"Be warned: **this is the only {pokemonName} that will "
                     "ever be caught.** There is not another waiting for you to "
                     "catch. Choose wisely what you wish to do with it.\n\n")
    message = (f"You caught a wild {pokemonName} in your {ballName}!\n\n"
                f"{regMessage}"
                f"{uniqueMessage}"
                f"Do you want this to be a {typesMessage} Pokemon?")
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def catch_select_slot(userid: str, regStatus: str):
    basePlayer = BasePlayer.load(userid)
    # Look for the unresolved CatchAction.
    lastCatchAction = None
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, CatchAction) and not action.resolved:
            lastCatchAction = action
            break
    if not lastCatchAction:
        return error_embed("You have no unresolved catch actions.")
    pokemon = lastCatchAction.species
    ball = lastCatchAction.ball

    currentPlayer = CurrentPlayer.load(userid)

    regStatus = PkmnRegStatus(regStatus)
    level = getPokemonLevel(currentPlayer, ball)
    shiny = random() >= 0.95
    # Create a Pokemon and add it to the action.
    newPokemon = Pokemon.createNewCatch(species=pokemon,
                                        level=level,
                                        trainerName=basePlayer.playerName,
                                        registration=regStatus,
                                        ball=ball,
                                        shiny=shiny)
    lastCatchAction.caughtPokemon = newPokemon
    basePlayer.save()

    # If this is a trade or utility Pokemon, move on.
    if regStatus in [PkmnRegStatus.Utility, PkmnRegStatus.Trade]:
        lastCatchAction.resolved = True
        basePlayer.save()
        return catch_finalize(lastCatchAction)

    # If the new Pokemon is for battle, the type needs to match
    # the player's specializations.
    allTypes = SpeciesMap[pokemon].getAllTypes()
    if not set(currentPlayer.types).isdisjoint(allTypes):
        lastCatchAction.resolved = True
        basePlayer.save()
        return catch_finalize(lastCatchAction)

    # The player should not have two types at this point.
    if len(currentPlayer.types) == 2:
        return unreachable_code_embed()

    # Create a button for every type this Pokemon has, and also
    # a cancel button if they change their minds.
    buttons = []
    for energyType in allTypes:
        label = f"Specialize in {energyType.value}"
        newButton = build_easy_button("catchspecialization",
                                      label,
                                      energyType.value)
        buttons.append(newButton)
    buttons.append(build_easy_button("catchspecialization",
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

def catch_select_specialization(userid: str, selection: str):
    basePlayer = BasePlayer.load(userid)
    # Look for the unresolved CatchAction.
    lastCatchAction = None
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, CatchAction) and not action.resolved:
            lastCatchAction = action
            break
    if not lastCatchAction:
        return error_embed("You have no unresolved catch actions.")
    pokemon = lastCatchAction.species
    ball = lastCatchAction.ball

    if selection == "cancel":
        # Remove this Pokemon and go back to the registration
        # selection stage.
        lastCatchAction.caughtPokemon = None
        basePlayer.save()
        return catch_prompt_for_slot(userid, lastCatchAction)

    energyType = EnergyType(selection)
    lastCatchAction.secondSpecialization = energyType
    lastCatchAction.resolved = True
    basePlayer.save()

    return catch_finalize(lastCatchAction)

def catch_finalize(action: CatchAction):
    # Assume all of the checks pass at this point.
    species = action.species
    caughtPokemon = action.caughtPokemon
    ball = ItemCatalog[action.ball].displayName
    specialized = action.secondSpecialization
    contest = action.contest
    contestPoints = action.contestPoints

    if contest:
        gameState = GameState.load()
        gameState.registerBugCatch(species)
        gameState.save()

    displayName = (caughtPokemon.displayName if caughtPokemon
                   else SpeciesMap[species].displayName)
    description = f"You caught a {displayName} in a {ball}!"

    if caughtPokemon:
        regStatus = caughtPokemon.registration
        description += f" You have designated it as a {regStatus.value} Pokemon."
        if caughtPokemon.uniqueCatch:
            description += ("\n\nThis Pokemon you have caught is rarer than rare, "
                            "that much you know - possibly even unique. **Nobody, "
                            "not even you, will ever catch a second Pokemon of this "
                            "species.** You also sense that your good fortune as an "
                            "explorer may have just run out. **You will not be able "
                            "to discover another unique species.**")
        if caughtPokemon.shiny:
            description += ("\n\nWhat's this?! These colors! You've caught a "
                            "**shiny** Pokemon! What incredible luck!")
        if specialized:
            description += ("\n\nIn catching this Pokemon, you have chosen "
                            f"**{specialized.name}** as your second type "
                            "specialization.")
    if contest:
        description += (f"\n\nThis catch has awarded you {contestPoints} Bug "
                        "Catcher Points in the Bug Catching Contest!")

    embed = Embed(title="You caught a Pokemon!",
                  description=description,
                  color=CardType.Trainer)
    embed.set_thumbnail("https://www.svg.com/img/gallery/every-pok-ball-ranked-worst-to-first/intro-1667081798.jpg")

    return {ReturnField.Embeds: [embed]}

def catch_status_backend(userid: str, pokemon: str):
    pass

def bug_contest_history_backend():
    gameState = GameState.load()
    recentCatches = gameState.bugCatches
    if not recentCatches:
        return {
            ReturnField.Message: ("No Pokemon have been caught. Get out there and be the "
                                  "first to participate in the contest!")
        }
    catchString = "\n".join([f"{i+1}. {SpeciesMap[pkmn].displayName}"
                             for i, pkmn in enumerate(recentCatches)])
    msg = f"The most recent contest catches:\n\n{catchString}"
    return {ReturnField.Message: msg}

def catchablepokemon4autocomplete(userid: str,
                                  contest: bool = False,
                                  types: list[EnergyType] = None) -> list[dict]:
    # If the player is mid-catch, only show the Pokemon they are
    # catching.
    for action in reversed(BasePlayer.load(userid).queuedActions):
        if isinstance(action, CatchAction) and not action.resolved:
            name = SpeciesMap[action.species].displayName
            value = action.species
            match_words = name.split(" ")
            return [{
                "name": f"{name} (in progress)",
                "value": value,
                "match_words": match_words
            }]
    
    currentPlayer = CurrentPlayer.load(userid)
    currentBiome = currentPlayer.currentTile.terrain
    catchablePokemon = getPokemonInBiome(currentBiome)
    playerSurveys = currentPlayer.surveyDiscoveries
    for pokemon, biomes in playerSurveys.items():
        if currentBiome in biomes:
            if pokemon not in catchablePokemon:
                catchablePokemon.append(pokemon)
    # Filter out any Pokemon that aren't type matches.
    filteredCatchablePokemon = []
    if types:
        typeSet = set(types) if types else None
        for pokemon in catchablePokemon:
            pokeTypes = SpeciesMap[pokemon].types
            if typeSet.isdisjoint(pokeTypes):
                continue
            filteredCatchablePokemon.append(pokemon)
    else:
        filteredCatchablePokemon = catchablePokemon
    gameState = GameState.load()
    options = []
    for pokemon in filteredCatchablePokemon:
        # If this Pokemon is a unique catch, only show it under
        # certain circumstances.
        if SpeciesMap[pokemon].uniqueCatch:
            # Only show it if this player has discovered it, but
            # has not yet caught it.
            if pokemon not in gameState.uniqueCatchesFound:
                continue
            if gameState.getUniqueCatchDiscoverer(pokemon) != userid:
                continue
            if pokemon in gameState.uniqueCatchesCaught:
                continue
        pokemonName = SpeciesMap[pokemon].displayName
        catchesLeft = getRemainingCatches(currentPlayer, pokemon, contest)
        name = f"{pokemonName} (catches remaining: {catchesLeft})"
        options.append({
            "name": name,
            "value": pokemon,
            "match_words": pokemonName.split(" ")
        })
    return options

def pokeballs4autocomplete(userid: str, species: str = "") -> list[dict]:
    # If the player is mid-catch, only show the ball they are
    # catching with.
    for action in reversed(BasePlayer.load(userid).queuedActions):
        if isinstance(action, CatchAction) and not action.resolved:
            name = ItemCatalog[action.ball].displayName
            value = action.ball
            match_words = name.split(" ")
            return [{
                "name": name,
                "value": value,
                "match_words": match_words
            }]
    
    currentPlayer = CurrentPlayer.load(userid)
    options = []
    for item in currentPlayer.inventory:
        if ItemType.PokeBall in item.types:
            if item.name == "contest-ball":
                continue
            catchRate = getCatchRate(userid, item.name, species)
            name = f"{item.displayName} (catch rate: {catchRate}, balls remaining: {item.quantity})"
            value = item.name
            match_words = item.displayName.split(" ")
            options.append({
                "name": name,
                "value": value,
                "match_words": match_words
            })
    return options

def catchesinprogress4autocomplete(userid: str) -> list[dict]:
    pass
