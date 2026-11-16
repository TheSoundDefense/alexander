from interactions import Embed
from abc import ABC, abstractmethod
from dataclasses import dataclass
import uuid

from coreclasses.Item import Item
from coreclasses.Pokemon import SpeciesMap
from coreclasses.Tile import WorldMap
from enums.actions import ActionType
from enums.messages import CardType
from enums.pokemon import EnergyType
from enums.task import TaskType, TaskDifficulty, TaskCompletion
from info.state_files import TASKS_STATE_FILE
from utils.compare import matchFound
from utils.locks import GetStateLock
from utils.message_utils import format_list_with_and, PlayerMessage
from utils.state_io import read_state_json, write_state_json


class InvalidTaskException(Exception):
    pass


class Task(ABC):
    _registry = {}

    def __init__(self,
                 turnAvailable: int,
                 difficulty: TaskDifficulty,
                 taskId: str = None,
                 instructions: str = None):
        if taskId == None:
            taskId = str(uuid.uuid1())
        self.turnAvailable = turnAvailable
        self.difficulty = difficulty
        self.taskId = taskId
        self.instructions = instructions


    @property
    @abstractmethod
    def taskType(self) -> TaskType:
        pass

    @property
    @abstractmethod
    def uncompleteableTaskConfirmation(self) -> str:
        pass

    @property
    @abstractmethod
    def autoInstructions(self) -> str:
        pass

    @property
    def creationConfirmation(self) -> Embed:
        resembed = Embed(title="Task created!",
                         description=f"**Task ID**: {self.taskId}\n"
                                     f"**Instructions**: {self.instructions}\n"
                                     f"**Task type**: {self.taskType.value}\n"
                                     f"**Difficulty**: {self.difficulty.value}\n"
                                     f"Available starting turn **{self.turnAvailable}**",
                         color=CardType.Trainer)
        return resembed

    @property
    def creationAnnouncement(self) -> PlayerMessage:
        resembed = Embed(title="Maya has assigned you a new task!",
                         description=f"**Task**: {self.taskId}\n"
                                     f"**Instructions**: {self.instructions}\n"
                                     f"**Difficulty**: {self.difficulty.value}\n"
                                     f"Available starting turn **{self.turnAvailable}**",
                         color=CardType.Trainer)
        resembed.set_thumbnail('https://media.discordapp.net/attachments/1457436938456928431/1553956696597078168/'
                               'image.psd33.png?ex=6abb2273&is=6ab9d0f3&hm=b7ee358c4c5b859f78b0c70195be9583d48ac3'
                               'b1a31b6782f782810b899435a4&=&format=webp&quality=lossless')
        formatted_resembed = PlayerMessage(playerEmbeds=[resembed])
        return formatted_resembed

    @abstractmethod
    def checkCompletion(self, player) -> TaskCompletion:
        pass

    def available(self, turn) -> bool:
        if turn >= self.turnAvailable:
            return True
        return False

    def save(self):
        with GetStateLock(TASKS_STATE_FILE):
            active_tasks = read_state_json(TASKS_STATE_FILE)
            active_tasks[self.taskId] = self.toJson()
            write_state_json(TASKS_STATE_FILE, active_tasks)

    @classmethod
    def load(cls, taskId) -> Task:
        with GetStateLock(TASKS_STATE_FILE):
            active_tasks = read_state_json(TASKS_STATE_FILE)
        if taskId not in active_tasks:
            raise InvalidTaskException(f"No task found with ID {taskId}.")
        return cls.fromJson(active_tasks[taskId])

    def linkedAction(self, basePlayer):
        action = [action for action in basePlayer.queuedActions
                  if action.actionType == ActionType.Task and action.taskId == self.taskId][0]
        return action

    # def currentPlayerBeforeBattle(self, basePlayer):
    #     currentPlayer = deepcopy(basePlayer)
    #     action = self.linkedAction(basePlayer)
    #     actionIndex = basePlayer.queuedActions.index(action)
    #     currentPlayer.queuedActions = currentPlayer.queuedActions[:actionIndex]
    #     for action in currentPlayer.queuedActions:
    #         action.updatePlayer(currentPlayer)
    #     return currentPlayer

    def delete(self):
        with GetStateLock(TASKS_STATE_FILE):
            active_tasks = read_state_json(TASKS_STATE_FILE)
            active_tasks.pop(self.taskId)
            write_state_json(TASKS_STATE_FILE, active_tasks)

    def toJson(self):
        jsonObj = {}
        jsonObj["taskType"] = self.taskType.value
        jsonObj["taskId"] = self.taskId
        jsonObj["instructions"] = self.instructions
        jsonObj["difficulty"] = self.difficulty.value
        jsonObj["turnAvailable"] = self.turnAvailable
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj):
        data = {}
        taskType = TaskType(jsonObj["taskType"])
        data["taskId"] = jsonObj["taskId"]
        data["difficulty"] = TaskDifficulty(jsonObj["difficulty"])
        data["turnAvailable"] = jsonObj["turnAvailable"]
        data["instructions"] = jsonObj["instructions"]
        if 'tiles' in jsonObj:
            data["tiles"] = jsonObj["tiles"]
        if 'types' in jsonObj:
            data["types"] = [EnergyType(type) for type in jsonObj["types"]]
        if 'species' in jsonObj:
            data["species"] = jsonObj["species"]
        if 'quantity' in jsonObj:
            data["quantity"] = jsonObj["quantity"]
        if 'items' in jsonObj:
            data["items"] = [Item.fromJson(item) for item in jsonObj["items"]]
        if 'oneOfEachType' in jsonObj:
            data["oneOfEachType"] = jsonObj["oneOfEachType"]
        if 'oneAtEach' in jsonObj:
            data["oneAtEach"] = jsonObj["oneAtEach"]
        if 'generateFlyway' in jsonObj:
            data["generateFlyway"] = jsonObj["generateFlyway"]
        if 'generateFerry' in jsonObj:
            data["generateFerry"] = jsonObj["generateFerry"]

        if cls is Task:
            if not taskType or taskType not in cls._registry:
                raise ValueError(f"TaskType {taskType.value} ({taskType.value}) is not valid or not "
                                 f"recognized as a child of the Task class")

            child_class = cls._registry[taskType]
            return child_class(**data)

        return cls(**data)


