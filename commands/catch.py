from random import random

from interactions import Embed, spread_to_rows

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
from utils.locks import GetStateLock
from utils.message_utils import error_embed, unreachable_code_embed

def getCatchRate(userid: str, ball: str, species: str = "") -> int:
    currentPlayer = CurrentPlayer.load(userid)
    if ball == "poke-ball":
        return 1
    if ball in ["great-ball", "friend-ball"]:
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
        pokemonFound = any([p for p in currentPlayer.team + currentPlayer.box + currentPlayer.pendingFromBox
                            if p.species == species])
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

def getRemainingCatches(currentPlayer: CurrentPlayer, pokemon: str) -> int:
    currentBiome = currentPlayer.currentTile.terrain
    catches = currentPlayer.catches
    gameState = GameState.load()
    catchRates = AltCatchRates if gameState.bugContestComplete else CatchRates
    if currentBiome == Terrain.SafariPark:
        catchesLeft = 6
    else:
        catchesLeft = catchRates[currentBiome][pokemon]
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

def catch_checks(userid: str, pokemon: str, ball: str):
    checks = [
        ActionGuard.ActionsRemaining,
        ActionGuard.MidAction(exceptFor=ActionType.Catch)
    ]
    ok, err = execute_single_player_checks(userid, checks)
    if not ok:
        return False, err

    gameState = GameState.load()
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
        if currentPlayer.movement < currentPlayer.getBaseMovement(gameState):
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

def catch_backend(userid: str, pokemon: str, ball: str):
    basePlayer = BasePlayer.load(userid)
    # Look for an unresolved CatchAction.
    lastCatchAction = None
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, CatchAction) and not action.resolved:
            lastCatchAction = action
            break

    if lastCatchAction:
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

    ok, err = catch_checks(userid, pokemon, ball)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    catchesLeft = getRemainingCatches(currentPlayer, pokemon)
    catchRate = getCatchRate(userid, ball, pokemon)

    # If the Pokemon would be caught this turn, we need to
    # send a confirmation message.
    if catchRate >= catchesLeft:
        normalizedPokemon = pokemon.replace("-","_")
        normalizedBall = ball.replace("-","_")
        pokemonName = SpeciesMap[pokemon].displayName
        confText = ("You are about to catch this Pokemon. If you proceed, all "
                    "of your actions up to this point will be locked in.\n\n"
                    f"Are you sure you want to catch this {pokemonName}?")
        confMessage = createConfirmationMessage("catchconfirmation",
                                                confText,
                                                normalizedPokemon,
                                                normalizedBall)
        return confMessage

    # Otherwise, we can create an Action right away.
    remainingCatches = catchesLeft - catchRate
    action = CatchAction(resolved=True,
                         turn=GameState.load().turn,
                         species=pokemon,
                         biome=currentPlayer.currentTile.terrain,
                         ball=ball,
                         remainingCatches=remainingCatches,
                         caughtPokemon=None,
                         locked=False)
    basePlayer.queueAction(action)
    basePlayer.save()

    ballName = ItemCatalog[ball].displayName
    pokemonName = SpeciesMap[pokemon].displayName
    biome = currentPlayer.currentTile.terrain.value
    catchPlural = "catches" if remainingCatches > 1 else "catch"
    description = (f"With your {ballName}, you came closer to catching "
                   f"your sought-after {pokemonName}!\n\n"
                   f"You have {remainingCatches} {catchPlural} left in "
                   f"the {biome} biome before you catch this Pokemon.")
    embed = Embed(title="One step closer!",
                  description=description,
                  color=CardType.Trainer)
    return {ReturnField.Embeds: [embed]}

def catch_confirmed(userid: str, pokemon: str, ball: str):
    ok, err = catch_checks(userid, pokemon, ball)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    catchesLeft = getRemainingCatches(currentPlayer, pokemon)
    catchRate = getCatchRate(userid, ball, pokemon)

    if catchesLeft > catchRate:
        return unreachable_code_embed()

    # Create an unresolved action and save it. Do not create a Pokemon.
    basePlayer = BasePlayer.load(userid)
    action = CatchAction(resolved=False,
                         turn=GameState.load().turn,
                         species=pokemon,
                         biome=currentPlayer.currentTile.terrain,
                         ball=ball,
                         remainingCatches=0,
                         caughtPokemon=None,
                         locked=True)
    basePlayer.queueAction(action)
    basePlayer.save()

    # If this was a unique catch, register in the GameState that it
    # was caught, so it can never be caught again.
    if SpeciesMap[pokemon].uniqueCatch:
        with GetStateLock(GAME_STATE_FILE):
            gameState = GameState.load()
            gameState.catchUniquePokemon(pokemon)
            gameState.save()

    return catch_prompt_for_slot(userid, action)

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
        ReturnField.Components: spread_to_rows(*buttons)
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
    caughtPokemon = action.caughtPokemon
    regStatus = caughtPokemon.registration
    shiny = caughtPokemon.shiny
    ball = ItemCatalog[action.ball].displayName
    specialized = action.secondSpecialization

    description = (f"You caught a {caughtPokemon.displayName} in a {ball}! "
                   f"You have designated it as a {regStatus.value} Pokemon.")
    if caughtPokemon.uniqueCatch:
        description += ("\n\nThis Pokemon you have caught is rarer than rare, "
                        "that much you know - possibly even unique. **Nobody, "
                        "not even you, will ever catch a second Pokemon of this "
                        "species.**")
    if shiny:
        description += ("\n\nWhat's this?! These colors! You've caught a "
                        "**shiny** Pokemon! What incredible luck!")
    if specialized:
        description += ("\n\nIn catching this Pokemon, you have chosen "
                        f"**{specialized.name}** as your second type "
                        "specialization.")

    embed = Embed(title="You caught a Pokemon!",
                  description=description,
                  color=CardType.Trainer)
    embed.set_thumbnail("https://www.svg.com/img/gallery/every-pok-ball-ranked-worst-to-first/intro-1667081798.jpg")

    return {ReturnField.Embeds: [embed]}

def catch_status_backend(userid: str, pokemon: str):
    pass

def catchablepokemon4autocomplete(userid: str) -> list[dict]:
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
    gameState = GameState.load()
    options = []
    for pokemon in catchablePokemon:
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
        catchesLeft = getRemainingCatches(currentPlayer, pokemon)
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
