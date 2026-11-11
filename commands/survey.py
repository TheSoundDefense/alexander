from random import randint, random

from interactions import Embed

from coreclasses.Action import HaulAction, InvestigateAction, SearchAction, SurveyAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import SpeciesMap
from coreclasses.Tile import Tile, WorldMap
from enums.actions import ActionType
from enums.messages import CardType, ReturnField
from enums.pokemon import EnergyType
from enums.world import Terrain
from info.state_files import GAME_STATE_FILE
from info.world import (AltCatchRates, AltSurveyChances, AnglerCoinRewards, CatchRates, EventFishingChances,
                        FishingChances, HiddenBiomes, SurveyChances, UniqueCatches)
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.confirmation import createConfirmationMessage
from utils.locks import GetStateLock
from utils.message_utils import clean_and_split, error_embed, PlayerMessage
from utils.registry import PlayerRegistry


def getCatchRate(species: str, biome: Terrain) -> int:
    if GameState.load().bugContestComplete:
        return AltCatchRates[biome][species]
    return CatchRates[biome][species]

def survey_checks(userid: str, freeAction: bool):
    currentPlayer = CurrentPlayer.load(userid)

    checks = [
        ActionGuard.MidAction(),
        ActionGuard.AppliesAction
    ]
    if not freeAction:
        checks.append(ActionGuard.ActionsRemaining)
    ok, err = execute_single_player_checks(userid, checks)
    if not ok:
        return ok, err

    if freeAction and not currentPlayer.freeExplores:
        return False, "You do not have any free explore actions!"

    currentTile = currentPlayer.currentTile
    if currentTile.terrain in (Terrain.Coastal, Terrain.Ocean):
        return False, ("You can't survey on water! You'll need to `fish` to "
                       "explore the waters of Laurum.")
    if currentTile.terrain == Terrain.SafariPark:
        return False, "Surveying is not allowed in the Safari Park!"
    return True, ''

# Returns: fishingTile (Tile)
def fishing_checks(userid: str,
                   fishingCoords: str,
                   freeAction: bool,
                   contest: bool = False,
                   professionalAction: bool = False):
    checks = [
        ActionGuard.MidAction,
        ActionGuard.AppliesAction
    ]
    if not freeAction:
        checks.append(ActionGuard.ActionsRemaining)
    if professionalAction:
        checks.append(ActionGuard.ProfessionActionsRemaining)
    if contest:
        checks.append(ActionGuard.IllegalInSummer)
    ok, err = execute_single_player_checks(userid, checks)
    if not ok:
        return ok, err, None

    currentPlayer = CurrentPlayer.load(userid)
    if freeAction and not currentPlayer.freeExplores:
        return False, "You do not have any free explore actions!", None

    if fishingCoords not in WorldMap:
        return False, ("We have no idea where you're trying to fish. "
                       "Are you on another planet or something?"), None

    fishingTile = Tile.fromCoords(fishingCoords)
    fishingBiome = fishingTile.terrain
    validTerrains = [Terrain.Ocean, Terrain.Coastal]
    if contest:
        validTerrains.append(Terrain.Whirlpool)
    if fishingBiome not in validTerrains:
        return False, ("You can't fish on dry land! Use the `survey` command "
                       "to search for Pokemon on land."), None
    if not GameState.load().getPokedexCount() >= 40:
        return False, ("You can't fish until you get access to a fishing rod! "
                       "You and your compatriots will need to discover more Pokemon."), None
    currentTile = currentPlayer.currentTile
    if currentTile != fishingTile and not currentTile.isNeighborOf(fishingTile):
        return False, ("You're too far away from that spot to fish in it! "
                       "Try fishing somewhere a little closer."), None
    return True, '', fishingTile

