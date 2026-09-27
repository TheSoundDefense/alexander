from interactions import Embed

from coreclasses.Action import TaskAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import SpeciesMap
from coreclasses.Task import Task, SurveyTask, SearchTask, CatchTask, CraftTask
from data_private import leader_userids_dict, leader_discordNames_dict
from enums.messages import CardType
from enums.pokemon import EnergyType
from enums.task import TaskType, TaskDifficulty
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.message_utils import error_embed, ReturnField, ordinal, PlayerMessage, clean_and_split, format_list_with_and


def turn_in_task_backend(userid: str, taskId: str, pokemon1: str = None, pokemon2: str = None, pokemon3: str = None,
                         pokemon4: str = None, pokemon5: str = None, pokemon6: str = None, pokemon7: str = None):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()
    task = Task.load(taskId)
    pokemonList = [pokemon1, pokemon2, pokemon3, pokemon4, pokemon5, pokemon6, pokemon7]

    ok, err = execute_single_player_checks(userid, [ActionGuard.ProfessionActionsRemaining])
    if not ok:
        return error_embed(err)

    # Check to see if the user can complete this challenge
    if not task.checkCompletion(currentPlayer):
        return error_embed(task.uncompleteableTaskConfirmation)

    # Make sure this isn't a task the user has already cleared
    if (taskId in currentPlayer.basicTasksCompleted
            or taskId in currentPlayer.intermediateTasksCompleted
            or taskId in currentPlayer.advancedTasksCompleted):
        return error_embed("You've already completed this task! You can't turn it in again!")

    # Figure out anything that needs to be removed
    toRemove = None
    if task.taskType == TaskType.Catch:
        toRemove = [currentPlayer.getPokemon(pokemon) for pokemon in pokemonList]
    elif task.taskType == TaskType.Craft:
        toRemove = task.items

    # If it's a catch task, make sure there's enough pokemon entered
    if task.taskType == TaskType.Catch:
        if len(pokemonList) < task.quantity:
            return error_embed(f"You didn't submit enough Pokemon! Please submit {task.quantity} Pokemon.")

        # Make sure there's not too many pokemon, either
        if task.taskType == TaskType.Catch:
            if len(pokemonList) > task.quantity:
                return error_embed(f"You submitted too many Pokemon! Please submit exactly {task.quantity} Pokemon.")

        # Make sure there's no repeat pokemon
        if pokemonList and len(pokemonList) == len(set(pokemonList)):
            return error_embed(f"You entered the same Pokemon more than one time! Please submit {task.quantity} "
                               f"different individuals.")

        # Make sure the pokemon are all the correct type
        for pokemon in toRemove:
            if set(pokemon.types).isdisjoint(set(task.types)):
                return error_embed(f"{pokemon.displayName} isn't any of the accepted types! Please submit "
                                   f"only pokemon of the following types: {format_list_with_and(task.types)}")

    # Create a TaskAction and add it to the player's queue
    action = TaskAction(taskType=task.taskType,
                        taskId=task.taskId,
                        difficulty=task.difficulty,
                        toRemove=toRemove,
                        turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    # TODO: Make the damn embed
    # Create an embed to send back to the user
    resembed = Embed(title="The die is cast!",
                     description=f"{badge_info[badge]['leader']} has been notified of your challenge. Make sure to "
                                 f"come to the gym 30 minutes before your appointed battle.\n\nGood luck, challenger."
                                 f"\n\n"
                                 f"Your level cap is: {badge_level_caps[challenge_level] + handicap}. "
                                 f"Please limit your pokemon to this level if they are above it.\n"
                                 f"You are allowed to bring {badge_usable_pokemon[challenge_level]} "
                                 f"pokemon to this battle.\n"
                                 f"Please DM or ping {leader_discordNames_dict[badge_info[badge]['leader']]} "
                                 f"to schedule your battle if you haven't already.",
                     color=CardType.Trainer)

    return_fields = {ReturnField.Embeds: resembed}
    return return_fields


def create_survey_task_backend(taskId: str, turn_available: int, difficulty: TaskDifficulty, instructions: str = None,
                               terrain1: str = '', terrain2: str = '', terrain3: str = '',
                               min_move_cost: int = None, max_move_cost: int = None,
                               specific_tile1: str = '', specific_tile2: str = '', specific_tile3: str = '',
                               specific_tile4: str = '', specific_tile5: str = ''):
    pass


def create_search_task_backend(taskId: str, turn_available: int, difficulty: TaskDifficulty, instructions: str = None,
                               terrain1: str = '', terrain2: str = '', terrain3: str = '',
                               min_move_cost: int = None, max_move_cost: int = None,
                               specific_tile1: str = '', specific_tile2: str = '', specific_tile3: str = '',
                               specific_tile4: str = '', specific_tile5: str = ''):
    pass


def create_catch_task_backend(taskId: str, turn_available: int, difficulty: TaskDifficulty, quantity: int,
                              type1: EnergyType, instructions: str = None,
                              type2: EnergyType = None, type3: EnergyType = None,
                              type4: EnergyType = None, type5: EnergyType = None):
    pass


def create_craft_task_backend(taskId: str, turn_available: int, difficulty: TaskDifficulty,
                              item1: str, item1_quantity: int, instructions: str = None,
                              item2: str = '', item2_quantity: int = 0, item3: str = '', item3_quantity: int = 0,
                              item4: str = '', item4_quantity: int = 0, item5: str = '', item5_quantity: int = 0):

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
