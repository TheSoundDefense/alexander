from copy import deepcopy
from pathlib import Path
from random import randint

from commands.battle_management import reset_rated_signups_backend
from commands.card import trainer_card_backend
from coreclasses.Action import SummerAction
from coreclasses.Battle import ActiveBattles, FinishedBattles
from coreclasses.Item import Item, ItemCatalog, InsufficientItemException
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer
from data_private import players_role
from enums.items import ItemType
from enums.messages import ReturnField, CardType
from enums.player import Currency
from info.rewards import dexCompletionGoals, dexRewardMessages
from info.state_files import ALL_STATE_FILES, REGISTRY_FILE, ACTIVE_BATTLES_STATE_FILE
from info.state_files import ALL_STATE_FILES, REGISTRY_FILE
from utils.confirmation import createConfirmationMessage
from utils.locks import GetStateLock
from utils.registry import PlayerRegistry
from utils.message_utils import PlayerMessage
from utils.state_io import read_state_json, write_state_json, write_backup_state_json, remove_old_state_backups
from interactions import Embed

def endturn_backend():
    turn = GameState.load().turn
    confText = (f"You are about to end turn {turn} and move the game to "
                f"turn {turn+1}.\n\n"
                "This cannot be undone, and if you do it at the wrong "
                "time, fixing it will be **extremely difficult.**\n\n"
                "Are you sure you want to end the turn?")
    message = createConfirmationMessage("endturnconfirmation", confText)
    return message

