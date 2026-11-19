from dataclasses import dataclass, field
import json
import uuid

from interactions import Embed

from coreclasses.Item import ItemCatalog
from enums.pokemon import EnergyType, EvolutionMethod, MoveSource, RideType, StarterType, Stat, PkmnRegStatus
from info.pokemon import MoveNameMap


@dataclass
class EvolutionData:
    evolves_into: str
    evolution_type: EvolutionMethod
    evolution_level: int = 0
    evolution_item: str = ""
    evolution_turns: int = 0

    def getDisplayString(self):
        if self.evolution_type == EvolutionMethod.OpenSlot:
            return ("A Shedinja mysteriously appears if the player "
                    "has an open party slot and a free Poke Ball")
        speciesName = SpeciesMap[self.evolves_into].displayName
        levelString = (f" at level {self.evolution_level}"
                       if self.evolution_level
                       else "")
        itemString = (f" after using a {ItemCatalog[self.evolution_item].displayName}"
                      if self.evolution_item
                      else "")
        turnsString = (f" after {self.evolution_turns} turns on the player's team"
                       if self.evolution_turns
                       else "")
        ivanString = (f" after Ivan's event"
                      if self.evolution_type == EvolutionMethod.IvanEvent
                      else "")
        return f"Evolves into {speciesName}{levelString}{itemString}{turnsString}{ivanString}"

    def getShortDisplayString(self):
        if self.evolution_type == EvolutionMethod.OpenSlot:
            return "???"
        infoStrings = []
        if self.evolution_level:
            infoStrings.append(f"Lv. {self.evolution_level}")
        if self.evolution_item:
            infoStrings.append(f"with {ItemCatalog[self.evolution_item].displayName}")
        if self.evolution_turns:
            infoStrings.append(f"after {self.evolution_turns} turns on team")
        if self.evolution_type == EvolutionMethod.IvanEvent:
            infoStrings.append("after Ivan's event")
        fullString = " ".join(infoStrings)
        return fullString[0].upper() + fullString[1:]

    def toJson(self):
        jsonObj = {}
        jsonObj["evolves_into"] = self.evolves_into
        jsonObj["evolution_type"] = self.evolution_type.value
        jsonObj["evolution_level"] = self.evolution_level
        if self.evolution_item:
            jsonObj["evolution_item"] = self.evolution_item
        if self.evolution_turns:
            jsonObj["evolution_turns"] = self.evolution_turns
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj):
        evolves_into = jsonObj["evolves_into"]
        evolution_type = EvolutionMethod(jsonObj["evolution_type"])
        evolution_level = 0
        if "evolution_level" in jsonObj:
            evolution_level = jsonObj["evolution_level"]
        evolution_item = ""
        if "evolution_item" in jsonObj:
            evolution_item = jsonObj["evolution_item"]
        evolution_turns = 0
        if "evolution_turns" in jsonObj:
            evolution_turns = jsonObj["evolution_turns"]
        return cls(evolves_into=evolves_into,
                   evolution_type=evolution_type,
                   evolution_level=evolution_level,
                   evolution_item=evolution_item,
                   evolution_turns=evolution_turns)


@dataclass
class Move:
    name: str
    level_learned_at: int
    move_learn_method: MoveSource

    def __hash__(self):
        return hash(frozenset(self.toJson().items()))

    def __eq__(self, another):
        return self.toJson() == another.toJson()

    def toJson(self):
        return {
            "name": self.name,
            "level_learned_at": self.level_learned_at,
            "move_learn_method": self.move_learn_method
        }

    @classmethod
    def fromJson(cls, jsonObj):
        name = jsonObj["name"]
        level_learned_at = jsonObj["level_learned_at"]
        move_learn_method = jsonObj["move_learn_method"]
        return cls(name=name,
                   level_learned_at=level_learned_at,
                   move_learn_method=move_learn_method)


