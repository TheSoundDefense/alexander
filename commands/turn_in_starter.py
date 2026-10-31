from interactions import Embed

from coreclasses.Action import TurnInStarterAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from enums.items import Badge
from enums.messages import ReturnField, CardType
from enums.player import Start
from info.gyms import badge_info
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.compare import matchFound
from utils.message_utils import error_embed, format_list_with_and


def turn_in_starter_backend(userid: str, pokemonid: str):
    basePlayer = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

        # Make sure pokemonid matches a pokemon in the player's party
    try:
        pokemon = currentPlayer.getPokemon(pokemonid)
    except PokemonNotFoundException:
        return error_embed(f"No Pokemon with the entered ID {pokemonid} was found in your party.")

    # Make sure the player has a Gym trainer start
    if basePlayer.start != Start.GymTrainer:
        return error_embed("Why're you trying to turn in a starter? You're not even a Gym trainer, you "
                           "don't have to worry about this stuff.")

    # Make sure the player hasn't already turned in a starter
    if currentPlayer.turnedInStarter:
        return error_embed(f"You already turned in your starter! Why are you trying to turn in another one? "
                           f"Do you not love {pokemon.displayName}?")

    # Make sure the selected pokemon is a starter
    if not pokemon.starter:
        return error_embed(f"This command is for turning in a starter pokemon to a Gym. "
                           f"{pokemon.displayName} is not your starter.")

    # Make sure the pokemon has the required number of battles
    if pokemon.battles < 7:
        return error_embed(f"{pokemon.displayName} has only completed {pokemon.battles} battles of the 7 required. "
                           f"Please try again once you've given your starter more battle experience.")

    # Make sure the pokemon has been taught the required number of moves
    if pokemon.tmsUsed < 2:
        return error_embed(f"It looks like you've only taught {pokemon.displayName}... {pokemon.tmsUsed} "
                           f"{'move' if pokemon.tmsUsed == 1 else 'moves'}. You were supposed to teach your starter "
                           f"at least two new moves via TMs or Heart Scales. Please try again once you've taught "
                           f"this pokemon more moves.")

    # Make sure the player is on a tile with a gym
    gym = [badge for badge in Badge if badge_info[badge]['city'] == currentPlayer.currentTile.name]
    if not gym:
        return error_embed("There's no Gym out here! Just where are you trying to turn your starter in?")
    gym = gym[0]

    # Make sure the gym on this tile matches the submitted Pokemon's typing
    eligibleTypes = badge_info[gym]['types'].copy()
    eligibleTypes.append(badge_info[gym]['minorType'])
    if not matchFound(pokemon.getFinalEvoTypes(), eligibleTypes):
        return error_embed(f"You can turn in {format_list_with_and(eligibleTypes)} Types at the "
                           f"{badge_info[gym]['city']} Gym. Your {pokemon.displayName} qualifies as a "
                           f"{format_list_with_and(pokemon.getFinalEvoTypes())} Type, and thus cannot be turned "
                           f"in at this gym. Please find a different gym that will take your starter.")

    # Create the action
    action = TurnInStarterAction(turn=gamestate.turn,
                                 pokemonName=pokemon.nameAndSpecies,
                                 pokemonId=pokemonid)
    basePlayer.queueAction(action)
    basePlayer.save()

    # Create an embed to report back to the player
    resembed = Embed(title=f"Bye-bye, {pokemon.displayName}!",
                     description=f"You've been with {pokemon.displayName} for almost a year now. Through highs and "
                                 f"lows, through thick and thin, you've had each others' backs. From the Start, "
                                 f"though, you knew that, as a Gym Trainer, you'd one day have to say goodbye. "
                                 f"You just never thought it would come so soon.\n\n"
                                 f"Goodbye, {pokemon.displayName}. Do {badge_info[gym]['leader']} "
                                 f"and the {badge_info[gym]['city']} Gym proud!",
                     color=CardType.Explorer)
    resembed.set_thumbnail(pokemon.spriteImageUrl)
    resembed.set_image("https://archives.bulbagarden.net/media/upload/thumb/2/25/Ash_Butterfree_Goodbye_BW130.png"
                       "/800px-Ash_Butterfree_Goodbye_BW130.png?20130623063628")

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields
