import json

from interactions import Attachment, Embed

from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, BasePlayerCache, CurrentPlayer
from coreclasses.Pokemon import SpeciesMap
from coreclasses.Tile import Tile
from enums.messages import CardType, ReturnField
from enums.pokemon import PkmnRegStatus
from utils.files import convertJsonToFile, getPlayerFilePath, getTextAttachment
from utils.locks import GetFileLock
from utils.message_utils import error_embed, format_list_with_and
from utils.registry import PlayerRegistry


def game_end_check():
    gameState = GameState.load()
    if gameState.turn <= 20:
        return True, ""
    else:
        return False, ("The game is now over. The only permitted actions are "
                       "checking your player card, inventory or wallet.\n\n"
                       "Thank you for journeying through Laurum with us!")


def nickname_backend(userid, pokemon_id, new_name) -> dict:
    ok, errMessage = game_end_check()
    if not ok:
        return error_embed(errMessage)
    player = BasePlayer.load(userid)
    pokemon = player.getPokemon(pokemon_id)
    pokemon.name = new_name
    player.save()

    # Generate what the user will receive as a success message
    message = f"Congratulations! Your {pokemon.speciesName} is now called {pokemon.name}."
    embed = pokemon.toEmbed(embedColor=CardType.Trainer,
                            trainerLevel=player.level,
                            bondLevel=player.pokemonLevel)
    return {
        ReturnField.Message: message,
        ReturnField.Embeds: [embed]
    }


def showdown_name_backend(userid, showdownName) -> dict:
    ok, errMessage = game_end_check()
    if not ok:
        return error_embed(errMessage)
    player = BasePlayer.load(userid)
    player.showdownName = showdownName
    player.save()

    message = f"Your Showdown user name has been set to {showdownName}."
    return {ReturnField.Message: message}


def sprite_override_backend(userid, pokemon_id, image_url) -> dict:
    ok, errMessage = game_end_check()
    if not ok:
        return error_embed(errMessage)
    player = BasePlayer.load(userid)
    pokemon = player.getPokemon(pokemon_id)
    pokemon.spriteOverride = image_url
    player.save()

    # Generate what the user will receive as a success message
    message = (f"Congratulations! Your {pokemon.speciesName} is looking mighty fresh, indeed.")
    embed = pokemon.toEmbed(embedColor=CardType.Trainer,
                            trainerLevel=player.level,
                            bondLevel=player.pokemonLevel)
    return {
        ReturnField.Message: message,
        ReturnField.Embeds: [embed]
    }


def change_portrait_backend(userid: str, new_image: str):
    # Change the player's portrait
    baseplayer = BasePlayer.load(userid)
    baseplayer.portrait_url = new_image
    baseplayer.save()

    # Create a message to send back to the user
    result_embed = Embed(title="Portrait Changed",
                         description="You look into the mirror and see someone different. It's a new day. A new you."
                                     "\n\n(You should see your new portrait here. If you don't, try a different url.)",
                         color=CardType.Trainer)
    result_embed.set_image(new_image)

    return_fields = {ReturnField.Embeds: result_embed}
    return return_fields


def my_actions_backend(userid):
    ok, errMessage = game_end_check()
    if not ok:
        return error_embed(errMessage)
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    if not player.queuedActions:
        acts = "You have not taken any actions this turn."
    else:
        acts = '\n'.join([action.displayString for action in player.queuedActions])
    actionsLeft = (f"**{player.allActionsRemaining}**/"
                   f"{player.baseActions + player.baseProfessionActions + player.baseSummerActions} total actions remaining\n"
                   f"**{player.professionActionsRemaining}**/{player.baseProfessionActions} professional actions remaining\n")
    if currentPlayer.freeCrafts:
        actionsLeft += f"**{currentPlayer.freeCrafts}** free craft{'s' if currentPlayer.freeCrafts != 1 else ''} remaining\n"
    if currentPlayer.freeBerryCraftAvailable:
        actionsLeft += f"**1** free berry craft remaining{" (double yield)" if currentPlayer.gymTrainerLevel >= 4 else ''}\n"
    if currentPlayer.freeExplores:
        actionsLeft += (f"**{currentPlayer.freeExplores}** free full survey or search action"
                        f"{'s' if currentPlayer.freeExplores != 1 else ''} remaining\n")
    if currentPlayer.freeSearchAvailable:
        actionsLeft += "**1** free search action remaining\n"
    if currentPlayer.freeRatedBattleAvailable:
        actionsLeft += "**1** free rated battle action remaining\n"
    if player.freeBugActionAvailable:
        actionsLeft += "**1** free bug catching action remaining\n"
    if player.freeFossilActionAvailable:
        actionsLeft += "**1** free excavation action remaining\n"
    if currentPlayer.duelRefundsRemaining:
        refunds_string = f"{currentPlayer.duelRefundsRemaining} duels refundable"
        if currentPlayer.citiesDueled:
            refunds_string += f" (dueled in {format_list_with_and([Tile.fromCoords(city).name 
                                                                   for city in currentPlayer.citiesDueled])})"
    if currentPlayer.aceDiscounts:
        actionsLeft += (f"**{currentPlayer.aceDiscounts}** "
                        f"competitive item{'s' if currentPlayer.aceDiscounts != 1 else ''} 50% off\n")
    if currentPlayer.ride:
        movement = (f"**{currentPlayer.movement + (1 if currentPlayer.rideBonusAvailable else 0)}**/"
                    f"{currentPlayer.getBaseMovement(gamestate) + 1} movement remaining (adjusted for ride Pokemon)\n")
    else:
        movement = f"**{currentPlayer.movement}**/{currentPlayer.getBaseMovement(gamestate)} movement remaining\n"
    routeMovement = f"**{currentPlayer.routeMovement}**/{currentPlayer.baseRouteMovement} route movement remaining"
    message = (f"Your actions this turn:\n\n{acts}\n\n"
               f"{actionsLeft}"
               f"{movement}"
               f"{routeMovement}")
    return {ReturnField.Message: message}


def action_history_backend(userid, turn: int = 0, fullHistory: bool = False):
    ok, errMessage = game_end_check()
    if not ok:
        return error_embed(errMessage)
    if not fullHistory and (turn < 1 or turn >= GameState.load().turn):
        return error_embed("You need to specify a real turn before the current "
                           "turn in order to use this option.")
    player = BasePlayer.load(userid)
    actionHistory = player.readActionHistory()
    historyTitleText = ("**Action History**:"
                        if not turn else
                        f"**Action History (Turn {turn})**:")
    historyText = (f"**{player.playerName}**\n{historyTitleText}\n"
                   + '\n'.join([f"Turn {a.turn}: {a.displayString}" for a in actionHistory
                                if (((not turn) or fullHistory) or a.turn == turn)]))
    return {ReturnField.Message: historyText}


def players_backend():
    def getPlayerString(player: BasePlayer) -> str:
        showdownStr = f" | SD: {player.showdownName}" if player.showdownName else ""
        return f"**{player.playerName}** | {player.discordName}{showdownStr}"
    
    ok, errMessage = game_end_check()
    if not ok:
        return error_embed(errMessage)
    registry = PlayerRegistry.load()
    players = [BasePlayer.load(user[0]) for user in registry]
    players_string = '\n'.join([getPlayerString(p) for p in players])
    description = ''
    if players_string:
        description = '**__All players__:**\n' + players_string
    embed = Embed(
        title="Destined to Defend Players",
        description=description,
        color=CardType.Trainer)

    return {ReturnField.Embeds: embed}

def party4autocomplete(userid):
    player = BasePlayer.load(userid)
    party_autocomplete = []
    team = player.team
    team += player.box
    team += player.pendingFromBox
    for Pkmn in team:
        nickname = Pkmn.name if Pkmn.name else "no nickname"
        species_name = Pkmn.speciesName
        autocomplete_name = f"{species_name} ({nickname})"
        party_autocomplete.append({'name': autocomplete_name,
                                   'value': Pkmn.id,
                                   'match_words': [species_name, nickname.split()]})
    return party_autocomplete


def currentparty4autocomplete(userid: str, battleOnly: bool = False, pendingFromBox: bool = False):
    player = CurrentPlayer.load(userid)
    party_autocomplete = []
    team = player.team
    if pendingFromBox:
        team += player.pendingFromBox
    for Pkmn in team:
        if battleOnly and Pkmn.registration != PkmnRegStatus.Battle:
            continue
        nickname = Pkmn.name if Pkmn.name else "no nickname"
        species_name = Pkmn.speciesName
        autocomplete_name = f"{species_name} ({nickname})"
        party_autocomplete.append({'name': autocomplete_name,
                                   'value': Pkmn.id,
                                   'match_words': [species_name] + nickname.split()})
    return party_autocomplete

def currentpokemon4autocomplete(userid):
    player = CurrentPlayer.load(userid)
    party_autocomplete = []
    for Pkmn in player.team + player.pendingFromBox + player.box:
        nickname = Pkmn.name if Pkmn.name else "no nickname"
        species_name = Pkmn.speciesName
        autocomplete_name = f"{species_name} ({nickname})"
        party_autocomplete.append({'name': autocomplete_name,
                                   'value': Pkmn.id,
                                   'match_words': [species_name] + nickname.split()})
    return party_autocomplete
