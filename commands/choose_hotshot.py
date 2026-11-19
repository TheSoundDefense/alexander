import string

from interactions import Embed
from coreclasses.Action import ChooseHotshotPokemonAction, PkmnRegStatus
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from enums.messages import ReturnField, CardType
from enums.player import Currency
from enums.world import Terrain
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.message_utils import error_embed, send_message

def choose_hotshot(userid: string, pokemonid: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()
    

    # Make sure pokemonid matches a pokemon in the player's party
    try:
        pokemon = currentPlayer.getPokemon(pokemonid)
    except PokemonNotFoundException:
        return error_embed(f"No Pokemon with the entered ID {pokemonid} was found in your party.")

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction()])
    if not ok:
        return error_embed(err)

    # Make checks to see if the player is at the required ace rank.

    if currentPlayer.aceTrainerLevel < 7:
        return error_embed(f"You need to be at least an Ace Trainer Level 7 to choose a Hotshot Pokémon. You are currently at Ace Trainer Level {player.aceTrainerLevel}. "
                           f"Go get more wins!")

    # Make checks to see if the player already has a hotshot pokémon. 
        # If they do, return an error message saying they can't choose a another hotshot pokémon.
        # If they've released a hotshot, return an error message communicating that


    for otherPokemon in currentPlayer.team:
        if otherPokemon.hotshot:
            return error_embed(f"You already have a Hotshot Pokémon! It's a one-time thing, I'm afraid!")

    if currentPlayer.previouslyDeclaredHotshot > 1:
            return error_embed(f"I remember. You released your Hotshot, and cannot declare another. Your viewers remember and ask ""what happened to them?"" and you have no answer. "
                                f"I'm afraid you need to live with the consequences.")
    
    # Make the checks to see if the pokémon is a battle pokémon.
    if pokemon.registration != "Battle":
        return error_embed(f"{pokemon.displayName} is not a battle Pokémon! You can only choose a battle Pokémon as your Hotshot Pokémon.")

    # Make the checks to see if the pokémon is a player's starter.
        # If it is, return an error message saying they can't choose their starter as an ace pokémon.

    if pokemon.starter:
        return error_embed(f"{pokemon.displayName} is your starter Pokémon! You can't choose your starter as your Hotshot Pokémon.")

    if pokemon.ace:
        return error_embed(f"{pokemon.displayName} is your Ace Pokémon! You can't choose your Ace as your Hotshot Pokémon.")

    # Create the action
    action = ChooseHotshotPokemonAction(turn=gamestate.turn,
                                   pokemonName=pokemon.nameAndSpecies,
                                   pokemonId=pokemon.id)
    player.queueAction(action)
    player.save()

# Create an embed to report back to the player
    resembed = Embed(title=f"After many battles, training, victories and losses, you take the decision. ",
                     description=f"{pokemon.displayName} will be your Hotshot Pokémon. You feel the conection between you two grow stronger at that moment. "
                                f"With this new connection, you can now use items meant for your Ace or Starter Pokémon with your new Hotshot! Good tidings!",
                     color=CardType.Trainer)
    resembed.set_thumbnail('http://fc03.deviantart.net/fs71/f/2011/027/5/a/eccentric_choice_scarf_ditto_by_nintendo_jr-d386phq.png')

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields    

def eligible_hotshot_pokemon_autocomplete(userid: str, hotshotEligible: bool = True, pendingFromBox: bool = False):
    player = CurrentPlayer.load(userid)
    eligibleHotshotPokemon = []
    team = player.team
    team += player.pendingFromBox
    for Pkmn in team:
        if hotshotEligible and Pkmn.registration != PkmnRegStatus.Battle:
            continue
        if Pkmn.ace or Pkmn.starter or Pkmn.hotshot:
            continue
        nickname = Pkmn.name if Pkmn.name else "no nickname"
        species_name = Pkmn.speciesName
        autocomplete_name = f"{species_name} ({nickname})"
        eligibleHotshotPokemon.append({'name': autocomplete_name,
                                       'value': Pkmn.id,
                                       'match_words': [species_name] + nickname.split()})
    return eligibleHotshotPokemon