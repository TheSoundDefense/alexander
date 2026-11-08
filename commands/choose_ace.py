import string

from interactions import Embed
from coreclasses.Action import ChooseAcePokemonAction, PkmnRegStatus
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from enums.messages import ReturnField, CardType
from enums.player import Currency
from enums.world import Terrain
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.message_utils import error_embed, send_message

def choose_ace(userid: string, pokemonid: str):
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

    # Make checks to see if the player already has an ace pokémon. 
        # If they do, return an error message saying they can't choose a new ace pokémon before releasing their current one.
        # If they've released redeclared an ace, and released the second ace, return an error message communicating that

    for otherPokemon in currentPlayer.team:
        if otherPokemon.ace:
            return error_embed(f"You already have an Ace Pokémon! You can only declare another if you release your current one-- and it's only a one time thing!")
    
    if player.previouslyDeclaredAce > 1:
        return error_embed(f"It was said before, wasn't it? You could only ever declare another ace if you released your current one. "
                            f"You did that, and declared it a second time. Now you wish to declare _again_? That is not possible, I'm afraid.")
        
    # Make the checks to see if the pokémon is a battle pokémon.
    if pokemon.registration != "Battle":
        return error_embed(f"{pokemon.displayName} is not a battle Pokémon! You can only choose a battle Pokémon as your Ace Pokémon.")

    # Make the checks to see if the pokémon is a player's starter.
        # If it is, return an error message saying they can't choose their starter as an ace pokémon.

    if pokemon.starter:
        return error_embed(f"{pokemon.displayName} is your starter Pokémon! You can't choose your starter as your Ace Pokémon.")

    # Create the action
    action = ChooseAcePokemonAction(turn=gamestate.turn,
                                   pokemonName=pokemon.nameAndSpecies,
                                   pokemonId=pokemon.id)
    player.queueAction(action)
    player.save()

# Create an embed to report back to the player
    resembed = Embed(title=f"After many battles, training, victories and losses, you take the decision. ",
                     description=f"{pokemon.displayName} will be your Ace Pokémon. You feel the conection between you two grow stronger at that moment. "
                                f"With this new connection, you can now Terastalize your Ace Pokémon in battle (if unlocked) and use items meant for your Ace or Starter Pokémon.",
                     color=CardType.Trainer)
    resembed.set_thumbnail('https://archives.bulbagarden.net/media/upload/d/d3/Terastal_phenomenon.png')

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields    

def eligible_ace_pokemon_autocomplete(userid: str, aceEligible: bool = False, pendingFromBox: bool = False):
    player = CurrentPlayer.load(userid)
    eligibleAcePokemon = []
    team = player.team
    if pendingFromBox:
        team += player.pendingFromBox
    for Pkmn in team:
        if aceEligible and Pkmn.registration != PkmnRegStatus.Battle:
            continue
        if Pkmn.ace or Pkmn.starter:
            continue
        nickname = Pkmn.name if Pkmn.name else "no nickname"
        species_name = Pkmn.speciesName
        autocomplete_name = f"{species_name} ({nickname})"
        eligibleAcePokemon.append({'name': autocomplete_name,
                                   'value': Pkmn.id,
                                   'match_words': [species_name] + nickname.split()})
    return eligibleAcePokemon