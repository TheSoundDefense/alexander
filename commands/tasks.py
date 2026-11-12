from interactions import Embed
from itertools import permutations
from uuid import uuid1

from coreclasses.Action import TaskAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import SpeciesMap
from coreclasses.Task import Task, SurveyTask, SearchTask, CatchTask, CraftTask, ActiveTasks, SpeciesCatchTask
from coreclasses.Tile import WorldMap, Tile
from enums.messages import CardType
from enums.pokemon import EnergyType
from enums.task import TaskType, TaskDifficulty, TaskCompletion
from enums.world import Terrain
from info.professions import explorerTitle
from info.world import MovementCostMap
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.compare import matchFound
from utils.confirmation import createConfirmationMessage
from utils.locks import GetStateLock
from utils.message_utils import error_embed, ReturnField, PlayerMessage, format_list_with_and, unreachable_code_embed, \
    clean_and_split
from utils.state_io import read_state_json, write_state_json

CONF_BUTTON_FILE = "conf_button_data.json"

def getSubstitutionCost(task: Task) -> int:
    if task.difficulty == TaskDifficulty.Basic:
        if task.taskType == TaskType.Craft:
            return 500
        if task.taskType in [TaskType.Search, TaskType.Survey]:
            return 875
        if task.taskType == TaskType.Catch:
            return 750
    if task.difficulty == TaskDifficulty.Intermediate:
        if task.taskType == TaskType.Craft:
            return 750
        if task.taskType in [TaskType.Search, TaskType.Survey]:
            return 1320
        if task.taskType == TaskType.Catch:
            return 1125
    if task.difficulty == TaskDifficulty.Advanced:
        if task.taskType == TaskType.Craft:
            return 1250
        if task.taskType in [TaskType.Search, TaskType.Survey]:
            return 2190
        if task.taskType == TaskType.Catch:
            return 1875
    raise ValueError(f"No substitution cost found for task {task.taskId}.")

