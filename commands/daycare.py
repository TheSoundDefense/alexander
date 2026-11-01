from interactions import Embed

from coreclasses.Action import DaycareAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer, PokemonNotFoundException
from enums.messages import ReturnField, CardType
from enums.player import Currency
from enums.world import Terrain
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.message_utils import error_embed


def daycare_backend(userid: str, pokemonid: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # Make sure pokemonid matches a pokemon in the player's party
    try:
        pokemon = currentPlayer.getPokemon(pokemonid)
    except PokemonNotFoundException:
        return error_embed(f"No Pokemon with the entered ID {pokemonid} was found in your party.")

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    # Make sure the player is on a Town tile
    if currentPlayer.currentTile.terrain != Terrain.Town:
        return error_embed("There's no daycare out here! You'll have to head into a town to find one.")

    # Make sure the player has 1000 LP to spare
    if currentPlayer.currency[Currency.LeaguePoints] < 1000:
        return error_embed(f"You don't have enough money to afford daycare services! The daycare charges 1000 LP "
                           f"per pokemon, and you only have {currentPlayer.currency[Currency.LeaguePoints]} LP.")

    # Make sure the pokemon isn't already above the player's pokemon level
    if pokemon.level >= currentPlayer.pokemonLevel:
        return error_embed(f"What do you need the daycare for? Your {pokemon.displayName} is level {pokemon.level} "
                           f"-- raising it to your bond level of {currentPlayer.pokemonLevel} won't do a thing!")

    # Create the action
    action = DaycareAction(turn=gamestate.turn,
                           pokemonName=pokemon.nameAndSpecies,
                           pokemonId=pokemonid)
    player.queueAction(action)
    player.save()

    # Create an embed to report back to the player
    resembed = Embed(title=f"{pokemon.displayName}'s daycare time is up!",
                     description=f"The old man has his hands joined behind his back. You crane your head around "
                                 f"him, trying to see if he's holding anything.\n"
                                 f"\"Your {pokemon.displayName} is ready for pickup! That'll be 1000 League Points.\"\n"
                                 f"Maybe it's in the room somewhere? You try looking around as you pay the bill.\n"
                                 f"\"...We're not that kind of daycare, ok? We don't do that here. "
                                 f"It says so on the sign outside! We don't have anything else for you!\"\n"
                                 f"Maybe next time.\n\n"
                                 f"Your {pokemon.nameAndSpecies} is now level {currentPlayer.pokemonLevel}!",
                     color=CardType.Trainer)
    resembed.set_thumbnail('https://media.discordapp.net/attachments/1457436938456928431/1559597305517187253/'
                           'image.psd37.png?ex=6acfa7ad&is=6ace562d&hm=40fed297b4ec7ed60eeb6c6f56e3d94fb161e7'
                           'b8418a553c376858a30f363e12&=&format=webp&quality=lossless')

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields
