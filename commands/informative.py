from interactions import Embed, File
from io import BytesIO
from json import dumps

from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer
from enums.actions import ActionType
from enums.messages import ReturnField, CardType
from enums.player import JsonType
from utils.files import convertJsonToFile
from utils.registry import PlayerRegistry


def leaderboard_backend() -> dict:
    gamestate = GameState.load()
    registry = PlayerRegistry.load()
    players = [CurrentPlayer.load(userid) for userid, _ in registry]

    # Sort out anyone who hasn't done any rated battles (to prevent division by 0 errors)
    players = [player for player in players if player.ratedBattles > 0]

    # Create Ace Standing string
    players.sort(key=lambda x: x.aceStanding, reverse=True)
    standing_str = '\n'.join([str(int(player.aceStanding))
                             + f" {player.playerName[:20]}" for player in players])

    # Create Ace Following string
    players.sort(key=lambda x: x.streamerFollowing, reverse=True)
    following_str = '\n'.join([str(int(player.streamerFollowing))
                             + f" {player.playerName[:20]}" for player in players])

    # Create winrate string
    players.sort(key=lambda x: x.ratedBattles, reverse=True)
    players.sort(key=lambda x: x.ratedWins/x.ratedBattles, reverse=True)
    winrate_str = '\n'.join([str(int(100*player.ratedWins/player.ratedBattles))
                             + f"% ({player.ratedWins}/{player.ratedBattles}) {player.playerName[:20]}" for player in players])

    leaderboard = Embed(title='Ace Leaderboard',
                        description=f'Turn {gamestate.turn}')
    leaderboard.add_field(name="Standing", value=standing_str, inline=True)
    leaderboard.add_field(name="Following", value=following_str, inline=True)
    leaderboard.add_field(name="WR", value=winrate_str, inline=True)

    return_fields = {ReturnField.Embeds: leaderboard}

    return return_fields


def get_user_json(userid: str, type: JsonType = JsonType.BasePlayer) -> dict:
    # Load player file
    if type == JsonType.CurrentPlayer:
        player = CurrentPlayer.load(userid)
    else:
        player = BasePlayer.load(userid)

    # Get the json
    if type == JsonType.ActionHistory:
        playerJson = player.readActionHistory(raw=True)
    else:
        playerJson = player.toJson()

    # Format the json as a file and send it
    playerJsonFile = convertJsonToFile(playerJson, f"{player.playerName}.json")

    return_fields = {ReturnField.File: playerJsonFile}
    return return_fields

def get_all_challenges() -> dict:
    # Get player registry
    playerRegistry = PlayerRegistry.load()
    challenges = []
    for discordId, registryEntry in playerRegistry:
        player = BasePlayer.load(discordId)
        history = player.readActionHistory()
        for action in history:
            if ActionType(action.actionType) != ActionType.CompletedChallenge:
                continue
            actionstring = f"{player.playerName} turn {action.turn}: {action.displayString}"
            challenges.append(actionstring)
    message = '\n'.join(challenges)
    return_fields = {ReturnField.Message: message}
    return return_fields

def commands_backend(commands: dict) -> dict:
    embedsList = []
    for commandGroupName in commands:
        if commandGroupName in ['dtdadmin', 'dtdbot', 'dtdtasksadmin']:
            continue
        commandsText = ""
        for subcommandName in commands[commandGroupName]:
            subcommand = commands[commandGroupName][subcommandName]
            description = f"`/{commandGroupName} {subcommandName}`: {subcommand.sub_cmd_description}\n"
            commandsText += description
        embedsList.append(Embed(title=commandGroupName,
                                description=commandsText,
                                color=CardType.Trainer))
    embedsList.sort(key=lambda m: m.title)
    return_fields = {ReturnField.Embeds: embedsList}
    return return_fields


def get_user_name(userid: str) -> str:
    player = CurrentPlayer.load(userid)
    playername = player.playerName

    return playername