def turn_in_task_checks(userid: str, task: Task, taskCompletion: TaskCompletion, pokemonList: list[str]):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()
    taskId = task.taskId

    ok, err = execute_single_player_checks(userid, [ActionGuard.ProfessionActionsRemaining,
                                                    ActionGuard.ActionsRemaining,
                                                    ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return False, err

    # Check to see if the user can complete this task
    if taskCompletion == TaskCompletion.Incomplete:
        return False, task.uncompleteableTaskConfirmation[:4050]
    if taskCompletion == TaskCompletion.Substitutable and player.labAssistantLevel < 6:
        return False, ("You cannot substitute LP for task requirements unless you are "
                       "lab assistant level 6 or higher.")

    # Make sure it's not too early to turn in this task
    if not gamestate.turn >= task.turnAvailable:
        return False, (f"You can't take this task just yet! "
                       f"It will become available starting turn {task.turnAvailable}")

    # Make sure the player's lab assistant level is high enough for this task
    if task.difficulty == TaskDifficulty.Intermediate and currentPlayer.labAssistantLevel < 3:
        return False, "You must be at least lab assistant level 3 to take on an intermediate task."
    if task.difficulty == TaskDifficulty.Advanced and currentPlayer.labAssistantLevel < 6:
        return False, "You must be at least lab assistant level 6 to take on an advanced task."


    # Make sure this isn't a task the user has already cleared
    if (taskId in currentPlayer.basicTasksCompleted
            or taskId in currentPlayer.intermediateTasksCompleted
            or taskId in currentPlayer.advancedTasksCompleted):
        return False, "You've already completed this task! You can't turn it in again!"

    # Figure out anything that needs to be removed
    toRemove = []
    if task.taskType in [TaskType.Catch, TaskType.SpeciesCatch]:
        toRemove = [currentPlayer.getPokemon(pokemon) for pokemon in pokemonList]
    elif task.taskType == TaskType.Craft:
        toRemove = task.items

    # If it's a catch task, make sure there's enough pokemon entered
    if task.taskType in [TaskType.Catch, TaskType.SpeciesCatch]:
        if len(pokemonList) < task.quantity - 1:
            return error_embed(f"You didn't submit enough Pokemon! Please submit {task.quantity} Pokemon.")

        # Make sure there's not too many pokemon, either
        if task.taskType == TaskType.Catch:
            if len(pokemonList) > task.quantity:
                return False, f"You submitted too many Pokemon! Please submit exactly {task.quantity} Pokemon."

        # Make sure there's no repeat pokemon
        if any(pokemonList.count(x) > 1 for x in pokemonList):
            return False, (f"You entered the same Pokemon more than one time! Please submit {task.quantity} "
                           f"different individuals.")

        # Make sure the pokemon are all the correct type
        if task.taskType == TaskType.Catch:
            for pokemon in toRemove:
                if set(pokemon.types).isdisjoint(set(task.types)):
                    return False, (f"{pokemon.displayName} isn't any of the accepted types! Please submit "
                                   f"only pokemon of the following types: {format_list_with_and(task.types)}")

            # If it's enforced that it has to be one pokemon of each type requested, enforce that
            if task.oneOfEachType:
                oneOfEachTypeSatisfied = False
                oneOfEachWithSubSatisfied = False
                for typesPerm in permutations(task.types):
                    matches = 0
                    for i, type in enumerate(typesPerm):
                        if i < len(toRemove) and type in toRemove[i].types:
                            matches += 1
                    if matches == len(task.types):
                        oneOfEachTypeSatisfied = True
                        break
                    elif matches + 1 == len(task.types):
                        oneOfEachWithSubSatisfied = True
                if not oneOfEachTypeSatisfied and not oneOfEachWithSubSatisfied:
                    return False, (f"Please make sure to bring one Pokemon of each of the following types: "
                                   f"{format_list_with_and(task.types)}.\n"
                                   f"If you think you are seeing this message in "
                                   f"error, please contact the bot dev team.")
            # Make sure the player doesn't give away every Pokemon in their party.
            remainingMons = [p for p in currentPlayer.battleParty
                             if p.id not in pokemonList]
            if len(remainingMons) == 0:
                return False, ("You can't hand in your entire battle party for a task! "
                               "You need to leave yourself with at least one Pokemon on hand.")

        # Make sure the pokemon are all the correct species
        if task.taskType == TaskType.SpeciesCatch:
            for pokemon in toRemove:
                if pokemon.species not in task.species:
                    return False, (f"{pokemon.displayName} can't be accepted for this task! Please submit "
                                   f"only Pokemon of the following species: "
                                   f"{', '.join(SpeciesMap[pkmn].displayName for pkmn in task.species)}")

            # If it's enforced that it has to be one pokemon of each species requested, enforce that
            if task.oneOfEachType:
                removedSpecies = (pokemon.species for pokemon in toRemove)
                for pokemon in task.species:
                    if pokemon not in removedSpecies:
                        return False, (f"You did not submit a {SpeciesMap[pokemon].displayName}! Please submit "
                                       f"one of each of the following species of Pokemon: "
                                       f"{', '.join(SpeciesMap[pkmn].displayName for pkmn in task.species)}")
    return True, ''

def turn_in_task_backend(userid: str, taskId: str, pokemon1: str = None, pokemon2: str = None, pokemon3: str = None,
                         pokemon4: str = None, pokemon5: str = None, pokemon6: str = None, pokemon7: str = None):
    currentPlayer = CurrentPlayer.load(userid)
    task = Task.load(taskId)
    taskCompletion = task.checkCompletion(currentPlayer)
    pokemonList = [pokemon for pokemon in [pokemon1, pokemon2, pokemon3, pokemon4, pokemon5, pokemon6, pokemon7] if pokemon]

    ok, err = turn_in_task_checks(userid, task, taskCompletion, pokemonList)
    if not ok:
        return error_embed(err)

    # If the task is complete, move right to finalizing it.
    if taskCompletion == TaskCompletion.Complete:
        return turn_in_task_finalize(userid, task, taskCompletion, pokemonList)

    # At this point, we know the task is substitutable. Send a
    # confirmation message. This requires us to store the Pokemon
    # list temporarily to file, because it will be too large for a
    # button ID.
    saveId = str(uuid1()).replace("-","_")
    with GetStateLock(CONF_BUTTON_FILE):
        confButtonData = read_state_json(CONF_BUTTON_FILE, {})
        confButtonData[saveId] = pokemonList
        write_state_json(CONF_BUTTON_FILE, confButtonData)

    subCost = getSubstitutionCost(task)
    normalizedTaskId = taskId.replace(" ","_")
    confText = (f"Task {taskId} can be completed, but only if you choose "
                f"to pay {subCost} LP as a substitution for performing "
                "part of the task. Would you like to proceed?")
    confMessage = createConfirmationMessage("tasksubconfirmation",
                                            confText,
                                            normalizedTaskId,
                                            saveId)
    return confMessage

def turn_in_task_confirmed(userid: str, taskId: str, saveId: str):
    currentPlayer = CurrentPlayer.load(userid)
    task = Task.load(taskId)
    taskCompletion = task.checkCompletion(currentPlayer)

    with GetStateLock(CONF_BUTTON_FILE):
        confButtonData = read_state_json(CONF_BUTTON_FILE, {})
        pokemonList = confButtonData[saveId]
        del confButtonData[saveId]
        write_state_json(CONF_BUTTON_FILE, confButtonData)

    ok, err = turn_in_task_checks(userid, task, taskCompletion, pokemonList)
    if not ok:
        return error_embed(err)

    # The user has confirmed they want to substitute for this task.
    # Proceed to finalize the task.
    return turn_in_task_finalize(userid, task, taskCompletion, pokemonList)

def turn_in_task_finalize(userid: str, task: Task, taskCompletion: TaskCompletion, pokemonList: list[str]):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # If the task is substitutable, get the sub cost.
    subCost = (getSubstitutionCost(task)
               if taskCompletion == TaskCompletion.Substitutable
               else 0)

    # Figure out anything that needs to be removed
    toRemove = None
    if task.taskType == TaskType.Catch:
        toRemove = [currentPlayer.getPokemon(pokemon) for pokemon in pokemonList]
    elif task.taskType == TaskType.Craft:
        toRemove = task.items

    # Create a new transit route if relevant
    flywayCreated = False
    if hasattr(task, 'generateFlyway') and task.generateFlyway:
        if not (task.tiles[0] in gamestate.newFlyways and task.tiles[1] in gamestate.newFlyways[task.tiles[0]]):
            if task.tiles[0] in gamestate.newFlyways:
                gamestate.newFlyways[task.tiles[0]].append(task.tiles[1])
            else:
                gamestate.newFlyways[task.tiles[0]] = [task.tiles[1]]
                flywayCreated = True
        if not (task.tiles[1] in gamestate.newFlyways and task.tiles[0] in gamestate.newFlyways[task.tiles[1]]):
            if task.tiles[1] in gamestate.newFlyways:
                gamestate.newFlyways[task.tiles[1]].append(task.tiles[0])
            else:
                gamestate.newFlyways[task.tiles[1]] = [task.tiles[0]]
                flywayCreated = True
    ferryCreated = False
    if hasattr(task, 'generateFerry') and task.generateFerry:
        if not (task.tiles[0] in gamestate.newFerries and task.tiles[1] in gamestate.newFerries[task.tiles[0]]):
            if task.tiles[0] in gamestate.newFerries:
                gamestate.newFerries[task.tiles[0]].append(task.tiles[1])
            else:
                gamestate.newFerries[task.tiles[0]] = [task.tiles[1]]
                ferryCreated = True
        if not (task.tiles[1] in gamestate.newFerries and task.tiles[0] in gamestate.newFerries[task.tiles[1]]):
            if task.tiles[1] in gamestate.newFerries:
                gamestate.newFerries[task.tiles[1]].append(task.tiles[0])
            else:
                gamestate.newFerries[task.tiles[1]] = [task.tiles[0]]
                ferryCreated = True

    # Create a TaskAction and add it to the player's queue
    action = TaskAction(taskType=task.taskType,
                        taskId=task.taskId,
                        difficulty=task.difficulty,
                        subCost=subCost,
                        toRemove=toRemove,
                        turn=gamestate.turn)
    player.queueAction(action)
    player.save()
    if flywayCreated or ferryCreated:
        gamestate.save()

    # Create an embed to send back to the user
    basic = len(currentPlayer.basicTasksCompleted)
    med = len(currentPlayer.intermediateTasksCompleted)
    adv = len(currentPlayer.advancedTasksCompleted)
    if task.difficulty == TaskDifficulty.Basic:
        basic += 1
    elif task.difficulty == TaskDifficulty.Intermediate:
        med += 1
    elif task.difficulty == TaskDifficulty.Advanced:
        adv += 1
    freeCrafts_string = ''
    subCost_string = ''
    if subCost > 0:
        subCost_string = f"You paid {subCost} LP as a substitute for one of the task requirements.\n\n"
    if GameState.load().turn >= 4:
        freeCrafts = 1
        if currentPlayer.labAssistantLevel >= 3:
            freeCrafts += 1
        if currentPlayer.labAssistantLevel >= 6:
            freeCrafts += 1
        freeCrafts_string = (f"\nPorygon has offered you some help as a reward. "
                             f"You got {freeCrafts} free craft{'s' if freeCrafts > 1 else ''}!")
    resembed = Embed(title="Task completed!",
                     description=f"You completed {'a' if task.difficulty == TaskDifficulty.Basic else 'an'} "
                                 f"{task.difficulty.value.lower()} task! Maya approves.\n\n"
                                 f"{subCost_string}"
                                 f"You have now completed:\n"
                                 f"{basic} basic {'task' if basic == 1 else 'tasks'}\n"
                                 f"{med} intermediate {'task' if med == 1 else 'tasks'}\n"
                                 f"{adv} advanced {'task' if adv == 1 else 'tasks'}\n\n"
                                 f"You gained 2 Trainer Levels."
                                 f"{freeCrafts_string}",
                     color=CardType.Trainer)
    resembed.set_thumbnail("https://media.discordapp.net/attachments/1457436938456928431/1554142821802311762/"
                           "image.png?ex=6abbcfcb&is=6aba7e4b&hm=e7788a834457ce316740fd5d2fb1d17ed508b8f51baf"
                           "53e1148938635a63d242&=&format=webp&quality=lossless")

    # Create an announcement if a new transit route has been created
    if flywayCreated or ferryCreated:
        if flywayCreated:
            route_string = ("With the trail blazed, it's become clear that it's safe and convenient to fly between "
                            "these two locations, and the Pokemon League has now approved it as an officially "
                            "sanctioned flyway. ")
        else:
            route_string = ("With the information gathered, the Pokemon League has been able to establish a ferry "
                            "between these two locations, expediting travel throughout the region! ")
        ancmnt = Embed(title="New transit route established!",
                       description=f"One of Laurum's finest explorers has been very busy getting the lay of the land "
                                   f"between {Tile.fromCoords(task.tiles[0]).getDisplayString()} and "
                                   f"{Tile.fromCoords(task.tiles[1]).getDisplayString()}. "
                                   f"{route_string}\n\n"
                                   f"So you all know who to thank, this discovery was made by none other than "
                                   f"{explorerTitle[player.explorerLevel]} {player.playerName}! If you know "
                                   f"this industrious trailblazer, don't forget to give them a hand -- and if you "
                                   f"don't, be sure to think of them every time you use this new route.",
                       color=CardType.Explorer)
        ancmnt.set_thumbnail("https://media.discordapp.net/attachments/1457436938456928431/1562289533444169859/"
                             "image.psd39.png?ex=6ad97302&is=6ad82182&hm=2f671b1954c228f7fe9d2d27c151befa97ef4a"
                             "8123cf25d74b6f46b8510128c2&=&format=webp&quality=lossless&width=384&height=384")
        announcementMessage = PlayerMessage(playerEmbeds=ancmnt)

    return_fields = {ReturnField.Embeds: resembed}
    if flywayCreated or ferryCreated:
        return_fields[ReturnField.Announcement] = [announcementMessage]
    return return_fields


def lab_journal_backend(userid: str) -> dict:
    currentPlayer = CurrentPlayer.load(userid)
    tasks = ActiveTasks.load().tasks
    completedTasks = (currentPlayer.basicTasksCompleted
                      + currentPlayer.intermediateTasksCompleted
                      + currentPlayer.advancedTasksCompleted)

    # Make bins for each kind of task status
    turnedIn = []
    complete = []
    substitutable = []
    incomplete = []

    # Format the tasks and distribute them among the bins
    for task in tasks:
        if task.taskType == TaskType.SpeciesCatch:
            type_str = "Catch"
        else:
            type_str = task.taskType.value
        status_str = f"Task **{task.taskId}** ({task.difficulty.value} {type_str}): "
        if task.taskId in completedTasks:
            status_str += "TURNED IN"
            turnedIn.append(status_str)
        else:
            completion = task.checkCompletion(currentPlayer)
            if completion == TaskCompletion.Complete:
                status_str += "READY FOR TURN-IN"
                complete.append(status_str)
            elif completion == TaskCompletion.Substitutable and currentPlayer.labAssistantLevel >= 6:
                status_str += "READY FOR TURN-IN WITH SUBSTITUTION"
                substitutable.append(status_str)
            else:
                status_str += "INCOMPLETE"
                incomplete.append(status_str)

    # Format the embed
    resembed = Embed(title="Lab Journal",
                     description=f"# Complete:\n"
                                 f"{'\n'.join(complete)}\n\n"
                                 f"# Substitutable:\n"
                                 f"{'\n'.join(substitutable)}\n\n"
                                 f"# Incomplete:\n"
                                 f"{'\n'.join(incomplete)}\n\n"
                                 f"# Turned In:\n"
                                 f"{'\n'.join(turnedIn)}\n\n",
                     color=CardType.Explorer)

    return_fields = {ReturnField.Embeds: resembed}
    return return_fields


def create_survey_search_task_backend(surveySearch: TaskType, taskId: str, turn_available: int,
                                      difficulty: TaskDifficulty, quantity: int, instructions: str = None,
                                      terrain1: str = '', terrain2: str = '', terrain3: str = '',
                                      min_move_cost: int = None, max_move_cost: int = None,
                                      specific_tile1: str = '', specific_tile2: str = '', specific_tile3: str = '',
                                      specific_tile4: str = '', specific_tile5: str = '', oneAtEach: bool = False,
                                      generateFlyway: bool = False, generateFerry: bool = False):

    # Make sure the ID isn't taken
    activeTasks = ActiveTasks.load()
    if taskId in [task.taskId for task in activeTasks.tasks]:
        return error_embed(f"A task with the ID {taskId} already exists! Please choose a different ID.")

    tiles = []

    # Add specific tiles
    tiles += [tile for tile in [specific_tile1, specific_tile2, specific_tile3, specific_tile4, specific_tile5] if tile]
    for tile in tiles:
        if tile not in WorldMap:
            return error_embed(f"{tile}, specified as a specific tile, is not a valid tile.")

    # Add by terrain
    terrains = [terrain for terrain in [terrain1, terrain2, terrain3] if terrain]

    for terrain in terrains:
        if not terrain in [t.name for t in Terrain]:
            return error_embed(f"{terrain}, selected as a specific terrain, is not a valid terrain.")
    terrains = [Terrain[terrain] for terrain in terrains]

    # Add by movement cost
    if min_move_cost or max_move_cost:
        if min_move_cost != None and max_move_cost == None:
            max_move_cost = 6
        if max_move_cost != None and min_move_cost == None:
            min_move_cost = 0
        if min_move_cost > 6:
            return error_embed("You can't have a minimum move cost higher than 6.")
        if max_move_cost < 1:
            return error_embed("You can't have a maximum move cost lower than 1.")
        movecost_terrains = [terrain for terrain, cost in MovementCostMap.items()
                             if min_move_cost <= cost <= max_move_cost]
        terrains += [terrain.name for terrain in movecost_terrains if terrain not in terrains]

    # Add terrains to tiles list
    tiles_from_terrains = []
    for terrain in terrains:
        terrain_tiles = [tile for tile, tileObj in WorldMap.items() if tileObj.terrain == terrain]
        tiles_from_terrains += [tile for tile in terrain_tiles if tile not in tiles_from_terrains]
    tiles += [tile for tile in tiles_from_terrains if tile not in tiles]

    # Make sure tiles were actually selected
    if not tiles:
        return error_embed("You didn't select any tiles.")

    # If the player has to survey/search once in each place, make sure the number of tiles matches the # of actions
    if oneAtEach:
        if not quantity == len(tiles):
            return error_embed(f"You asked for the players to go to {len(tiles)} different tiles and do {quantity} "
                               f"actions. You also said they should do actions in each tile once.\n"
                               f"To use the `oneAtEach` option, the number of tiles "
                               f"and the number of actions should match.")

    # If the player opted to make a new transit route, make sure there are just two tiles and oneAtEach == True
    if generateFlyway or generateFerry:
        if not len(tiles) == 2:
            return error_embed(f"This task involves {len(tiles)} tiles. To have this task make a transit route, "
                               f"it has to involve exactly 2 tiles (or get the bot teams to change this)")
        if not oneAtEach:
            return error_embed("To have this task establish a transit route, you must select the optional `oneAtEach` "
                               "option. If you want this changed, please talk to the bot team.")

    # Create the task
    if surveySearch == TaskType.Survey:
        task = SurveyTask(taskId=taskId,
                          instructions=instructions,
                          turnAvailable=turn_available,
                          difficulty=difficulty,
                          tiles=tiles,
                          quantity=quantity,
                          oneAtEach=oneAtEach,
                          generateFlyway=generateFlyway,
                          generateFerry=generateFerry)
    elif surveySearch == TaskType.Search:
        task = SearchTask(taskId=taskId,
                          instructions=instructions,
                          turnAvailable=turn_available,
                          difficulty=difficulty,
                          tiles=tiles,
                          quantity=quantity,
                          oneAtEach=oneAtEach,
                          generateFlyway=generateFlyway,
                          generateFerry=generateFerry)
    else:
        return unreachable_code_embed()
    task.save()

    # Create an embed to send back to da bawss and another one for lab assistants to see
    resembed = task.creationConfirmation
    announcement_embed = task.creationAnnouncement

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.LabAssistantMessages: [announcement_embed]}
    return return_fields


def create_catch_task_backend(taskId: str, turn_available: int, difficulty: TaskDifficulty, quantity: int,
                              type1: EnergyType, instructions: str = None, oneOfEachType: bool = False,
                              type2: EnergyType = None, type3: EnergyType = None,
                              type4: EnergyType = None, type5: EnergyType = None):
    types = [type for type in [type1, type2, type3, type4, type5] if type]

    # Make sure the ID isn't taken
    activeTasks = ActiveTasks.load()
    if taskId in [task.taskId for task in activeTasks.tasks]:
        return error_embed(f"A task with the ID {taskId} already exists! Please choose a different ID.")

    # If one of each type, make sure the quantity matches the number of types
    if quantity != len(types):
        return error_embed(f"You asked for the task to require one of each type, but you asked for {quantity} "
                           f"Pokemon and {len(types)} types.")

    # Create the task
    task = CatchTask(taskId=taskId,
                     instructions=instructions,
                     turnAvailable=turn_available,
                     difficulty=difficulty,
                     oneOfEachType=oneOfEachType,
                     types=types,
                     quantity=quantity)
    task.save()

    # Create an embed to send back to da bawss and another one for lab assistants to see
    resembed = task.creationConfirmation
    announcement_embed = task.creationAnnouncement

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.LabAssistantMessages: [announcement_embed]}
    return return_fields