class SurveyTask(Task):
    def __init__(self,
                 turnAvailable: int,
                 difficulty: TaskDifficulty,
                 tiles: list[str],
                 quantity: int,
                 instructions: str = None,
                 taskId: str = None,
                 oneAtEach: bool = False,
                 generateFlyway: bool = False,
                 generateFerry: bool = False):
        super().__init__(turnAvailable, difficulty, taskId, instructions)
        self.tiles = tiles
        self.quantity = quantity
        self.oneAtEach = oneAtEach
        self.generateFlyway = generateFlyway
        self.generateFerry = generateFerry
        if self.instructions == None:
            self.instructions = self.autoInstructions

    @property
    def taskType(self) -> TaskType:
        return TaskType.Survey

    @property
    def uncompleteableTaskConfirmation(self) -> str:
        if self.oneAtEach:
            return (f"You cannot turn this task in yet. Please Survey each of the following tiles: "
                    f"{format_list_with_and(self.tiles)}.")
        else:
            return (f"You cannot turn this task in yet. Please complete {self.quantity} "
                    f"{'Survey' if self.quantity == 1 else 'Surveys'} spread however you like among the following tiles: "
                    f"{format_list_with_and([WorldMap[tile].getDisplayString(spoilerProof=True) for tile in self.tiles])}")

    def checkCompletion(self, player) -> TaskCompletion:
        if self.oneAtEach:
            incompleteCount = 0
            for tile in self.tiles:
                if not any(True for turn, surveyTile in player.surveyHistory
                           if surveyTile == tile and turn >= self.turnAvailable):
                    incompleteCount += 1
            if incompleteCount == 0:
                return TaskCompletion.Complete
            elif incompleteCount == 1:
                return TaskCompletion.Substitutable
            else:
                return TaskCompletion.Incomplete
        else:
            count = 0
            for turn, tile in player.surveyHistory:
                if tile in self.tiles and turn >= self.turnAvailable:
                    count += 1
                if count >= self.quantity:
                    return TaskCompletion.Complete
            if self.quantity == count + 1:
                return TaskCompletion.Substitutable
            return TaskCompletion.Incomplete

    @property
    def autoInstructions(self) -> str:
        if self.oneAtEach:
            inst = f"Survey each of the following tiles: {format_list_with_and(self.tiles)}."
        else:
            inst = f"Survey {self.quantity} times within: {format_list_with_and(self.tiles)}."
        return inst

    def toJson(self) -> dict:
        jsonObj = super().toJson()
        jsonObj["tiles"] = self.tiles
        jsonObj["quantity"] = self.quantity
        jsonObj["oneAtEach"] = self.oneAtEach
        jsonObj["generateFlyway"] = self.generateFlyway
        jsonObj["generateFerry"] = self.generateFerry
        return jsonObj


