from copy import deepcopy
from pathlib import Path
from random import randint

from commands.battle_management import reset_rated_signups_backend
from commands.card import trainer_card_backend
from coreclasses.Battle import ActiveBattles, FinishedBattles
from coreclasses.Item import Item, ItemCatalog, InsufficientItemException
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer
from data_private import players_role
from enums.items import ItemType
from enums.messages import ReturnField, CardType
from info.rewards import dexCompletionGoals
from info.state_files import ALL_STATE_FILES, REGISTRY_FILE
from utils.locks import GetStateLock
from utils.registry import PlayerRegistry
from utils.message_utils import PlayerMessage
from utils.state_io import read_state_json, write_state_json, write_backup_state_json, remove_old_state_backups
from interactions import Embed

def endturn_backend():
    registry = PlayerRegistry.load()
    gamestate = GameState.load()

    dexProgress = gamestate.getPokedexCount()
    # Check whether any pokedex completion rewards have been achieved
    rewards = []
    for goal in dexCompletionGoals:
        if gamestate.getPokedexCount() < goal <= dexProgress:
            rewards.append(dexCompletionGoals[goal])

    # Store the end-player-in-progress for easier reference.
    endPlayers: dict[str, BasePlayer] = {}
    for userid, _ in registry:
        basic_player = BasePlayer.load(userid)
        basic_player.writeBackupToFile()

        # Process turn end for players
        endPlayer = basic_player.getTurnEndPlayer()

        # Process pokedex completion rewards
        if 0 in rewards:
            pass  # +1 movement
        if 1 in rewards:
            endPlayer.addItem(Item(name='old-rod', quantity=1))
        if 2 in rewards:
            endPlayer.addItem(Item(name='bike', quantity=1))
        if 3 in rewards:
            endPlayer.addItem(Item(name='soothe-bell', quantity=1))
        if 4 in rewards:
            pass  # mach/acro bike upgrade
        if 5 in rewards:
            endPlayer.addItem(Item(name='good-rod', quantity=1))
        if 6 in rewards:
            pass  # +1 craft yield
        if 7 in rewards:
            pass  # +1 free taxi per turn
        if 8 in rewards:
            pass  # +1 regular action

        # Set max movement
        endPlayer.movement = endPlayer.baseMovement

        endPlayers[userid] = endPlayer

    # Back up gamestate files
    for stateFile in ALL_STATE_FILES:
        if stateFile == REGISTRY_FILE:
            continue
        backup = stateFile.split('.')
        backup = backup[0] + f"_turn{gamestate.turn}_end." + backup[1]
        state = read_state_json(stateFile)
        write_backup_state_json(backup, state)
    remove_old_state_backups(gamestate.turn)

    # Reset gamestate files for new turn
    reset_rated_signups_backend()
    activeBattles = ActiveBattles.load()
    activeBattles.battles = []
    activeBattles.save()
    finishedBattles = FinishedBattles.load()
    finishedBattles.battles = []
    finishedBattles.save()

    # Save the players
    for endPlayer in endPlayers.values():
        endPlayer.save()

    # Update the gamestate turn
    gamestate.advanceTurn()
    gamestate.save()


    # Post a message about the turn ending to the announcements channel
    announcement = Embed(title=f"Dawn of Turn {gamestate.turn}",
                         description=f"<@&{players_role}>s rejoice! The passing of time brings new adventures and "
                                     f"new friends. Your actions and movement are back to full, so battle, explore, "
                                     f"craft, and be all around crazy to your hearts' content!\n\n"
                                     f"Oh, and make sure to register for rated battles quickly -- "
                                     f"you only have 24 hours before sign-ups close!",
                         color=CardType.Explorer)
    announcement.set_image('https://encrypted-tbn0.gstatic.com/images?q=tbn:'
                           'ANd9GcRfs4dfYUsuiZlbqDL8EMtUOfOZ1fLzfVksSEFZQuGmkA&s=10')
    formattedAnnouncement = PlayerMessage(playerEmbeds=[announcement])

    # Return a message to da bawss letting them know the operation was successful
    result_embed = Embed(title=f"Turn {gamestate.turn} begins!",
                         description=f"The turn has been successfully ended. Happy GMing! ;)",
                         color=CardType.Explorer)
    result_embed.set_image('https://media.discordapp.net/attachments/1457436938456928431/1514743350186610840/'
                           'image.psd11.png?ex=6a2c7a2d&is=6a2b28ad&hm=ca8c66b7f51a4022cb5f2e425aba2f675ce3ca'
                           'd894d286930007a4ec516de5f7&=&format=webp&quality=lossless&width=350&height=350')

    # Pokedex progress reward announcement
    formattedPokedexProgressEmbed = None
    if rewards:
        dexProg_embed = Embed(title=f"Fresh meat alert",
                              description=f"blahblahblah",
                              color=CardType.Explorer)
        dexProg_embed.set_image("https://pbs.twimg.com/media/GC3X4auawAAz0Cm.jpg")
        formattedPokedexProgressEmbed = PlayerMessage(playerEmbeds=[dexProg_embed])

    # Event status embed
    formattedEventEmbed = None
    if 5 <= gamestate.turn <= 14:

        # Figure out which event it is (they overlap so I picked tried to balance them)
        if 5 <= gamestate.turn <= 8:
            event = 'fish'
        elif 9 <= gamestate.turn <= 11:
            event = 'bug'
        else:
            event = 'fossil'

        eventEmbed = Embed(title=f"Blah blah evebts blah",
                                description=f"The blahblah is blahing",
                                color=CardType.Explorer)
        eventEmbed.set_image("https://images-wixmp-ed30a86b8c4ca887773594c2.wixmp.com/f/cf2ee033-82b6-4233-"
                                  "9fad-5170ceec3779/dhtzkqu-f75077b7-fb8c-4c26-bfa4-99b6013868ad.png/v1/fill/w_"
                                  "1095,h_730,q_70,strp/leafeon___fanart___pokemon_by_danielbogni_dhtzkqu-pre.jp"
                                  "g?token=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1cm46YXBwOjdlMGQxODg5"
                                  "ODIyNjQzNzNhNWYwZDQxNWVhMGQyNmUwIiwiaXNzIjoidXJuOmFwcDo3ZTBkMTg4OTgyMjY0MzczY"
                                  "TVmMGQ0MTVlYTBkMjZlMCIsIm9iaiI6W1t7ImhlaWdodCI6Ijw9OTAwIiwicGF0aCI6Ii9mL2NmMm"
                                  "VlMDMzLTgyYjYtNDIzMy05ZmFkLTUxNzBjZWVjMzc3OS9kaHR6a3F1LWY3NTA3N2I3LWZiOGMtNGM"
                                  "yNi1iZmE0LTk5YjYwMTM4NjhhZC5wbmciLCJ3aWR0aCI6Ijw9MTM1MCJ9XV0sImF1ZCI6WyJ1cm46"
                                  "c2VydmljZTppbWFnZS5vcGVyYXRpb25zIl19.RFwN66jUFEekkKH5hRUttRtRkwfp9_l-VhDu9jlj"
                                  "NP0")
        formattedEventEmbed = PlayerMessage(playerEmbeds=[eventEmbed])

    playerCards = create_player_cards()

    returnfields = {ReturnField.Embeds: result_embed,
                    ReturnField.Announcement: [formattedAnnouncement],
                    ReturnField.OtherPlayerMessages: playerCards}
    if formattedPokedexProgressEmbed:
        returnfields[ReturnField.Announcement].append(formattedPokedexProgressEmbed)
    if formattedEventEmbed:
        returnfields[ReturnField.Announcement].append(formattedEventEmbed)

    return returnfields

def create_player_cards() -> list[PlayerMessage]:
    """Create a PlayerMessage containing the card for each player."""
    playerRegistry = PlayerRegistry.load()
    messages = []
    for userid, _ in playerRegistry:
        playerCard = trainer_card_backend(userid, card_type=CardType.Trainer)
        playerMessage = PlayerMessage(playerId=userid,
                                      playerMessage=playerCard[ReturnField.Message],
                                      playerEmbeds=playerCard[ReturnField.Embeds])
        messages.append(playerMessage)
    return messages