def create_speciesCatch_task_backend(taskId: str, turn_available: int, difficulty: TaskDifficulty, quantity: int,
                                     species1: str, instructions: str = None, oneOfEachType: bool = False,
                                     species2: str = None, species3: str = None,
                                     species4: str = None, species5: str = None):
    species = [species for species in [species1, species2, species3, species4, species5] if species]

    # Make sure the ID isn't taken
    activeTasks = ActiveTasks.load()
    if taskId in [task.taskId for task in activeTasks.tasks]:
        return error_embed(f"A task with the ID {taskId} already exists! Please choose a different ID.")

    # If one of each type, make sure the quantity matches the number of species
    if quantity != len(species):
        return error_embed(f"You asked for the task to require one of each species, but you asked for {quantity} "
                           f"Pokemon and {len(species)} species.")

    # Create the task
    task = SpeciesCatchTask(taskId=taskId,
                            instructions=instructions,
                            turnAvailable=turn_available,
                            difficulty=difficulty,
                            oneOfEachType=oneOfEachType,
                            species=species,
                            quantity=quantity)
    task.save()

    # Create an embed to send back to da bawss and another one for lab assistants to see
    resembed = task.creationConfirmation
    announcement_embed = task.creationAnnouncement

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.LabAssistantMessages: [announcement_embed]}
    return return_fields


