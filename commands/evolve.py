from random import random

from interactions import Button, ButtonStyle, Embed, spread_to_rows

from coreclasses.Action import EvolveAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import EvolutionData, Pokemon, SpeciesMap
from enums.messages import CardType, ReturnField
from enums.pokemon import EnergyType, EvolutionMethod, MoveSource, PkmnRegStatus
from info.pokemon import MoveNameMap
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.easy_button import build_easy_button
from utils.message_utils import error_embed, format_list_with_and

def evolve_checks(userid: str, pkmnId: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = currentPlayer.getPokemon(pkmnId)
    if not pkmn.evolutions:
        return False, "The Pokemon you chose has no evolutions!"
    return True, ''

def pokemonCanEvolve(pkmn: Pokemon, evo: EvolutionData, player: CurrentPlayer):
    if pkmn.level < evo.evolution_level:
        return False
    if evo.evolution_type == EvolutionMethod.UseItem:
        if not player.getItem(evo.evolution_item):
            return False
    elif evo.evolution_type == EvolutionMethod.TurnsOnTeam:
        turnsRequired = evo.evolution_turns
        sootheBell = not not player.getItem("soothe-bell")
        if sootheBell:
            turnsRequired = turnsRequired // 2
        if pkmn.ball == "friend-ball":
            turnsRequired -= 1
        elif pkmn.ball == "luxury-ball":
            turnsRequired = 1
        # Implement a minimum 1-turn requirement.
        turnsRequired = max(turnsRequired, 1)
        # Override the minimum if the player has the Soothe Bell and
        # used the Luxury Ball.
        if pkmn.ball == "luxury-ball" and sootheBell:
            turnsRequired = 0
        if pkmn.turnsInParty < turnsRequired:
            return False
    elif evo.evolution_type == EvolutionMethod.IvanEvent:
        # TODO: figure this out later.
        return False
    elif evo.evolution_type == EvolutionMethod.OpenSlot:
        # Shedinja doesn't directly evolve from anything.
        return False
    return True

def evolutionMatchesType(species: str, player: CurrentPlayer) -> bool:
    pkmn = SpeciesMap[species]
    types = pkmn.getAllTypes() + pkmn.getFinalEvoTypes()
    for energyType in types:
        if energyType in player.types:
            return True
    return False

def evolve_backend(userid: str, pkmnId: str):
    ok, err = evolve_checks(userid, pkmnId)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = currentPlayer.getPokemon(pkmnId)
    evolutionsString = "\n".join([e.getDisplayString() for e in pkmn.evolutions])
    possibleEvolutions = [e.evolves_into for e in pkmn.evolutions
                          if pokemonCanEvolve(pkmn, e, currentPlayer)
                          and (evolutionMatchesType(e.evolves_into, currentPlayer)
                               or pkmn.registration == PkmnRegStatus.Utility)]
    if not possibleEvolutions:
        errMessage = (f"{pkmn.displayName} has the following evolutions:\n\n"
                      f"{evolutionsString}\n\n"
                      f"{pkmn.displayName} is not eligible to evolve at this time.")
        return {ReturnField.Message: errMessage}

    buttons = []
    for evo in possibleEvolutions:
        displayName = SpeciesMap[evo].displayName
        normalizedId = pkmnId.replace("-","_")
        normalizedSpecies = evo.replace("-","_")
        buttons.append(build_easy_button("evolutionselect",
                                         f"Evolve into {displayName}",
                                         normalizedId,
                                         normalizedSpecies))
    buttons.append(Button(style=ButtonStyle.SECONDARY,
                          label="Cancel",
                          custom_id="evolutioncancel"))

    # Look for evolutions that are not type-eligible.
    typeEvoString = ""
    for evo in pkmn.evolutions:
        if not evolutionMatchesType(evo.evolves_into, currentPlayer):
            evoTypes = SpeciesMap[evo.evolves_into].types
            evoName = SpeciesMap[evo.evolves_into].displayName
            evoTypeInfo = ", ".join([t.value for t in evoTypes])
            evoString = f"{evoName}'s types ({evoTypeInfo}) do not match the player's types.\n"
            typeEvoString += evoString
    if typeEvoString:
        typeEvoString += "\n"

    # Check for Shedinja.
    shedinjaString = ""
    if pkmn.species == "nincada":
        hasSpace = len(currentPlayer.battleParty) < 6
        hasBall = not not currentPlayer.getItem("poke-ball")
        if not hasSpace:
            shedinjaString = ("**WARNING:** you do not have any space in "
                              "your battle party. You will not receive a "
                              "Shedinja after this evolution.\n\n")
        elif not hasBall:
            shedinjaString = ("**WARNING:** you do not have a spare Poke "
                              "Ball. You will not receive a Shedinja after "
                              "this evolution. (A basic-level Poke Ball "
                              "is required.)\n\n")
        else:
            typeMatch = not set([EnergyType.Bug, EnergyType.Ghost]).isdisjoint(currentPlayer.types)
            openType = len(currentPlayer.types) < 2
            typeString = ""
            if not typeMatch:
                if openType:
                    typeString += (" Because you do not have a Bug or Ghost "
                                   "specialization, Shedinja will automatically be "
                                   "designated as a Trade Pokemon. You will need to "
                                   "choose a Bug or Ghost specialization with the "
                                   "`add_second_specialization` command if you want "
                                   "Shedinja to be a Battle Pokemon.")
                else:
                    typeString = (" Because you do not have a Bug or Ghost specialization, "
                                  "Shedinja will automatically be designated as a "
                                  "Trade Pokemon.")
            shedinjaString = ("As part of this evolution, you will receive "
                              "a Shedinja. It will consume one Poke Ball "
                              f"and take up a slot in your party.{typeString}\n\n")
    message = (f"{pkmn.displayName} has the following evolutions:\n\n"
               f"{evolutionsString}\n\n{typeEvoString}{shedinjaString}"
               f"Would you like to evolve {pkmn.displayName}?")
    return {
        ReturnField.Message: message,
        ReturnField.Components: spread_to_rows(*buttons)
    }

def evolve_chosen_evolution(userid: str, pkmnId: str, newSpecies: str):
    ok, err = evolve_checks(userid, pkmnId)
    if not ok:
        return error_embed(err)

    currentPlayer = CurrentPlayer.load(userid)
    pkmn = currentPlayer.getPokemon(pkmnId)
    possibleEvolutions = [e for e in pkmn.evolutions
                            if pokemonCanEvolve(pkmn, e, currentPlayer)]
    evoData = None
    for evo in possibleEvolutions:
        if evo.evolves_into == newSpecies:
            evoData = evo
            break
    if not evoData:
        newDisplayName = SpeciesMap[newSpecies].displayName
        return error_embed(f"For some reason, {pkmn.displayName} can no "
                           f"longer evolve into {newDisplayName}.")
    itemUsed = (evoData.evolution_item
                if evoData.evolution_type == EvolutionMethod.UseItem
                else "")

    # Look for evolution-learned moves. (Form Change moves count.)
    newMoves = []
    for move in SpeciesMap[newSpecies].moves:
        if move.move_learn_method in [MoveSource.Evolution, MoveSource.FormChange]:
            newMoves.append(move.name)
    # Look for moves the new evolution would have learned at this level.
    newMoves += SpeciesMap[newSpecies].getNewMoves(pkmn.level-1, pkmn.level)
    shedinja = None
    if pkmn.species == "nincada":
        hasSpace = len(currentPlayer.battleParty) < 6
        hasBall = not not currentPlayer.getItem("poke-ball")
        if hasSpace and hasBall:
            shiny = random() >= 0.95
            typeMatch = not set([EnergyType.Bug, EnergyType.Ghost]).isdisjoint(currentPlayer.types)
            regStatus = PkmnRegStatus.Battle if typeMatch else PkmnRegStatus.Trade
            shedinja = Pokemon.createNewCatch(species="shedinja",
                                              level=pkmn.level,
                                              trainerName=currentPlayer.playerName,
                                              registration=regStatus,
                                              ball="poke-ball",
                                              shiny=shiny)

    basePlayer = BasePlayer.load(userid)
    action = EvolveAction(turn=GameState.load().turn,
                          pkmnId=pkmnId,
                          pkmnName=pkmn.displayName,
                          newSpecies=newSpecies,
                          newMoves=newMoves,
                          item=itemUsed,
                          shedinja=shedinja)
    basePlayer.queueAction(action)
    basePlayer.save()

    newDisplayName = SpeciesMap[newSpecies].displayName
    moveListString = format_list_with_and([MoveNameMap[m] for m in newMoves])
    moveString = f"\n\nYour Pokemon learned the following moves: {moveListString}"
    successEmbed = Embed(title=f"What? {pkmn.displayName} is evolving!",
                         description=(f"Congratulations! Your {pkmn.displayName} "
                                      f"evolved into {newDisplayName}!{moveString}"),
                         color=CardType.Trainer)
    successEmbed.set_thumbnail(SpeciesMap[newSpecies].speciesImageUrl)
    embeds = [successEmbed]
    if shedinja:
        shedEmbed = Embed(title="A second Pokemon?!",
                          description=(f"The evolution of {pkmn.displayName} has "
                                       "caused a Shedinja to appear! Lucky you!"),
                          color=CardType.Trainer)
        shedEmbed.set_thumbnail(SpeciesMap["shedinja"].speciesImageUrl)
        embeds.append(shedEmbed)
    return {ReturnField.Embeds: embeds}
    