@dataclass
class TieredMove:
    name: str
    displayName: str
    cost: int

    @classmethod
    def fromJson(cls, jsonObj):
        name = jsonObj["name"]
        displayName = jsonObj["displayName"]
        cost = jsonObj["cost"]
        return cls(name=name,
                   displayName=displayName,
                   cost=cost)


@dataclass
class Species:
    name: str
    displayName: str
    defaultSprite: str
    shinySprite: str
    types: list[EnergyType]
    moves: list[Move]
    weight: float
    evolvesFrom: str = ""
    evolutions: list[EvolutionData] = field(default_factory=list)
    stats: dict[Stat, int] = field(default_factory=dict)
    rideTypes: list[RideType] = field(default_factory=list)
    starterTypes: list[StarterType] = field(default_factory=list)
    coastal: bool = False
    unsearchable: bool = False
    uniqueCatch: bool = False

    @property
    def speciesImageUrl(self) -> str:
        return self.defaultSprite

    def getAllTypes(self) -> list[EnergyType]:
        def getTypesHelper(species: Species) -> list[EnergyType]:
            speciesTypes = species.types.copy()
            for evo in species.evolutions:
                evoTypes = getTypesHelper(SpeciesMap[evo.evolves_into])
                for evoType in evoTypes:
                    if evoType not in speciesTypes:
                        speciesTypes.append(evoType)
            return speciesTypes
        return getTypesHelper(self.getBaseForm())

    def getFinalEvoTypes(self) -> list[EnergyType]:
        out = []
        for evo in self.evolutions:
            if SpeciesMap[evo.evolves_into].evolutions:
                for evo in SpeciesMap[evo.evolves_into].evolutions:
                    for type in SpeciesMap[evo.evolves_into].types:
                        if not type in out:
                            out.append(type)
            else:
                for type in SpeciesMap[evo.evolves_into].types:
                    if not type in out:
                        out.append(type)
        if not out:
            out = self.types
        return out

    def getBaseForm(self) -> 'Species':
        if not self.evolvesFrom:
            return self
        return SpeciesMap[self.evolvesFrom].getBaseForm()

    def canLearn(self, moveName: str) -> Move | None:
        """Returns move data if this species can learn the given move."""
        for move in self.moves:
            if move.name == moveName:
                return move
        return None

    def getHeartScaleMoves(self) -> list[Move]:
        """Returns all Egg, Tutor and Remembered moves."""
        moveSources = [MoveSource.Egg, MoveSource.Tutor, MoveSource.Remembered]
        finalMoves: list[Move] = []
        finalMoveNames: set[str] = set()
        for move in self.moves:
            if move.name in finalMoveNames:
                continue
            if move.move_learn_method in moveSources:
                finalMoves.append(move)
                finalMoveNames.add(move.name)
            elif move.move_learn_method == MoveSource.Level and move.level_learned_at == 1:
                finalMoves.append(move)
                finalMoveNames.add(move.name)
        return finalMoves
    
    def getSortedMoveList(self) -> dict[MoveSource, list]:
        """Returns a multiline string of all moves that can be learned."""
        pass

    def getEvolutionMoves(self) -> list[str]:
        """Returns all moves learned on evolution or form change."""
        return [m.name for m in self.moves
                if m.move_learn_method in [MoveSource.Evolution, MoveSource.FormChange]]

    def getNewMoves(self, oldLevel: int, newLevel: int) -> list[str]:
        return [moveData.name for moveData in self.moves
                if moveData.move_learn_method in [MoveSource.Level, MoveSource.LevelOneOf]
                and oldLevel < moveData.level_learned_at <= newLevel]

    def getLevelEvolutions(self, level: int) -> list[tuple[str, int]]:
        """Return all evolutions this Pokemon could reach by the
        provided level.
        """
        if not self.evolutions:
            return []
        validEvolutions = []
        for evo in self.evolutions:
            if (evo.evolution_type == EvolutionMethod.LevelUp and
                evo.evolution_level <= level):
                validEvolutions.append((evo.evolves_into, evo.evolution_level))
                validEvolutions += SpeciesMap[evo.evolves_into].getLevelEvolutions(level)
        return validEvolutions

    def toJson(self):
        jsonObj = {}
        jsonObj["name"] = self.name
        jsonObj["displayName"] = self.displayName
        jsonObj["defaultSprite"] = self.defaultSprite
        jsonObj["shinySprite"] = self.shinySprite
        jsonObj["types"] = [e.value for e in self.types]
        if self.evolvesFrom:
            jsonObj["evolvesFrom"] = self.evolvesFrom
        if self.evolutions:
            jsonObj["evolutions"] = [e.toJson() for e in self.evolutions]
        jsonObj["weight"] = self.weight
        jsonObj["stats"] = {s.value: v for s, v in self.stats.items()}
        if self.rideTypes:
            jsonObj["rideTypes"] = [r.value for r in self.rideTypes]
        if self.starterTypes:
            jsonObj["starterTypes"] = [s.value for s in self.starterTypes]
        jsonObj["moves"] = [m.toJson() for m in self.moves]
        if self.coastal:
            jsonObj["coastal"] = self.coastal
        if self.unsearchable:
            jsonObj["unsearchable"] = self.unsearchable
        if self.uniqueCatch:
            jsonObj["uniqueCatch"] = self.uniqueCatch
        return jsonObj
        

    @classmethod
    def fromJson(cls, jsonObj):
        name = jsonObj["name"]
        displayName = jsonObj["displayName"]
        defaultSprite = jsonObj["defaultSprite"]
        shinySprite = jsonObj["shinySprite"]
        types = [EnergyType(t) for t in jsonObj["types"]]
        moves = [Move.fromJson(m) for m in jsonObj["moves"]]
        weight = jsonObj["weight"]
        evolvesFrom = ""
        if "evolvesFrom" in jsonObj:
            evolvesFrom = jsonObj["evolvesFrom"]
        evolutions = []
        if "evolutions" in jsonObj:
            evolutions = [EvolutionData.fromJson(e) for e in jsonObj["evolutions"]]
        stats = {Stat(s): v for s, v in jsonObj["stats"].items()}
        rideTypes = []
        if "rideTypes" in jsonObj:
            rideTypes = [RideType(r) for r in jsonObj["rideTypes"]]
        starterTypes = []
        if "starterTypes" in jsonObj:
            starterTypes = [StarterType(t) for t in jsonObj["starterTypes"]]
        unsearchable = False
        if "unsearchable" in jsonObj:
            unsearchable = jsonObj["unsearchable"]
        coastal = False
        if "coastal" in jsonObj:
            coastal = jsonObj["coastal"]
        unsearchable = False
        if "unsearchable" in jsonObj:
            unsearchable = jsonObj["unsearchable"]
        uniqueCatch = False
        if "uniqueCatch" in jsonObj:
            uniqueCatch = jsonObj["uniqueCatch"]
        return cls(name=name,
                   displayName=displayName,
                   defaultSprite=defaultSprite,
                   shinySprite=shinySprite,
                   types=types,
                   evolutions=evolutions,
                   moves=moves,
                   stats=stats,
                   evolvesFrom=evolvesFrom,
                   weight=weight,
                   rideTypes=rideTypes,
                   starterTypes=starterTypes,
                   coastal=coastal,
                   unsearchable=unsearchable,
                   uniqueCatch=uniqueCatch)