def endturn_confirmed():
    registry = PlayerRegistry.load()
    gamestate = GameState.load()

    dexProgress = gamestate.getFullPokedexCount()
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
            endPlayer.addItem(Item(name='old-rod', quantity=1, untradeableQuantity=1))
        if 2 in rewards:
            endPlayer.addItem(Item(name='bike', quantity=1, untradeableQuantity=1))
        if 3 in rewards:
            endPlayer.addItem(Item(name='soothe-bell', quantity=1, untradeableQuantity=1))
        if 4 in rewards:
            endPlayer.addItem(Item(name='bike-voucher', quantity=1, untradeableQuantity=1))
        if 5 in rewards:
            endPlayer.addItem(Item(name='good-rod', quantity=1, untradeableQuantity=1))
        if 6 in rewards:
            pass  # +1 craft yield
        if 7 in rewards:
            pass  # +1 free taxi per turn
        if 8 in rewards:
            pass  # +1 regular action

        # Award start-of turn money from professions
        endPlayer.currency[Currency.LeaguePoints] += 40 * endPlayer.internTaskCount
        if endPlayer.aceTrainerLevel >= 3:
            endPlayer.currency[Currency.LeaguePoints] += 60 * endPlayer.ratedWins
        endPlayer.currency[Currency.LeaguePoints] += 20 * endPlayer.aceNewStarCount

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
    activeBattles.battles = {}
    finishedBattles = FinishedBattles.load()
    finishedBattles.battles = []

    # Reset the gym challenge counters
    gamestate.challengeCounts = gamestate.defaultChallengeCounts

    # End the summer
    gamestate.summer = False

    # Update the gamestate turn
    gamestate.advanceTurn()

    # If the bug catching contest just started, give every
    # player 15 Contest Balls.
    if gamestate.turn == 9:
        for endPlayer in endPlayers.values():
            endPlayer.addItem(Item('contest-ball', 15))

    # Update player movement.
    for endPlayer in endPlayers.values():
        # Reset stipend status
        endPlayer.stipend = False

        # Reset movement
        endPlayer.movement = endPlayer.getBaseMovement(gamestate)
        endPlayer.routeMovement = endPlayer.baseRouteMovement
        endPlayer.rideBonusUsed = False
        endPlayer.bonusGymMovementReceived = False
        endPlayer.taxisRidden = 0

    # Save everything
    for endPlayer in endPlayers.values():
        endPlayer.save()
    activeBattles.save()
    finishedBattles.save()
    gamestate.save()


    # Post a message about the turn ending to the announcements channel
    announcement = Embed(title=f"Dawn of Turn {gamestate.turn}",
                         description=f"<@&{players_role}> rejoice! The passing of time brings new adventures and "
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
        rewardsString = '- ' + '\n- '.join([dexRewardMessages[reward] for reward in rewards])
        dexProg_embed = Embed(title=f"Esteemed trainers of Laurum,",
                              description=f"You have worked hard to expand our knowledge of the pokemon native to "
                                          f"Laurum. In recognition of your recent achievements, the Pokemon League "
                                          f"has authorized the provision of the following to all registered trainers: "
                                          f"\n\n{rewardsString}\n\n"
                                          f"We hope you will continue to survey our land for the good of all those "
                                          f"living in Laurum.\n\n"
                                          f"Thank you for your service,\n"
                                          f"Roland Byrne\n"
                                          f"Laurum Champion",
                              color=CardType.Explorer)
        dexProg_embed.set_image("https://media.discordapp.net/attachments/1457436938456928431/1552388342774243358/"
                                "image.psd31.png?ex=6ab56dce&is=6ab41c4e&hm=e7b32a4d44db88273a3a9308750591a7bd0727"
                                "6c0ac5f388599cde0283e75694&=&format=webp&quality=lossless")
        formattedPokedexProgressEmbed = PlayerMessage(playerEmbeds=[dexProg_embed])

    # Event status embed
    formattedEventEmbed = None
    if 5 <= gamestate.turn <= 14:

        # Figure out which event is relevant this turn (they overlap so I picked tried to balance them)
        if 5 <= gamestate.turn <= 8:
            event = 'fish'
        elif 9 <= gamestate.turn <= 11:
            event = 'bug'
        else:
            event = 'fossil'

        # Craft a message to send about the event depending on what turn it is
        if gamestate.turn == 5:
            description = ("**From today's edition of the popular gossip magazine, the Azur City Herald.**\n\n"
                           "... meanwhile, world-renowned fisherman T. R. Hunt is making a splash recently. "
                           "Our famous celebrity has been riding quite the wave recently, but fears that the "
                           "sport has crested in popularity. In the interests of encouraging the next "
                           "generation's interest in the sea, Hunt has offered up his yacht as a place of "
                           "learning and adventure for a period of several months- at no cost to local trainers! "
                           "All those wishing to take part in this very generous offer should head to the small "
                           "town of Wimble Bay prior to the spring season kicking in.\n\n "
                           "According to our local reporters, the famed and feared fishing fanatic fears failure "
                           "from fluvial fields; scientists say serious situations spanning the seas may start soon. "
                           "Perchance, please practice proper precautions.")
        elif gamestate.turn == 6:
            description = ("*From the front page of Emerald City's most notorious tabloid magazine, The Emerald Bugle.\n\n"
                           "Famed fishing guru T. Hunt's announcement of a fishing contest has driven the trainers "
                           "of Laurum into something of a FRENZY. Hundreds, if not THOUSANDS, of trainers have "
                           "swarmed the coasts and lakes of Laurum, desperate to learn the ancient art from our "
                           "country's greatest master- and, perhaps, to earn themselves the right to bond with one "
                           "of Hunt's famous lines of Water-type Pokemon!\n\n"
                           "The celebrity's offer to host trainers aboard his mega yacht, the Orient, has seen dozens "
                           "of trainers swarming the coasts of Laurum, ready to undertake their education at the "
                           "hand of a master such as Hunt. It's sheer pandemonium over there!\n\n"
                           "To all those aspiring trainers looking to win the contest for themselves, the "
                           "Emerald Bugle has only this to say;\n\n"
                           "Good luck! You're going to need it!*")
        elif gamestate.turn == 7:
            description = ("**Celebrity Fishing Event Facing Legal Action**\n\n"
                           "Local celebrity T. Hunt is facing legal action after a lawsuit was filed in "
                           "Laurum jurisdiction after a fishing contest went awry.\n\n"
                           "Reporters from the Emerald Bugle spoke to the victim in question. He had this to say;\n\n"
                           "\"it was horrible... so many gyarados... why didn't they attack anyone else...\"\n\n"
                           "Unfortunately for the safety of the contest's other participants, our local victim "
                           "has been airlifted to hospital, and will no longer be able to attract "
                           "all Gyarados attacks to himself.\n\n"
                           "**Edit:**\n\n"
                           "The Emerald Bugle would like to apologise for "
                           "calling the timely rescue of Bruce 'unfortunate'.")
        elif gamestate.turn == 8:
            description = ("**Murder on the Orient Yacht**\n\n"
                           "In grim news from the west coast of Laurum, the chief of police of Torne has announced "
                           "the death of Lysen's Gym Leader, Florence Augustine, in suspicious circumstances.\n\n"
                           "Found aboard a private room within the privately-owned yacht of famed celebrity T. Hunt, "
                           "the Gym Leader was found to have suffered from a severe case of poisoning.\n\n"
                           "At the moment, the police have announced no leads on the murder- but everyone out "
                           "in the whirlpool in the past month should make themselves available to the nearest "
                           "police station to establish an alibi, just in case."
                           "\n\n------------------------------------------------------------\n\n"
                           "Pokemon-related incidents are on the rise. Analysis of incident data "
                           "indicates clearly that this spike is composed almost entirely of incidents "
                           "taking place in forests and other densely vegetated habitats.\n\n"
                           "Trainers, if your journey takes you through woodlands, please take extra precautions.\n\n"
                           "-Laurum Branch of the Global Society of Pokemon Rangers")
        elif gamestate.turn == 9:
            description = ("**Fishing Contest Update**\n\n"
                           "Official report from the Laurum Pokemon League.\n\n"
                           "Please be notified that after an extended period of interrogation, new information has "
                           "come to light that has cleared all participating Trainers aboard the Orient of suspicion. "
                           "All Trainers are free to exit and return to the Orient as they desire- though please "
                           "note that League officials have now taken over the investigation, and all "
                           "Trainers should cooperate if requested.\n\n"
                           "A school of Gyarados has been spotted in the area. Though these Gyarados have not shown "
                           "any interest in attacking trainers aboard the yacht, please note that interrupting their "
                           "mourning rituals may result in violent retribution.\n\n"
                           "Please see alternate channel ->LA49281 for new requests regarding the recruitment and "
                           "catching of species of Bug-types for our local Professors.\n\n"
                           "Thank you for your time,\n"
                           "Roland,\n"
                           "Champion of Laurum."
                           "\n\n------------------------------------------------------------\n\n"
                           "Bug-type Pokemon throughout the Laurum Region are exhibiting signs of extreme behavioral "
                           "modification. This discrepancy is significantly disrupting many ecosystems, including "
                           "both natural habitats and anthropogenic ones. We are requesting aid from all those "
                           "individuals who dedicate themselves to the development of pokemon teams. Such aid "
                           "can be rendered through the humane acquisition of wild Bug-type Pokemon specimens and "
                           "their subsequent delivery to any research team working to address this emergency, "
                           "referred to colloquially as a `/bug_catch`. Participation is incentivized in "
                           "proportion to volume and significance of aid rendered.\n\n"
                           "Professor Henessy Acacia,\n"
                           "Laurum Region Pokemon Professor")
        elif gamestate.turn == 10:
            description = ("*From the desk of Roland Byrne.*\n\n"
                           "I hereby sign this warrant for the arrest of one Thomas Rex Hunt.\n\n"
                           "After substantive investigative efforts from officers of the League "
                           "(see corr. reports 1-187912-TRH-IN-1, 1-187912-TRH-IN-2, 1-187912-TRH-IN-3, "
                           "1-187912-TRH-IN-4, 2-187912-TRH-IN-1, 3-187912-TRH-IN-1 and 3-187912-TRH-IN-2), "
                           "it has been determined that there is reasonable suspicion of T. Hunt's involvement "
                           "in the murder of one Florence Augustine.\n\n"
                           "It is my order that agents of the League proceed immediately to the target's "
                           "current place of inhabitance and place both the target and all who aid and abet "
                           "him into the League's custody.\n\n"
                           "Impounding efforts will proceed shortly. Please notify all non-suspicious persons "
                           "on board to vacate the vessel immediately. All activities aboard the boat are "
                           "suspended effective immediately."
                           "\n\n----\n\n"
                           "*From the desk of Hennessy Acacia.*\n\n"
                           "I just can't figure out what's causing all these bugs to grow so aggressive.\n\n"
                           "We've ruled out invasive species, new Alphas, and even Legendary intervention now. "
                           "Nothing makes any sense. Why are they acting like this- and why is it only Bug-types? "
                           "Why is this phenomenon not occurring in Grass-types as well?\n\n"
                           "Perhaps I'm going to have to ask the Champion to intervene- but no. "
                           "He's busy investigating a murder. I can handle this on my own. "
                           "There's still more Bug-types to be sent through regardless; "
                           "maybe one of them will give me a direction to look in.")
        elif gamestate.turn == 11:
            description = ("LAST TURN OF BUG CATCHING"
                           "\n\n------------------------------------------------------------\n\n"
                           "START OF FOSSILS")
        elif gamestate.turn == 12:
            description = ("**State of Emergency issued for all inhabitants of Warindjari**\n\n"
                           "All inhabitants of Warindjari should flee the area urgently.)\n\n"
                           "Aggressive wild Pokemon have been seen in the area nearby. The station at "
                           "Fabafield Point has been overrun; all personnel were safely evacuated thanks "
                           "to the help of Champion Roland and several nearby trainers.\n\n"
                           "Repeat: All inhabitants of Warindjari should flee the area urgently.\n\n"
                           "The Pokemon responsible for the increased aggression of "
                           "Bug-types have not been contained.\n\n"
                           "Repeat: All inhabitants of Warindjari should flee the area urgently.\n\n"
                           "Safe housing has been arranged in the Northborough region of Azur City. "
                           "Shuttles have been arranged at the turnoff between Bindabarr Street and the Royal Highway. "
                           "If vehicular travel cannot be arranged, please "
                           "proceed to the area at the nearest opportunity.\n\n"
                           "Repeat: All inhabitants of Warindjari should flee the area urgently.\n\n"
                           "Trainers are advised to stay far away from the area. League personnel have "
                           "been assigned to watch the area. Do not attempt to enter.\n\n"
                           "Repeat: All inhabitants of Warindjari should flee the area urgently.")
        elif gamestate.turn == 13:
            description = ("**Turn 13 Announcement**\n\n"
                           "Hello again, my lovely darlings!\n\n"
                           "I'm sending you all my warmest and most sincere gratitude for the work you've done "
                           "in assisting us with our excavations to date. Thanks to you all, we've managed to "
                           "learn much about the ancient Pokemon of Laurum- and, incidentally, the legends that "
                           "inspired many of your country's folklore tales- without unduly disturbing the "
                           "wild Pokemon of the area.\n\n"
                           "My assistant, Dawn, refuses to pass on her own gratitude for your help with her work, "
                           "but I will pass it on for her.\n\n"
                           "I pray I can continue to rely on the help of all my little "
                           "lovelies out there for just another month.\n\n"
                           "Your friend from across the seas,\n\n"
                           "Cynthia, Champion of Sinnoh.")
        elif gamestate.turn == 14:
            description = ("**Turn 14 Announcement**\n\n"
                           "Good morning.\n\n"
                           "Cynthia has asked me to pass on our appreciation for all the work you've done for us "
                           "here in Laurum. Furthering our knowledge about the history of the world is one of the "
                           "most important things we can do to understand the direction the world is headed in; "
                           "those who forget the lessons of the past are doomed to repeat them in future.\n\n"
                           "Though the history of your people may seem to have little bearing to the history of "
                           "our people in Sinnoh, it is only through the conscious effort to learn more about each "
                           "other that we all can come to tie ourselves closer to one another.\n\n"
                           "Please know that you have my personal appreciation for all the work you have done as well. "
                           "Though you may not have seen it overall, I have seen all the care you all put in for the "
                           "world and all the creatures in it.\n\n"
                           "I appreciate all the time you have spent helping us with our efforts, and I hope you "
                           "continue to work to understand each other's perspective better.\n\n"
                           "Sincerely,\n"
                           "Dawn,\n"
                           "Apprentice Champion of Sinnoh.")


        eventEmbed = Embed(title="NOTICE",
                           description=description,
                           color=CardType.Explorer)
        if event == 'fish':
            eventEmbed.set_image("https://media.discordapp.net/attachments/1457436938456928431/1552424811861639279/"
                                 "image.psd32.png?ex=6ab58fc5&is=6ab43e45&hm=28af54d2b405d0299f417484411a30640a94b7"
                                 "212d25f22b6e296e6c057714a4&=&format=webp&quality=lossless")
        if event == 'bug':
            eventEmbed.set_image("")
        if event == 'fossil':
            eventEmbed.set_image("")
        formattedEventEmbed = PlayerMessage(playerEmbeds=[eventEmbed])

    playerCards = create_player_cards()

    return_fields = {ReturnField.Embeds: result_embed,
                    ReturnField.Announcement: [formattedAnnouncement],
                    ReturnField.OtherPlayerMessages: playerCards}
    if formattedPokedexProgressEmbed:
        return_fields[ReturnField.Announcement].append(formattedPokedexProgressEmbed)
    if formattedEventEmbed:
        return_fields[ReturnField.Announcement].append(formattedEventEmbed)

    return return_fields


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


def summer_backend():
    confText = (f"You are about to start the summer, which will give "
                f"everybody 1000 LP and two extra actions.\n\n"
                "This cannot be undone, and if you do it at the wrong "
                "time, fixing it will be fairly difficult.\n\n"
                "Are you sure you want to start the summer?")
    message = createConfirmationMessage("summerconfirmation", confText)
    return message

def summer_confirmed() -> dict:
    playerRegistry = PlayerRegistry.load()
    gamestate = GameState.load()

    # Make it summer
    gamestate.summer = True
    gamestate.save()

    # Give money from summer job
    for userid, _ in playerRegistry:
        player = BasePlayer.load(userid)
        action = SummerAction(gamestate.turn)
        player.queueAction(action)
        player.save()

    # Generate an embed for the user
    resembed = Embed(title="Summer successfully started",
                     description="Like the gods of yore, you have turned the seasons. Arceus pales at your power -- "
                                 "and it's already pretty pale.",
                     color=CardType.Trainer)

    # Generate an announcement
    anEmbed = Embed(title="School's out for summer!",
                    description="\"But I don't *go* to school,\" I hear you say. And that's where you're wrong. "
                                "You've been enrolled in the School of Hard Knocks this whole time!\n\n"
                                "Well, don't worry, kids and not-so-kids. You're spared from your hard knocks over "
                                "the summer; you get to relax into the sweet bliss of gainful employment. No more "
                                "savage battles or grueling treks through the mountains. Certainly no "
                                "whirlpools or bugs! Just some quality time with the shelves you're stocking. "
                                "Or whatever summer job you've got lined up, I dunno.\n\n"
                                "Anyways, have a good summer!\n\n"
                                "Everybody got 2 actions (that can't be spent on study or event actions)\n"
                                "Everybody got 1001 LP (wait, where'd that 1 LP come from?)",
                    color=CardType.Explorer)
    anEmbed.set_image("https://www.startpage.com/av/proxy-image?piurl=https%3A%2F%2Fimages-wixmp-ed30a86b8c"
                      "4ca887773594c2.wixmp.com%2Ff%2F63f9af50-e9b4-46f2-a6b7-703b43d099f4%2Fdliw75y-82c764"
                      "1b-ccab-4b23-9c3b-f2bca4b22101.png%2Fv1%2Ffill%2Fw_1349%2Ch_592%2Cq_70%2Cstrp%2Fpoke"
                      "mon_summer_2026__fanart__by_pvzmaster561_dliw75y-pre.jpg%3Ftoken%3DeyJ0eXAiOiJKV1QiL"
                      "CJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1cm46YXBwOjdlMGQxODg5ODIyNjQzNzNhNWYwZDQxNWVhMGQyNmUw"
                      "IiwiaXNzIjoidXJuOmFwcDo3ZTBkMTg4OTgyMjY0MzczYTVmMGQ0MTVlYTBkMjZlMCIsIm9iaiI6W1t7Imhl"
                      "aWdodCI6Ijw9MTA4MCIsInBhdGgiOiIvZi82M2Y5YWY1MC1lOWI0LTQ2ZjItYTZiNy03MDNiNDNkMDk5ZjQv"
                      "ZGxpdzc1eS04MmM3NjQxYi1jY2FiLTRiMjMtOWMzYi1mMmJjYTRiMjIxMDEucG5nIiwid2lkdGgiOiI8PTI0"
                      "NjAifV1dLCJhdWQiOlsidXJuOnNlcnZpY2U6aW1hZ2Uub3BlcmF0aW9ucyJdfQ.jDxl-OPcIpVMClxFjnth5"
                      "R_rNzYQGKePCqp5vxDxMr0&sp=1793399262T75da49ba149067e8d75f7f894a8c0ee856d52db44685006"
                      "afb716b3ea87b4659")
    formattedAnnouncement = PlayerMessage(playerEmbeds=[anEmbed])

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.Announcement: formattedAnnouncement}

    return return_fields