class SearchTask(Task):
    def __init__(self,
                 turnAvailable: int,
                 difficulty: TaskDifficulty,
                 tiles: list[str],
                 quantity: int,
                 instructions: str = None,
                 taskId: str = None,
                 oneAtEach: bool = False,
                 generateFlyway: bool = False,
                 generateFerry: bool = False):
        super().__init__(turnAvailable, difficulty, taskId, instructions)
        self.tiles = tiles
        self.quantity = quantity
        self.oneAtEach = oneAtEach
        self.generateFlyway = generateFlyway
        self.generateFerry = generateFerry
        if self.instructions == None:
            self.instructions = self.autoInstructions

    @property
    def taskType(self) -> TaskType:
        return TaskType.Search

    @property
    def uncompleteableTaskConfirmation(self) -> str:
        if self.oneAtEach:
            return (f"You cannot turn this task in yet. Please Search in each of the following tiles: "
                    f"{format_list_with_and(self.tiles)}.")
        else:
            return (f"You cannot turn this task in yet. Please complete {self.quantity} Search "
                f"{'action' if self.quantity == 1 else 'actions'} spread however you like among the following tiles: "
                f"{format_list_with_and([WorldMap[tile].getDisplayString(spoilerProof=True) for tile in self.tiles])}")

    def checkCompletion(self, player) -> bool:
        if self.oneAtEach:
            incompleteCount = 0
            for tile in self.tiles:
                if not any(True for turn, searchTile in player.searchHistory
                           if searchTile == tile and turn >= self.turnAvailable):
                    incompleteCount += 1
            if incompleteCount == 0:
                return TaskCompletion.Complete
            elif incompleteCount == 1:
                return TaskCompletion.Substitutable
            else:
                return TaskCompletion.Incomplete
        else:
            count = 0
            for turn, tile in player.searchHistory:
                if tile in self.tiles and turn >= self.turnAvailable:
                    count += 1
                if count >= self.quantity:
                    return TaskCompletion.Complete
            if self.quantity == count + 1:
                return TaskCompletion.Substitutable
            return TaskCompletion.Incomplete

    @property
    def autoInstructions(self) -> str:
        if self.oneAtEach:
            inst = f"Search each of the following tiles: {format_list_with_and(self.tiles)}."
        else:
            inst = f"Search {self.quantity} times within: {format_list_with_and(self.tiles)}."
        return inst

    def toJson(self) -> dict:
        jsonObj = super().toJson()
        jsonObj["tiles"] = self.tiles
        jsonObj["quantity"] = self.quantity
        jsonObj["oneAtEach"] = self.oneAtEach
        jsonObj["generateFlyway"] = self.generateFlyway
        jsonObj["generateFerry"] = self.generateFerry
        return jsonObj