# This function works with both surveys and fishing. It performs a single
# roll and returns a Pokemon or None.
def rollSurveyResult(terrain: Terrain, chances: list[dict], forceNew: bool = False) -> str | None:
    finalChances = []
    if forceNew:
        # We need to guarantee the user finds a new species, if there is one.
        gameState = GameState.load()
        for option in chances:
            if gameState.isNewPokemon(option["pokemon"]):
                finalChances.append(option)
        # If there's only one option, return it right away.
        if len(finalChances) == 1:
            return finalChances[0]["pokemon"]
        # If there are no new species here, try again for new species in
        # this biome specifically.
        if not finalChances:
            gameState = GameState.load()
            for option in chances:
                if gameState.isNewPokemonForBiome(option["pokemon"], terrain):
                    finalChances.append(option)
            # If there's only one option, return it right away.
            if len(finalChances) == 1:
                return finalChances[0]["pokemon"]
    # If there are no new species here, revert back to the original
    # roll table.
    if not finalChances:
        finalChances = chances

    totalChance = 0
    for chance in finalChances:
        totalChance += chance["chance"]

    roll = random()

    # EmptyDesert is the one terrain where nothing can be returned.
    if terrain == Terrain.EmptyDesert and roll > finalChances[0]["chance"]:
        return None

    roll *= totalChance
    runningChance = 0
    chosenPokemon = None
    for option in finalChances:
        runningChance += option["chance"]
        if roll < runningChance:
            chosenPokemon = option["pokemon"]
            break
    # If we don't have a chosen Pokemon at this point, it was likely a
    # precision-related error. Choose the last Pokemon.
    if not chosenPokemon:
        chosenPokemon = finalChances[-1]["pokemon"]

    return chosenPokemon

