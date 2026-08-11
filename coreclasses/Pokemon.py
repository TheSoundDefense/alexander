from dataclasses import dataclass, field
from enums.pokemon import EnergyType, EvolutionMethod, MoveSource, Sex


@dataclass
class EvolutionData:
    evolves_into: str
    evolution_type: EvolutionMethod
    evolution_level: int = 0

    @classmethod
    def fromJson(cls, jsonObj):
        evolves_into = jsonObj["evolves_into"]
        evolution_type = EvolutionMethod(jsonObj["evolution_type"])
        evolution_level = jsonObj["evolution_level"]
        return cls(evolves_into=evolves_into,
                   evolution_type=evolution_type,
                   evolution_level=evolution_level)


@dataclass
class SpeciesMove:
    name: str
    level_up_move: bool

    @classmethod
    def fromJson(cls, jsonObj):
        name = jsonObj["name"]
        level_up_move = jsonObj["level_up_move"]
        return cls(name=name,
                   level_up_move=level_up_move)


@dataclass
class Species:
    name: str
    displayName: str
    defaultSprite: str
    types: list[EnergyType]
    moves: list[SpeciesMove]
    evolutions: list[EvolutionData] = field(default_factory=list)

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

    @classmethod
    def fromJson(cls, jsonObj):
        name = jsonObj["name"]
        displayName = jsonObj["display_name"]
        default_sprite = jsonObj["default_sprite"]
        types = [EnergyType(t) for t in jsonObj["types"]]
        evolutions = []
        if "evolutions" in jsonObj:
            evolutions = [EvolutionData.fromJson(e) for e in jsonObj["evolutions"]]
        moves = [SpeciesMove.fromJson(m) for m in jsonObj["moves"]]
        return cls(name=name,
                   displayName=displayName,
                   default_sprite=default_sprite,
                   types=types,
                   evolutions=evolutions,
                   moves=moves)

# A large dictionary mapping Pokemon names to their Species data.
SpeciesMap: dict[str, Species] = {}