class CatchTask(Task):
    def __init__(self,
                 turnAvailable: int,
                 difficulty: TaskDifficulty,
                 types: list[EnergyType],
                 quantity: int,
                 instructions: str = None,
                 oneOfEachType: bool = False,
                 taskId: str = None):
        super().__init__(turnAvailable, difficulty, taskId, instructions)
        self.types = types
        self.quantity = quantity
        self.oneOfEachType = oneOfEachType
        if self.instructions == None:
            self.instructions = self.autoInstructions

    @property
    def taskType(self) -> TaskType:
        return TaskType.Catch

    @property
    def uncompleteableTaskConfirmation(self) -> str:
        msg = f"You cannot turn this task in yet. "
        if len(self.types) == 1:
            msg += f"Please catch & submit {self.quantity} {self.types[0].name}-type Pokemon"
        else:
            if self.oneOfEachType:
                msg += (f"Please catch and submit 1 Pokemon each of the following types: "
                        f"{', '.join([t.name + '-' for t in self.types[:-1]])} and {self.types[-1].name}.")
            else:
                msg += (f"Please catch & submit {self.quantity} pokemon spread as you like among any of the "
                        f"following types {', '.join([t.name + '-' for t in self.types[:-1]])} or {self.types[-1].name}.")
        return msg

    def checkCompletion(self, player) -> TaskCompletion:
        playerPokemon = player.team.copy() + player.box.copy() + player.pendingFromBox.copy()
        reqtypes = self.types.copy()
        count = 0
        if self.oneOfEachType:
            oneMissing = False
            for soughtType in self.types:
                reqtypes.remove(soughtType)
                typemons = [pokemon for pokemon in playerPokemon if soughtType in pokemon.types]
                if not typemons:
                    if not oneMissing:
                        oneMissing = True
                        continue
                    else:
                        return TaskCompletion.Incomplete
                pokemonRemoved = False
                for pokemon in typemons:
                    if not matchFound(pokemon.types, reqtypes):
                        playerPokemon.remove(pokemon)
                        pokemonRemoved = True
                        break
                if not pokemonRemoved:
                    for pokemon in typemons:
                        othertype = [pokemonType for pokemonType in pokemon.types if pokemonType != soughtType][0]
                        if not any(othertype in pokemon.types for pokemon in
                                   [pkmn for pkmn in playerPokemon if pkmn != pokemon]):
                            playerPokemon.remove(pokemon)
                            pokemonRemoved = True
                            break
                if not pokemonRemoved:
                    playerPokemon.remove(typemons[0])
            if oneMissing:
                return TaskCompletion.Substitutable
            else:
                return TaskCompletion.Complete
        else:
            for pokemon in playerPokemon:
                if not set(pokemon.types).isdisjoint(set(self.types)):
                    count += 1
                if count >= self.quantity:
                    return TaskCompletion.Complete
            if self.quantity == count + 1:
                return TaskCompletion.Substitutable
            return TaskCompletion.Incomplete

    @property
    def autoInstructions(self) -> str:
        if len(self.types) == 1:
            inst = f"Catch & submit {self.quantity} {self.types[0].name}-type Pokemon"
        else:
            if self.oneOfEachType:
                inst = (f"Catch & submit 1 each of {', '.join([t.name + '-' for t in self.types[:-1]])} "
                        f"and {self.types[-1].name}-type Pokemon")
            else:
                inst = (f"Catch & submit {self.quantity} {', '.join([t.name + '-' for t in self.types[:-1]])} "
                        f"or {self.types[-1].name}-type Pokemon")
        return inst

    def toJson(self) -> dict:
        jsonObj = super().toJson()
        jsonObj["types"] = [type.value for type in self.types]
        jsonObj["quantity"] = self.quantity
        jsonObj["oneOfEachType"] = self.oneOfEachType
        return jsonObj