def getBonuses(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    explorerLevel = currentPlayer.explorerLevel
    bonusPoints = 0
    if explorerLevel >= 2:
        bonusPoints += 1
    if explorerLevel >= 3:
        bonusPoints += 1
    if explorerLevel >= 6:
        bonusPoints += 1
    if explorerLevel >= 7:
        bonusPoints += 3

    return bonusPoints

# The Safari Park is handled differently.
def getSafariChances():
    # Combine all discovered CR6 Pokemon into equal chances.
    gameState = GameState.load()
    safariChances = []
    catchRates = AltCatchRates if gameState.bugContestComplete else CatchRates
    for pokemon in gameState.pokedex:
        pokemonFound = False
        for rates in catchRates.values():
            if pokemon in rates and rates[pokemon] == 6:
                pokemonFound = True
                break
        if pokemonFound:
            safariChances.append({
                "pokemon": pokemon,
                "chance": 1
            })
            break
    return safariChances

# This function works with both surveys and fishing. It obtains the full
# survey result and returns all the data needed for an Action.
def getSurveyResult(terrain: Terrain,
                    chances: list[dict],
                    userid: str,
                    forceNew: bool = False):
    # If the player has discovered a unique catch, remove all unique
    # catches from the survey chances.
    gameState = GameState.load()
    removeUniqueCatches = gameState.hasPlayerDiscoveredUniqueCatch(userid)
    # If someone else has discovered a unique catch, ensure nobody else
    # can discover it.
    foundUniqueCatches = list(gameState.uniqueCatchesFound.keys())
    chances = [c for c in chances if c["pokemon"] not in foundUniqueCatches]
    # The number of rolls depends on the player's explorer rank.
    surveyedPokemon = []
    rolls = 1
    currentPlayer = CurrentPlayer.load(userid)
    explorerLevel = currentPlayer.explorerLevel
    if explorerLevel >= 4:
        rolls = 3
    elif explorerLevel >= 2:
        rolls = 2
    for _ in range(rolls):
        if removeUniqueCatches:
            chances = [c for c in chances if not SpeciesMap[c["pokemon"]].uniqueCatch]
        pokemon = rollSurveyResult(terrain=terrain,
                                   chances=chances,
                                   forceNew=forceNew)
        surveyedPokemon.append(pokemon)
        # Only the first roll can be guaranteed.
        forceNew = False
        # If the player just found a unique catch, filter out any
        # remaining unique catches.
        if pokemon and SpeciesMap[pokemon].uniqueCatch:
            removeUniqueCatches = True
    wildPoints = randint(1, 6)

    return (surveyedPokemon, wildPoints)

def survey_backend(userid: str, freeAction: bool):
    ok, err = survey_checks(userid, freeAction)
    if not ok:
        return error_embed(err)

    surveyCoords = CurrentPlayer.load(userid).currentTile.getCoordsString()
    normalizedCoords = surveyCoords.replace(",","__").replace("-","_")

    confText = ("Survey actions cannot be undone. If you proceed, all of "
                "your actions up to this point will be locked in.\n\n"
                "Do you wish to proceed with this survey?")
    confMessage = createConfirmationMessage("surveyconfirmation",
                                            confText,
                                            normalizedCoords,
                                            "True" if freeAction else "False")
    return confMessage

def survey_confirmed(userid: str, coords: str, freeAction: bool):
    ok, err = survey_checks(userid, freeAction)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    surveyTile = Tile.fromCoords(coords)
    if surveyTile != currentPlayer.currentTile:
        return error_embed("You seem to have moved since you initiated this "
                           "survey action. The action has been cancelled.")

    surveyChances = SurveyChances[surveyTile.terrain]
    # The survey chances for Tangled Nest change after the bug catching
    # competition.
    gameState = GameState.load()
    if gameState.bugContestComplete:
        surveyChances = AltSurveyChances[surveyTile.terrain]
    # If the user is in the Safari Zone, the chances are acquired
    # differently.
    if surveyTile.terrain == Terrain.SafariPark:
        surveyChances = getSafariChances()
    # If the user is explorer rank 7 or higher, their first survey is
    # guaranteed to return a new Pokemon if one exists in this biome.
    basePlayer = BasePlayer.load(userid)
    forceNew = False
    if currentPlayer.explorerLevel >= 7:
        forceNew = True
        for action in basePlayer.queuedActions:
            if (isinstance(action, SurveyAction) or isinstance(action, InvestigateAction)) and action.forceNew:
                forceNew = False

    surveyedPokemon, wildPoints = getSurveyResult(surveyTile.terrain,
                                                  surveyChances,
                                                  userid,
                                                  forceNew)
    bonusPoints = getBonuses(userid)

    gameState = GameState.load()
    action = SurveyAction(coords=surveyTile.getCoordsString(),
                          surveyResults=surveyedPokemon,
                          wildPoints=wildPoints+bonusPoints,
                          turn=gameState.turn,
                          fishing=False,
                          forceNew=forceNew,
                          freeAction=freeAction)
    basePlayer.queueAction(action)
    basePlayer.save()

    surveyResults = []
    surveyBiome = surveyTile.terrain
    # Filter out the unique catch, if there is one. That will be handled
    # differently.
    uniqueCatch = None
    for pokemon in surveyedPokemon:
        if not pokemon:
            continue
        if SpeciesMap[pokemon].uniqueCatch:
            uniqueCatch = pokemon
            break
    if uniqueCatch:
        surveyedPokemon = [p for p in surveyedPokemon if p != uniqueCatch]
    with GetStateLock(GAME_STATE_FILE):
        gameState = GameState.load()
        # If we're in the desert, do some filtering.
        if surveyTile.terrain == Terrain.EmptyDesert:
            if any([True for p in surveyedPokemon if not not p]):
                surveyedPokemon = [p for p in surveyedPokemon if not not p]
            else:
                surveyedPokemon = [None]
        for pokemon in surveyedPokemon:
            if not pokemon:
                surveyResults.append("Nothing. It's hard finding Pokemon in an empty desert.")
            else:
                surveyResult = (f"{SpeciesMap[pokemon].displayName} "
                                f" (Catch Rate: {getCatchRate(pokemon, surveyBiome)})")
                discoveryString = ""
                if gameState.isNewPokemon(pokemon):
                    discoveryString = " (new species!)"
                elif gameState.isNewPokemonForBiome(pokemon, surveyTile.terrain):
                    discoveryString = " (new species for this biome!)"
                if discoveryString:
                    gameState.queueDiscoveredPokemon(pokemon, surveyTile.terrain)
                    surveyResult += discoveryString
                surveyResults.append(surveyResult)
        gameState.save()
    surveyResultString = "\n".join(surveyResults)
    # A special message for those in the Empty Desert.
    delibirdMessage = ""
    if (surveyTile.terrain == Terrain.EmptyDesert and
        any([s for s in surveyResults if "Nothing" not in s])):
        delibirdMessage = " the only thing worse than finding nothing at all"
    bonusPointsMessage = ("." if bonusPoints == 0
                          else f", plus {bonusPoints} additional Wild Points for your explorer prowess!")
    freeActionMessage = ("" if not freeAction
                         else "\n\nDue to your skills as an explorer, this survey did not cost you an action!")
    embedMessage = (f"While surveying on {surveyTile.getDisplayString()}, you found{delibirdMessage}:\n\n"
                    f"{surveyResultString}\n\n"
                    f"You gained 1 Trainer level and {wildPoints} Wild Points{bonusPointsMessage}"
                    f"{freeActionMessage}")
    successEmbed = Embed(title="You've scoured the land for new Pokemon!",
                         description=embedMessage,
                         color=CardType.Explorer)
    successEmbed.set_thumbnail("https://static.wikia.nocookie.net/ultimatepopculture/images/3/37/RG_Pok%C3%A9dex.png")
    embeds = [successEmbed]

    # If there was a unique catch, add another message.
    if uniqueCatch:
        with GetStateLock(GAME_STATE_FILE):
            gameState = GameState.load()
            gameState.queueDiscoveredPokemon(uniqueCatch, surveyTile.terrain)
            gameState.discoverUniqueCatch(uniqueCatch, userid)
            gameState.save()
        uniqueMessage = UniqueCatches[uniqueCatch]
        uniqueEmbed = Embed(title="A mysterious encounter...",
                            description=uniqueMessage,
                            color=CardType.Explorer)
        embeds.append(uniqueEmbed)
    return {
        ReturnField.Embeds: embeds
    }

def fishing_backend(userid: str, coords: str, freeAction: bool):
    ok, err, data = fishing_checks(userid, coords, freeAction)
    if not ok:
        return error_embed(err)
    fishingTile = data

    fishingCoords = fishingTile.getCoordsString()
    normalizedCoords = fishingCoords.replace(",","__").replace("-","_")

    confText = ("Fishing actions cannot be undone. If you proceed, all of "
                "your actions up to this point will be locked in.\n\n"
                "**This action will not count for the fishing contest.** "
                "To participate in that, use `/dtdcontest haul_in_catch`.\n\n"
                "Do you wish to proceed with fishing here?")
    confMessage = createConfirmationMessage("fishingconfirmation",
                                            confText,
                                            normalizedCoords,
                                            "True" if freeAction else "False")
    return confMessage

def fishing_confirmed(userid: str, coords: str, freeAction: bool):
    ok, err, data = fishing_checks(userid, coords, freeAction)
    if not ok:
        return error_embed(err)
    fishingTile = data

    currentPlayer = CurrentPlayer.load(userid)
    surveyChances = FishingChances[fishingTile.terrain]
    # If the user is explorer rank 7 or higher, their first survey is
    # guaranteed to return a new Pokemon if one exists in this biome.
    basePlayer = BasePlayer.load(userid)
    forceNew = False
    if currentPlayer.explorerLevel >= 7:
        forceNew = True
        for action in basePlayer.queuedActions:
            if (isinstance(action, SurveyAction) or isinstance(action, InvestigateAction)) and action.forceNew:
                forceNew = False

    surveyedPokemon, wildPoints = getSurveyResult(fishingTile.terrain,
                                                  surveyChances,
                                                  userid,
                                                  forceNew)
    bonusPoints = getBonuses(userid)

    gameState = GameState.load()
    action = SurveyAction(coords=fishingTile.getCoordsString(),
                          surveyResults=surveyedPokemon,
                          wildPoints=wildPoints+bonusPoints,
                          turn=gameState.turn,
                          fishing=True,
                          forceNew=forceNew,
                          freeAction=freeAction)
    basePlayer.queueAction(action)
    basePlayer.save()

    surveyResults = []
    surveyBiome = fishingTile.terrain
    with GetStateLock(GAME_STATE_FILE):
        gameState = GameState.load()
        for pokemon in surveyedPokemon:
            surveyResult = (f"{SpeciesMap[pokemon].displayName} "
                            f" (Catch Rate: {getCatchRate(pokemon, surveyBiome)})")
            discoveryString = ""
            if gameState.isNewPokemon(pokemon):
                discoveryString = " (new species!)"
            elif gameState.isNewPokemonForBiome(pokemon, fishingTile.terrain):
                discoveryString = " (new species for this biome!)"
            if discoveryString:
                gameState.queueDiscoveredPokemon(pokemon, fishingTile.terrain)
                surveyResult += discoveryString
            surveyResults.append(surveyResult)
        gameState.save()
    surveyResultString = "\n".join(surveyResults)
    bonusPointsMessage = ("." if bonusPoints == 0
                          else f", plus {bonusPoints} additional Wild Points for your explorer prowess!")
    freeActionMessage = ("" if not freeAction
                         else "\n\nDue to your skills as an explorer, this fishing trip did not cost you an action!")
    embedMessage = (f"While fishing in {fishingTile.getDisplayString()}, you found:\n\n"
                    f"{surveyResultString}\n\n"
                    f"You gained 1 Trainer level and {wildPoints} Wild Points{bonusPointsMessage}"
                    f"{freeActionMessage}")
    successEmbed = Embed(title="You've scoured the sea for new Pokemon!",
                         description=embedMessage,
                         color=CardType.Explorer)
    successEmbed.set_thumbnail("https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSmpW6KcO72yAsR5hI1aNqxFfwlVsS62U3rSGbuZQoc67MFx7QYPa2uq78&s=10")
    return {
        ReturnField.Embeds: [successEmbed]
    }

def haul_backend(userid: str, coords: str, profession: bool):
    ok, err, data = fishing_checks(userid=userid,
                                   fishingCoords=coords,
                                   freeAction=False,
                                   contest=True,
                                   professionalAction=profession)
    if not ok:
        return error_embed(err)
    fishingTile = data

    gameState = GameState.load()
    if gameState.turn < 6:
        return error_embed("Fishing contest? What do you mean? Maybe "
                           "on turn 6...")
    if gameState.turn > 9:
        return error_embed("The fishing contest is now over. We hope you "
                           "caught something exciting!")

    fishingCoords = fishingTile.getCoordsString()
    normalizedCoords = fishingCoords.replace(",","__").replace("-","_")

    confText = ("Fishing actions cannot be undone. If you proceed, all of "
                "your actions up to this point will be locked in.\n\n"
                "This action is specifically for the fishing contest. You "
                "will not advance the Pokedex by hauling in a catch.\n\n"
                "Do you wish to proceed with fishing here?")
    confMessage = createConfirmationMessage("haulconfirmation",
                                            confText,
                                            normalizedCoords,
                                            "True" if profession else "False")
    return confMessage

def haul_confirmed(userid: str, coords: str, profession: bool):
    ok, err, data = fishing_checks(userid=userid,
                                   fishingCoords=coords,
                                   freeAction=False,
                                   contest=True,
                                   professionalAction=profession)
    if not ok:
        return error_embed(err)
    fishingTile = data

    gameState = GameState.load()
    if gameState.turn < 6:
        return error_embed("Fishing contest? What do you mean? Maybe "
                           "on turn 6...")
    if gameState.turn > 9:
        return error_embed("The fishing contest is now over. We hope you "
                           "caught something exciting!")

    currentPlayer = CurrentPlayer.load(userid)
    if fishingTile.terrain == Terrain.Whirlpool:
        fishingChances = EventFishingChances[Terrain.Ocean]
    else:
        fishingChances = EventFishingChances[fishingTile.terrain]

    fishedPokemon = rollSurveyResult(fishingTile.terrain,
                                     fishingChances)

    # Obtain the modified weight.
    catchWeight = SpeciesMap[fishedPokemon].weight / 10.0
    catchVariance = ((randint(-20, 20) + 100) / 100)
    catchWeight *= catchVariance
    if currentPlayer.fishingContestData:
        catchWeight *= currentPlayer.fishingContestData.getWeightMultiplier()

    # Convert to coins.
    anglerCoins = 0
    for weight, coins in AnglerCoinRewards.items():
        if catchWeight < weight:
            break
        anglerCoins = coins

    wildPoints = randint(1, 6)
    bonusPoints = getBonuses(userid)

    # If the player caught a Gyarados, the action is unresolved until
    # a GM battles the player.
    resolved = fishedPokemon != "gyarados"

    action = HaulAction(coords=coords,
                        pokemon=fishedPokemon,
                        wildPoints=wildPoints+bonusPoints,
                        anglerCoins=anglerCoins,
                        weight=catchWeight,
                        turn=gameState.turn,
                        professionAction=profession,
                        success=resolved,
                        resolved=resolved)
    basePlayer = BasePlayer.load(userid)
    basePlayer.queueAction(action)
    basePlayer.save()

    previousWeight = (currentPlayer.fishingContestData.heaviestWeight
                      if currentPlayer.fishingContestData
                      else 0)
    newRecord = catchWeight > previousWeight

    if resolved:
        if catchWeight < 10:
            title = "You fished up a small fry!"
        elif catchWeight < 80:
            title = "You caught a fish thiiiiiis big!"
        else:
            title = "Whoa, that's a big one!"
        displayName = SpeciesMap[fishedPokemon].displayName
        recordString = (f"\n\nYou set a new personal record with this {catchWeight:.2f} "
                        "kg catch!" if newRecord else "")
        bonusPointsMessage = ("." if bonusPoints == 0
                              else f", plus {bonusPoints} additional Wild Points for your explorer prowess!")
        bondLevelMessage = ", 1 Bond level" if profession else ""
        description = (f"You just fished up a {catchWeight:.2f} kg {displayName}! "
                       f"That's worth {anglerCoins} Angler Coins in the contest!\n\n"
                       f"You gained 1 Trainer level{bondLevelMessage} and {wildPoints} Wild Points{bonusPointsMessage}"
                       f"{recordString}")
        thumbnail = "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcThBkBYhe8yaJ3unjfrzVXTQAh8tX55t6CyKvUVuZehEA&s"
    else:
        title = "Whoa, that's a big waaaAAAAAAUUGH!"
        description = (f"That {catchWeight:.2f} kg fish you just caught is a "
                       "Gyarados! A **very angry** Gyarados! And it's not leaving!\n\n"
                       "A GM will contact you shortly so you can fight off this leviathan.")
        thumbnail = "https://mir-s3-cdn-cf.behance.net/projects/404/dc7322202702517.Y3JvcCwyNDgwLDE5MzksMCww.jpg"

    embed = Embed(title=title,
                  description=description,
                  color=CardType.Explorer)
    embed.set_thumbnail(thumbnail)

    return_fields = {ReturnField.Embeds: [embed]}

    if not resolved:
        gmDesc = (f"{currentPlayer.playerName} ({currentPlayer.discordName}) "
                  "managed to fish up a Gyarados in the contest. They will need "
                  "to battle in order to be freed.")
        gmEmbed = Embed(title="Wild Gyarados spotted!",
                        description=gmDesc)
        gmEmbed.set_thumbnail("https://mir-s3-cdn-cf.behance.net/projects/404/dc7322202702517.Y3JvcCwyNDgwLDE5MzksMCww.jpg")
        gmMessage = PlayerMessage(playerEmbeds=[gmEmbed])
        return_fields[ReturnField.AdminMessages] = [gmMessage]

    return return_fields

def resolve_gyarados_backend(actionAndUser: str, success: bool):
    actionId, userid = actionAndUser.split(' | ')
    basePlayer = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    action: HaulAction = basePlayer.getActionById(actionId)

    # Make sure the action was found
    if not action:
        return error_embed(f"Action with ID {actionId} not found in {basePlayer.playerName} "
                           f"({basePlayer.discordName})'s queued actions; discordID {basePlayer.discordId}")

    # Update the player's action
    action.success = success
    action.resolved = True
    basePlayer.save()

    if not success and currentPlayer.fishingContestData:
        action.weight = action.weight / currentPlayer.fishingContestData.getWeightMultiplier()
    previousWeight = (currentPlayer.fishingContestData.heaviestWeight
                      if currentPlayer.fishingContestData
                      else 0)
    newRecord = action.weight > previousWeight

    # Send an embed back to the player
    recordString = (f"\n\nYou set a new personal record with this {action.weight:.2f} "
                    "kg catch!" if newRecord else "")
    if success:
        bondLevelMessage = ", 1 Bond level" if action.professionAction else ""
        message = (f"You managed to catch the {action.weight:.2f} kg Gyarados! Honestly, a Gyarados. At least the "
                   f"coins are good.\n\n"
                   f"You got 1 Trainer level{bondLevelMessage}, {action.wildPoints} "
                   f"Wild Points and {action.anglerCoins} Angler Coins.{recordString}")
    else:
        bondLevelMessage = ", 1 Bond level" if action.professionAction else ""
        message = (f"You managed to calm the Gyarados enough to weigh it, but it made a mess out of everything, "
                   f"scale included. You're pretty sure that monster of a fish actually weighed weight more than "
                   f"{action.weight:.2f} kg! No choice but to fetch a new scale -- that Gyarados will just have to "
                   f"be recorded at the weight you got.\n\n"
                   f"You got 1 Trainer level{bondLevelMessage}, 0 "
                   f"Wild Points and {action.anglerCoins//2} Angler Coins.{recordString}")

    playerMsg = Embed(title="And so the Gyarados' rage was quelled",
                      description=message,
                      color=CardType.Battle)
    playerMsgObj = [PlayerMessage(playerId=basePlayer.discordId ,playerEmbeds=[playerMsg])]

    # Create a confirmation message to send to the user
    userMsg = Embed(title="Blub blub",
                      description=f"And so {basePlayer.playerName}'s fishing expedition ended in "
                                  f"{'success' if success else 'failure'}.\n"
                                  f"You make an excellent Gyarados. Thank you! :)",
                      color=CardType.Battle)

    return_fields = {ReturnField.Embeds: userMsg,
                     ReturnField.OtherPlayerMessages: playerMsgObj}

    return return_fields


def surveylist_backend(biome: str = "", type: str = ""):
    if not biome and not type:
        return error_embed("You must specify either a biome or a Pokemon type.")
    gameState = GameState.load()
    catchRates = AltCatchRates if gameState.bugContestComplete else CatchRates
    pokemonStr = ""
    terrain = Terrain[biome] if biome else None
    if biome:
        pokemonFound = gameState.getPokemonInBiome(terrain)
        if type:
            energyType = EnergyType(type)
            pokemonFound = [p for p in pokemonFound
                            if energyType in SpeciesMap[p].types]
        if biome == Terrain.ExcavationSite:
            pokemonList = [SpeciesMap[p].displayName for p in pokemonFound]
        else:
            pokemonList = [f"{SpeciesMap[p].displayName} (catch rate: {catchRates[terrain][p]})"
                           for p in pokemonFound]
        pokemonStr = "\n".join(pokemonList)
    elif type:
        energyType = EnergyType(type)
        pokemonList = []
        for pokemon, biomes in gameState.pokedex.items():
            if energyType in SpeciesMap[pokemon].types:
                biomeStr = ", ".join([b.value for b in biomes])
                catchRateStr = ""
                if len(biomes) > 1 or Terrain.ExcavationSite not in biomes:
                    sampleBiome = next(iter([b for b in biomes if b != Terrain.ExcavationSite]))
                    catchRateStr = f" (catch rate: {catchRates[sampleBiome][pokemon]})"
                pokeInfo = f"{SpeciesMap[pokemon].displayName} (found in: {biomeStr}){catchRateStr}"
                pokemonList.append(pokeInfo)
        pokemonStr = "\n".join(pokemonList)

    if biome and type:
        title = f"Survey Report: {terrain.value}, {type} Type"
    elif biome:
        title = f"Survey Report: {terrain.value}"
    else:
        title = f"Survey Report: {type} Type"
    embed = Embed(title=title,
                  description=pokemonStr,
                  color=CardType.Explorer)
    return {ReturnField.Embeds: [embed]}

def fishingtiles4autocomplete(userid: str, contest: bool = False):
    currentPlayer = CurrentPlayer.load(userid)
    currentTile = currentPlayer.currentTile
    neighbors = [t for _, t in currentTile.getAllNeighbors()]
    candidatesTiles = [currentTile] + neighbors
    options = []
    validTerrains = [Terrain.Coastal, Terrain.Ocean]
    if contest:
        validTerrains.append(Terrain.Whirlpool)
    for candidate in candidatesTiles:
        if candidate.terrain not in validTerrains:
            continue
        name = candidate.getDisplayString()
        value = candidate.getCoordsString()
        match_words = name.replace("(","").replace(")","").replace(","," ")
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options

def foundTerrains4autocomplete():
    gameState = GameState.load()
    foundTerrains: list[Terrain] = []
    for terrain in Terrain:
        if terrain.value not in HiddenBiomes:
            foundTerrains.append(terrain)
            continue
        hiddenCoords = HiddenBiomes[terrain.value]
        if gameState.isHiddenBiomeDiscovered(hiddenCoords):
            foundTerrains.append(terrain)
    options = [{'name': terrain.value,
                'value': terrain.name,
                'match_words': clean_and_split(terrain.value)}
               for terrain in foundTerrains]
    return options

def gyarados4autocomplete():
    registry = PlayerRegistry.load()
    options = []
    processedOptions = []
    for userid, _ in registry:
        player = BasePlayer.load(userid)
        if not any(action.actionType == ActionType.Haul for action in player.queuedActions):
            continue
        for action in player.queuedActions:
            if action.actionType != ActionType.Haul:
                continue
            if action.pokemon != 'gyarados':
                continue
            name = f"{player.playerName} ({player.discordName})"
            userid = player.discordId
            if not action.resolved:
                options.append({
                    "name": name,
                    "value": action.actionId + ' | ' + userid,
                    "match_words": [userid] + clean_and_split(name)
                })
            else:  # Putting completed challenges at the bottom of the list
                processedOptions.append({
                    "name": "[processed] " + name,
                    "value": action.actionId + ' | ' + userid,
                    "match_words": [userid] + clean_and_split(name) + ['processed']
                })
    return options + processedOptions