def create_craft_task_backend(taskId: str, turn_available: int, difficulty: TaskDifficulty,
                              item1: str, item1_quantity: int, instructions: str = None,
                              item2: str = '', item2_quantity: int = 0, item3: str = '', item3_quantity: int = 0,
                              item4: str = '', item4_quantity: int = 0, item5: str = '', item5_quantity: int = 0):

    # Make sure the ID isn't taken
    activeTasks = ActiveTasks.load()
    if taskId in [task.taskId for task in activeTasks.tasks]:
        return error_embed(f"A task with the ID {taskId} already exists! Please choose a different ID.")

    # Check for input issues
    catalog_str = " is not in the item catalog! Please make sure to choose from the dropdown."
    missingQuantity_str = " doesn't have a quantity listed! Please list how many of that item should be submitted."
    missingItem_str = " has a quantity listed but not an item! Please specify what item should be submitted."
    negativeNumber_str = " has a negative quantity listed. Er, was that meant to happen?"

    if item2_quantity and not item2:
        return error_embed("item2" + missingItem_str)
    if item3_quantity and not item3:
        return error_embed("item3" + missingItem_str)
    if item4_quantity and not item4:
        return error_embed("item4" + missingItem_str)
    if item5_quantity and not item5:
        return error_embed("item5" + missingItem_str)

    if item1 not in ItemCatalog:
        return error_embed(item1 + catalog_str)
    items = [Item(name=item1, quantity=item1_quantity)]

    if item2:
        if item2 not in ItemCatalog:
            return error_embed(item2 + catalog_str)
        if not item2_quantity:
            return error_embed(ItemCatalog[item2].displayName + missingQuantity_str)
        if item2_quantity < 0:
            return error_embed(item2 + negativeNumber_str)
        items.append(Item(name=item2, quantity=item2_quantity))

    if item3:
        if item3 not in ItemCatalog:
            return error_embed(item3 + catalog_str)
        if not item3_quantity:
            return error_embed(ItemCatalog[item3].displayName + missingQuantity_str)
        if item3_quantity < 0:
            return error_embed(item3 + negativeNumber_str)
        items.append(Item(name=item3, quantity=item3_quantity))

    if item4:
        if item4 not in ItemCatalog:
            return error_embed(item4 + catalog_str)
        if not item4_quantity:
            return error_embed(ItemCatalog[item4].displayName + missingQuantity_str)
        if item4_quantity < 0:
            return error_embed(item4 + negativeNumber_str)
        items.append(Item(name=item4, quantity=item4_quantity))

    if item5:
        if item5 not in ItemCatalog:
            return error_embed(item5 + catalog_str)
        if not item5_quantity:
            return error_embed(ItemCatalog[item5].displayName + missingQuantity_str)
        if item5_quantity < 0:
            return error_embed(item5 + negativeNumber_str)
        items.append(Item(name=item5, quantity=item5_quantity))

    # Create the task
    task = CraftTask(taskId=taskId,
                     instructions=instructions,
                     turnAvailable=turn_available,
                     difficulty=difficulty,
                     items=items)
    task.save()

    # Create an embed to send back to da bawss and another one for lab assistants to see
    resembed = task.creationConfirmation
    announcement_embed = task.creationAnnouncement

    return_fields = {ReturnField.Embeds: resembed,
                     ReturnField.LabAssistantMessages: [announcement_embed]}
    return return_fields