class SpeciesCatchTask(Task):
    def __init__(self,
                 turnAvailable: int,
                 difficulty: TaskDifficulty,
                 species: list[str],
                 quantity: int,
                 instructions: str = None,
                 oneOfEachType: bool = False,
                 taskId: str = None):
        super().__init__(turnAvailable, difficulty, taskId, instructions)
        self.species = species
        self.quantity = quantity
        self.oneOfEachType = oneOfEachType
        if self.instructions == None:
            self.instructions = self.autoInstructions

    @property
    def taskType(self) -> TaskType:
        return TaskType.SpeciesCatch

    @property
    def uncompleteableTaskConfirmation(self) -> str:
        msg = f"You cannot turn this task in yet. "
        if len(self.types) == 1:
            msg += f"Please catch & submit {self.quantity} {SpeciesMap[self.species[0]].displayName}."
        else:
            if self.oneOfEachType:
                msg += (f"Please catch and submit 1 Pokemon each of the following species: "
                        f"{format_list_with_and([SpeciesMap[pkmn].displayName for pkmn in self.species])}.")
            else:
                msg += (f"Please catch & submit {self.quantity} of the following: "
                        f"{', '.join(SpeciesMap[pkmn].displayName for pkmn in self.species)}.")
        return msg

    def checkCompletion(self, player) -> bool:
        playerPokemon = player.team + player.box + player.pendingFromBox
        count = 0
        missingCount = 0
        if self.oneOfEachType:
            playerSpecies = (pokemon.species for pokemon in playerPokemon)
            for pokemon in self.species:
                if pokemon not in playerSpecies:
                    missingCount += 1
            if missingCount == 0:
                return TaskCompletion.Complete
            if missingCount == 1:
                return TaskCompletion.Substitutable
            return TaskCompletion.Incomplete
        else:
            for pokemon in playerPokemon:
                if pokemon.species in self.species:
                    count += 1
                if count >= self.quantity:
                    return TaskCompletion.Complete
        if count + 1 == self.quantity:
            return TaskCompletion.Substitutable
        return TaskCompletion.Incomplete

    @property
    def autoInstructions(self) -> str:
        if len(self.types) == 1:
            inst = f"Catch & submit {self.quantity} {SpeciesMap[self.species[0]].displayName}."
        else:
            if self.oneOfEachType:
                inst = (f"Catch & submit 1 each of the following: "
                        f"{format_list_with_and([SpeciesMap[pkmn].displayName for pkmn in self.species])}.")
            else:
                inst = (f"Catch & submit {self.quantity} pokemon within the following species: "
                        f"{format_list_with_and([SpeciesMap[pkmn].displayName for pkmn in self.species])}.")
        return inst

    def toJson(self) -> dict:
        jsonObj = super().toJson()
        jsonObj["species"] = self.species.copy()
        jsonObj["quantity"] = self.quantity
        jsonObj["oneOfEachType"] = self.oneOfEachType
        return jsonObj


class CraftTask(Task):
    def __init__(self,
                 turnAvailable: int,
                 difficulty: TaskDifficulty,
                 items: list[Item],
                 instructions: str = None,
                 taskId: str = None):
        super().__init__(turnAvailable, difficulty, taskId, instructions)
        self.items = items
        if self.instructions == None:
            self.instructions = self.autoInstructions

    @property
    def taskType(self) -> TaskType:
        return TaskType.Craft

    @property
    def taskCompleteConfirmation(self, player) -> Embed:
        pass

    @property
    def uncompleteableTaskConfirmation(self) -> str:
        msg = f"You cannot turn this task in yet. "
        msg += f"Please submit: {format_list_with_and([f'{item.quantity} {item.displayName}' if item.quantity == 1 
                                                       else f'{item.quantity} {item.displayName}s' 
                                                       for item in self.items])}"
        return msg

    def checkCompletion(self, player) -> bool:
        incompleteCount = 0
        for item in self.items:
            ownedItem = player.getItem(item.name)
            if not ownedItem:
                incompleteCount += item.quantity
            elif ownedItem.quantity - ownedItem.untradeableQuantity < item.quantity:
                incompleteCount += (item.quantity - (ownedItem.quantity - ownedItem.untradeableQuantity))
        if incompleteCount == 0:
            return TaskCompletion.Complete
        elif incompleteCount == 1:
            return TaskCompletion.Substitutable
        return TaskCompletion.Incomplete

    @property
    def autoInstructions(self) -> str:
        inst = f"Submit: {format_list_with_and([f'{item.quantity}x{item.displayName}' for item in self.items])}"
        return inst

    def toJson(self) -> dict:
        jsonObj = super().toJson()
        jsonObj["items"] = [item.toJson() for item in self.items]
        return jsonObj


Task._registry = {TaskType.Survey: SurveyTask,
                  TaskType.Search: SearchTask,
                  TaskType.Catch: CatchTask,
                  TaskType.SpeciesCatch: SpeciesCatchTask,
                  TaskType.Craft: CraftTask}


@dataclass
class ActiveTasks:
    tasks: list[Task]

    def toJson(self):
        return [task.toJson for task in self.tasks]

    @classmethod
    def fromJson(cls, jsonObj) -> ActiveTasks:
        tasks = [Task.fromJson(jsonObj[task]) for task in jsonObj]
        return cls(tasks=tasks)

    def save(self):
        with GetStateLock(TASKS_STATE_FILE):
            active_tasks = self.toJson()
            write_state_json(TASKS_STATE_FILE, active_tasks)

    @classmethod
    def load(cls) -> ActiveTasks:
        with GetStateLock(TASKS_STATE_FILE):
            active_tasks = read_state_json(TASKS_STATE_FILE)
        return cls.fromJson(active_tasks)