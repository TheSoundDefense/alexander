from dataclasses import dataclass, field
from enums.pokemon import EnergyType, EvolutionMethod, MoveSource, RideType, StarterType, Stat


@dataclass
class EvolutionData:
    evolves_into: str
    evolution_type: EvolutionMethod
    evolution_level: int = 0
    evolution_item: str = ""
    evolution_turns: int = 0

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
    move_learn_method: str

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
class Species:
    name: str
    displayName: str
    defaultSprite: str
    types: list[EnergyType]
    moves: list[Move]
    weight: float
    evolvesFrom: str = ""
    evolutions: list[EvolutionData] = field(default_factory=list)
    stats: dict[Stat, int] = field(default_factory=dict)
    rideTypes: list[RideType] = field(default_factory=list)
    starterTypes: list[StarterType] = field(default_factory=list)

    @property
    def speciesImageUrl(self) -> str:
        return self.defaultSprite

    def canLearn(self, move: str) -> dict | None:
        """Returns true if this species can learn the given move."""
        if move in self.moves:
            return self.moves[move]
        return None
    
    def getSortedMoveList(self) -> dict[MoveSource, list]:
        """Returns a multiline string of all moves that can be learned."""
        pass

    def toJson(self):
        jsonObj = {}
        jsonObj["name"] = self.name
        jsonObj["displayName"] = self.displayName
        jsonObj["defaultSprite"] = self.defaultSprite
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
        return jsonObj
        

    @classmethod
    def fromJson(cls, jsonObj):
        name = jsonObj["name"]
        displayName = jsonObj["displayName"]
        defaultSprite = jsonObj["defaultSprite"]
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
        return cls(name=name,
                   displayName=displayName,
                   defaultSprite=defaultSprite,
                   types=types,
                   evolutions=evolutions,
                   moves=moves,
                   stats=stats,
                   evolvesFrom=evolvesFrom,
                   weight=weight,
                   rideTypes=rideTypes,
                   starterTypes=starterTypes)

# A large dictionary mapping Pokemon names to their Species data.
SpeciesMap: dict[str, Species] = {}