def availableTasks4autocomplete(userid):
    activeTasks = ActiveTasks.load()
    player = CurrentPlayer.load(userid)
    gamestate = GameState.load()
    options = [{'name': f"{task.taskId} {task.instructions}"[:99],
                'value': task.taskId,
                'match_words': clean_and_split(task.taskId + ': ' + task.instructions)}
               for task in activeTasks.tasks
               if gamestate.turn >= task.turnAvailable
               and task.taskId not in player.basicTasksCompleted
               and task.taskId not in player.intermediateTasksCompleted
               and task.taskId not in player.advancedTasksCompleted]
    return options


def allOwnedPokemon4autocomplete(userid):
    player = CurrentPlayer.load(userid)
    options = []
    for i, pkmn in enumerate(player.team + player.box + player.pendingFromBox):
        visible = str(i) + ': ' + pkmn.detailsString
        option = {'name': visible,
                  'value': pkmn.id,
                  'match_words': clean_and_split(visible) + [str(i)]}
        options.append(option)
    return options


def allItems4autocomplete():
    options = [{'name': specs.displayName,
                'value': item,
                'match_words': clean_and_split(specs.displayName)}
               for item, specs in ItemCatalog.items()]
    return options

def allTiles4autocomplete():
    options = [{'name': tile.getDisplayString(),
                'value': coords,
                'match_words': clean_and_split(tile.getDisplayString())}
               for coords, tile in WorldMap.items()]
    return options

def allTerrains4autocomplete():
    options = [{'name': f"{terrain.value} ({MovementCostMap[terrain]} movement)",
                'value': terrain.name,
                'match_words': clean_and_split(f"{terrain.value} ({MovementCostMap[terrain]} movement)")}
               for terrain in Terrain]
    return options