# A large dictionary mapping Pokemon names to their Species data.
SpeciesMap: dict[str, Species] = {}


class RecreateMovesException(Exception):
    pass


# A Pokemon is an instance of a Species. The Krabby line is a Species,
# but a trainer's specific Krabby is a Pokemon.
#
# Even though Species and Trainer are classes, we store the string keys
# instead of the entire class.
class Pokemon:
    def __init__(self,
                 name: str,
                 id: str,
                 species: str,
                 originalTrainer: str,
                 level: int,
                 spriteOverride: str,
                 moves: list[str],  # TODO: change to list[Move] once the move catalog is finished
                 movementCount: int,
                 turnsInParty: int,
                 battles: int,
                 registration: PkmnRegStatus,
                 starter: bool,
                 shiny: bool,
                 ace: bool = False,
                 hotshot: bool = False,
                 ball: str = "",
                 tmsUsed: int = 0,
                 ivanEventComplete: bool = False,
                 addedRideTypes: list[RideType] = None):
        self.name = name
        self.id = id
        self.species = species
        self.originalTrainer = originalTrainer
        self.level = level
        self.spriteOverride = spriteOverride
        self.moves = moves
        self.movementCount = movementCount
        self.turnsInParty = turnsInParty
        self.battles = battles
        self.registration = registration
        self.starter = starter
        self.shiny = shiny
        self.ace = ace
        self.hotshot = hotshot
        self.ball = ball
        self.tmsUsed = tmsUsed
        self.ivanEventComplete = ivanEventComplete
        self.addedRideTypes = addedRideTypes if addedRideTypes else []

    def __hash__(self):
        return hash(frozenset(self.toJson().items()))

    def __eq__(self, another):
        return self.id == another.id

    @property
    def displayName(self) -> str:
        return self.name if self.name else self.speciesName

    @property
    def speciesName(self) -> str:
        return SpeciesMap[self.species].displayName

    @property
    def nameAndSpecies(self) -> str:
        if self.name:
            return f"{self.name} ({self.speciesName})"
        return self.speciesName

    @property
    def detailsString(self) -> str:
        details = (f"{self.nameAndSpecies} lv{self.level} [{', '.join([t.name for t in self.types])}]: "
                   f"{self.registration.value} Pokemon")
        if self.starter:
            details += ', starter'
        if self.ace:
            details += ', ace'
        if self.hotshot:
            details += ', hotshot'
        if self.shiny:
            details += ', shiny'
        return details

    @property
    def speciesImageUrl(self) -> str:
        return SpeciesMap[self.species].speciesImageUrl

    @property
    def shinyImageUrl(self) -> str:
        return SpeciesMap[self.species].shinySprite

    @property
    def spriteImageUrl(self) -> str:
        if not self.spriteOverride:
            if self.shiny:
                return self.shinyImageUrl
            return self.speciesImageUrl
        return self.spriteOverride

    @property
    def types(self) -> list[EnergyType]:
        return SpeciesMap[self.species].types

    @property
    def evolutions(self) -> list[EvolutionData]:
        return SpeciesMap[self.species].evolutions

    @property
    def ride(self) -> bool:
        return (RideType.Ride in SpeciesMap[self.species].rideTypes or
                RideType.Ride in self.addedRideTypes)

    @property
    def fly(self) -> bool:
        return (RideType.Fly in SpeciesMap[self.species].rideTypes or
                RideType.Fly in self.addedRideTypes)

    @property
    def surf(self) -> bool:
        return (RideType.Surf in SpeciesMap[self.species].rideTypes or
                RideType.Surf in self.addedRideTypes)

    @property
    def uniqueCatch(self) -> bool:
        return SpeciesMap[self.species].uniqueCatch

    def getBaseForm(self) -> Species:
        return SpeciesMap[self.species].getBaseForm()

    def getAllTypes(self) -> list[EnergyType]:
        return SpeciesMap[self.species].getAllTypes()

    def getFinalEvoTypes(self) -> list[EnergyType]:
        return SpeciesMap[self.species].getFinalEvoTypes()

    def canLearn(self, moveName: str) -> Move | None:
        """Returns move data if this species can learn the given move."""
        return SpeciesMap[self.species].canLearn(moveName)

    def getHeartScaleMoves(self) -> list[Move]:
        """Returns all Egg, Tutor and Remembered moves."""
        speciesHeartScaleMoves = SpeciesMap[self.species].getHeartScaleMoves()
        lowLevelMoves = [m for m in SpeciesMap[self.species].moves
                         if m.move_learn_method == EvolutionMethod.LevelUp and
                         m.level_learned_at <= self.level]
        for move in lowLevelMoves:
            if move not in speciesHeartScaleMoves:
                speciesHeartScaleMoves.append(move)
        return speciesHeartScaleMoves

    def getLevelEvolutions(self, level: int) -> list[str]:
        return SpeciesMap[self.species].getLevelEvolutions(level)

    # # This returns a list of tuples with the following:
    # # - (str) The key name of the species being evolved into.
    # # - (bool) Whether the evolution is possible.
    # # - (EvolutionMethod) The evolution method object.
    # def getPossibleEvolutions(self,
    #                           trainerItems: list[Item],
    #                           trainerTile: str,
    #                           trainerInCave: bool) -> list[tuple[str, bool, 'EvolutionMethod']]:
    #     return [(evo,
    #              evoMethod.canEvolve(self, trainerItems, trainerTile, trainerInCave),
    #              evoMethod)
    #             for evo, evoMethod in self.evolutions.items()]

    def learnMove(self, move):
        """Adds a move to the Pokemon's move list if it's not already there."""
        if move not in self.moves:
            self.moves.append(move)

    def updateMoves(self, oldLevel: int, levelMod: int):
        newMoves = SpeciesMap[self.species].getNewMoves(oldLevel, self.level + levelMod)
        for move in newMoves:
            self.learnMove(move)

    def createMoves(self):
        if self.moves:
            raise RecreateMovesException("This Pokemon already has moves assigned.")
        speciesData = SpeciesMap[self.species]
        # levelMoves = []
        self.moves = []
        for moveData in speciesData.moves:
            move = moveData.name
            source = moveData.move_learn_method
            if source == MoveSource.Level:
                if moveData.level_learned_at <= self.level:
                    self.moves.append(move)
                    # levelMoves.append((move, moveData["level"]))
            if source == MoveSource.Evolution and move not in self.moves:
                self.moves.append(move)

        # Sort the moves by level.
        # levelMoves.sort(key=lambda x: x[1])

        # Get the last four.
        # if len(levelMoves) > 4:
        #     levelMoves = levelMoves[-4:]

        # self.moves = [move[0] for move in levelMoves]

    def toEmbed(self, embedColor: int, trainerLevel: int, bondLevel: int) -> Embed:
        # Find the pokemon's effective level
        pokemon_level = self.level
        moveset_str = f"{pokemon_level}"
        if pokemon_level < 5:
            moveset_str = moveset_str + " (5)"
        battle_level = min(pokemon_level, trainerLevel, bondLevel)
        battle_level = max(5, battle_level)

        level_str = f"Level: {moveset_str}"
        battleLevel_str = f"\nBattle Level: {battle_level}"
        battleCount_str = f"\nBattles fought: {self.battles}"
        tms_str = f"\nMoves Taught: {self.tmsUsed}" if self.tmsUsed else ''
        description = level_str + battleLevel_str + battleCount_str + tms_str

        # Figure out what to call this pokemon
        if self.name:
            friendlyname = f"**{self.name}** "
            title_str = f"{friendlyname} ({SpeciesMap[self.species].displayName})"
        else:
            friendlyname = f"**{SpeciesMap[self.species].displayName}** "
            title_str = friendlyname

        # If it's a trade pokemon, make it obvious
        if self.registration == PkmnRegStatus.Trade:
            title_str += " - For Trade"
        if self.starter:
            title_str += " - Starter"
        elif self.ace:
            title_str += " - Ace"
        elif self.hotshot:
            title_str += " - Hotshot"

        # Find the url for the image that will serve as the pokemon's sprite
        if not self.spriteOverride:
            sprite_url = self.spriteImageUrl
        else:
            sprite_url = self.spriteOverride

        moves = [MoveNameMap[m] for m in self.moves]
        pokemon_embed = Embed(
            title=title_str,
            description=description,
            color=embedColor)
        pokemon_embed.add_field(name='Moves',
                                value=', '.join(moves) + ' ')
        pokemon_embed.set_thumbnail(sprite_url)
        return pokemon_embed

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["name"] = self.name
        jsonObj["id"] = self.id
        jsonObj["species"] = self.species
        jsonObj["originalTrainer"] = self.originalTrainer
        jsonObj["level"] = self.level
        jsonObj["spriteOverride"] = self.spriteOverride
        jsonObj["moves"] = json.loads(json.dumps(self.moves))
        jsonObj["movementCount"] = self.movementCount
        jsonObj["turnsInParty"] = self.turnsInParty
        jsonObj["battles"] = self.battles
        jsonObj["registration"] = self.registration.value
        jsonObj["starter"] = self.starter
        jsonObj["shiny"] = self.shiny
        jsonObj["ace"] = self.ace
        jsonObj["hotshot"] = self.hotshot
        if self.ball:
            jsonObj["ball"] = self.ball
        if self.tmsUsed:
            jsonObj["tmsUsed"] = self.tmsUsed
        if self.ivanEventComplete:
            jsonObj["ivanEventComplete"] = self.ivanEventComplete
        if self.addedRideTypes:
            jsonObj["addedRideTypes"] = [r.value for r in self.addedRideTypes]
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj: dict) -> 'Pokemon|None':
        if not jsonObj:
            return None
        else:
            name = jsonObj["name"]
            if "id" in jsonObj:
                id = jsonObj["id"]
            else:
                id = str(uuid.uuid1())
            species = jsonObj["species"]
            originalTrainer = jsonObj["originalTrainer"]
            level = jsonObj["level"]
            spriteOverride = jsonObj["spriteOverride"]
            moves = jsonObj["moves"]
            movementCount = jsonObj["movementCount"]
            turnsInParty = jsonObj["turnsInParty"]
            battles = jsonObj["battles"]
            registration = PkmnRegStatus(jsonObj["registration"])
            starter = jsonObj["starter"]
            shiny = False
            if "shiny" in jsonObj:
                shiny = jsonObj["shiny"]
            ace = jsonObj["ace"]
            hotshot = jsonObj.get("hotshot", False)
            ball = ""
            if "ball" in jsonObj:
                ball = jsonObj["ball"]
            tmsUsed = jsonObj.get("tmsUsed", 0)
            ivanEventComplete = jsonObj.get("ivanEventComplete", False)
            addedRideTypes = []
            if "addedRideTypes" in jsonObj:
                addedRideTypes = [RideType(r) for r in jsonObj["addedRideTypes"]]
            return cls(name=name,
                       id=id,
                       species=species,
                       originalTrainer=originalTrainer,
                       level=level,
                       spriteOverride=spriteOverride,
                       moves=moves,
                       movementCount=movementCount,
                       turnsInParty=turnsInParty,
                       battles=battles,
                       registration=registration,
                       starter=starter,
                       shiny=shiny,
                       ace=ace,
                       hotshot=hotshot,
                       ball=ball,
                       tmsUsed=tmsUsed,
                       ivanEventComplete=ivanEventComplete,
                       addedRideTypes=addedRideTypes)

    @classmethod
    def createNewCatch(cls,
                       species: str,
                       level: int,
                       trainerName: str,
                       registration: PkmnRegStatus,
                       starter: bool = False,
                       ball: str = "",
                       shiny: bool = False,
                       uid: str = "") -> 'Pokemon':
        if not uid:
            uid = str(uuid.uuid1())
        newPokemon = Pokemon(name="",
                             id=uid,
                             species=species,
                             originalTrainer=trainerName,
                             level=level,
                             spriteOverride="",
                             moves=[],
                             movementCount=0,
                             turnsInParty=0,
                             battles=0,
                             registration=registration,
                             starter=starter,
                             shiny=shiny,
                             ace=False,
                             hotshot=False,
                             ball=ball)
        newPokemon.createMoves()
        # If the Pokemon is below level 5, give it level 5 moves anyway.
        if newPokemon.level < 5:
            newPokemon.moves += SpeciesMap[species].getNewMoves(newPokemon.level, 5)
        return newPokemon
