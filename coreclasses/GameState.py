# Any global game state, shared by everyone, belongs here. Do not add
# any coreclasses imports here unless absolutely necessary.
from enums.items import Badge
from enums.world import Terrain
from info.state_files import GAME_STATE_FILE
from utils.state_io import read_state_json, write_state_json

class GameState:
    # This class can only be instantiated from JSON.
    def __init__(self, jsonObj):
        self.turn: int = jsonObj["turn"] if 'turn' in jsonObj else 1
        self.pokedex: dict[str, set[Terrain]] = {}
        if "pokedex" in jsonObj:
            self.pokedex = {p: {Terrain(b) for b in bl} for p, bl in jsonObj["pokedex"].items()}
        self.queuedPokedex: dict[str, set[Terrain]] = {}
        if "queuedPokedex" in jsonObj:
            self.queuedPokedex = {p: {Terrain(b) for b in bl} for p, bl in jsonObj["queuedPokedex"].items()}
        # This maps coordinates to the Discord ID of the discoverer.
        self.hiddenDiscoveries: dict[str, str] = {}
        if "hiddenDiscoveries" in jsonObj:
            self.hiddenDiscoveries = jsonObj["hiddenDiscoveries"]
        # This maps species to the Discord ID of the discoverer.
        self.uniqueCatchesFound: dict[str, str] = {}
        if "uniqueCatchesFound" in jsonObj:
            self.uniqueCatchesFound = jsonObj["uniqueCatchesFound"]
        self.uniqueCatchesCaught: list[str] = []
        if "uniqueCatchesCaught" in jsonObj:
            self.uniqueCatchesCaught = jsonObj["uniqueCatchesCaught"]
        self.newFlyways = {}
        if "newFlyways" in jsonObj:
            self.newFlyways = jsonObj["newFlyways"]
        self.newFerries = {}
        if "newFerries" in jsonObj:
            self.newFerries = jsonObj["newFerries"]
        self.bugCatches: list[str] = jsonObj.get("bugCatches", [])
        self.challengeCounts: dict[Badge, dict[str, int | bool]] = self.defaultChallengeCounts \
            if "challengeCounts" not in jsonObj \
            else {Badge(badge): data for badge, data in jsonObj["challengeCounts"].items()}
        self.summer: bool = jsonObj.get("summer", False)
        self.ubProgress: int = jsonObj.get("ubProgress", 0)
        self.ubLocations: list[str] = jsonObj.get("ubLocations", ['25,4', '21,10'])

    def getTurn(self) -> int:
        return self.turn
    
    def advanceTurn(self):
        """Move the turn to the next period."""
        self.turn += 1
        # Add any queued discoveries to the public-facing data.
        for pokemonName, biomes in self.queuedPokedex.items():
            if pokemonName not in self.pokedex:
                self.pokedex[pokemonName] = set()
            for biome in biomes:
                self.pokedex[pokemonName].add(biome)
        self.queuedPokedex = {}

    # Only use this in case of emergency.
    def setTurn_BreakGlass(self, turn: int):
        """Manually set the turn. Only use in case of emergency."""
        self.turn = turn

    def isHiddenBiomeDiscovered(self, hiddenCoords: str) -> bool:
        return hiddenCoords in self.hiddenDiscoveries

    def discoverHiddenBiome(self, hiddenCoords: str, userid: str):
        if hiddenCoords in self.hiddenDiscoveries:
            raise ValueError("This hidden area has already been discovered.")
        self.hiddenDiscoveries[hiddenCoords] = userid

    def getHiddenBiomeDiscoverer(self, hiddenCoords: str) -> str | None:
        if hiddenCoords not in self.hiddenDiscoveries:
            return None
        return self.hiddenDiscoveries[hiddenCoords]

    def isUniqueCatchDiscovered(self, species: str) -> bool:
        return species in self.uniqueCatchesFound

    def discoverUniqueCatch(self, species: str, userid: str):
        if species in self.uniqueCatchesFound:
            raise ValueError("This species has already been discovered.")
        self.uniqueCatchesFound[species] = userid

    def getUniqueCatchDiscoverer(self, species: str) -> str | None:
        if species not in self.uniqueCatchesFound:
            return None
        return self.uniqueCatchesFound[species]

    def hasPlayerDiscoveredUniqueCatch(self, userid: str) -> bool:
        return userid in list(self.uniqueCatchesFound.values())

    def catchUniquePokemon(self, species: str):
        self.uniqueCatchesCaught.append(species)

    def queueDiscoveredPokemon(self, pokemonName: str, biome: Terrain):
        if pokemonName not in self.queuedPokedex:
            self.queuedPokedex[pokemonName] = set()
        self.queuedPokedex[pokemonName].add(biome)

    def isNewPokemon(self, pokemonName: str) -> bool:
        return (pokemonName not in self.pokedex and
                pokemonName not in self.queuedPokedex)

    def isNewPokemonForBiome(self, pokemonName: str, biome: Terrain) -> bool:
        if biome == Terrain.SafariPark:
            return False
        if pokemonName in self.pokedex:
            if biome in self.pokedex[pokemonName]:
                return False
        if pokemonName in self.queuedPokedex:
            if biome in self.queuedPokedex[pokemonName]:
                return False
        return True

    def pokemonBiomes(self, pokemonName: str) -> list[Terrain] | None:
        if pokemonName not in self.pokedex:
            return []
        return [b for b in self.pokedex[pokemonName]]

    def getPokemonInBiome(self, biome: Terrain) -> list[str]:
        pokemonList = []
        for pokemon, biomeList in self.pokedex.items():
            if biome in biomeList:
                pokemonList.append(pokemon)
        return pokemonList

    def isPokemonInPokedex(self, pokemonName: str) -> bool:
        return pokemonName in self.pokedex

    def getPokedexCount(self) -> int:
        return len(self.pokedex)

    def getFullPokedexCount(self) -> int:
        pokedexCopy = self.pokedex.copy()
        queuedPokedexCopy = self.queuedPokedex.copy()
        for pokemonName in queuedPokedexCopy:
            if pokemonName not in pokedexCopy:
                pokedexCopy[pokemonName] = set()
        return len(pokedexCopy)

    @property
    def bugContestActive(self) -> bool:
        return 9 <= self.turn <= 11

    @property
    def bugContestComplete(self) -> bool:
        return self.turn > 11

    @property
    def fossilContestActive(self) -> bool:
        return 11 <= self.turn <= 13

    @property
    def defaultChallengeCounts(self) -> dict[Badge, dict[str, int | bool]]:
        return {badge: {'count': 0, 'override': False} for badge in Badge}

    def registerBugCatch(self, species: str):
        self.bugCatches.insert(0, species)
        if len(self.bugCatches) > 10:
            self.bugCatches = self.bugCatches[:10]

    def getBugRecency(self, species: str) -> int:
        for i, bug in enumerate(self.bugCatches):
            if bug == species:
                return i + 1
        return 0

    def toJson(self):
        jsonObj = {}
        jsonObj["turn"] = self.turn
        jsonObj["pokedex"] = {p: [b.value for b in bl] for p, bl in self.pokedex.items()}
        jsonObj["queuedPokedex"] = {p: [b.value for b in bl] for p, bl in self.queuedPokedex.items()}
        jsonObj["hiddenDiscoveries"] = self.hiddenDiscoveries.copy()
        jsonObj["uniqueCatchesFound"] = self.uniqueCatchesFound.copy()
        jsonObj["uniqueCatchesCaught"] = self.uniqueCatchesCaught.copy()
        jsonObj["newFlyways"] = self.newFlyways.copy()
        jsonObj["newFerries"] = self.newFerries.copy()
        jsonObj["bugCatches"] = self.bugCatches.copy()
        jsonObj["challengeCounts"] = {badge.value: data.copy() for badge, data in self.challengeCounts.items()}
        jsonObj["summer"] = self.summer
        jsonObj["ubProgress"] = self.ubProgress
        jsonObj["ubLocations"] = self.ubLocations.copy()
        return jsonObj
    
    def save(self):
        write_state_json(GAME_STATE_FILE, self.toJson())
    
    @classmethod
    def load(cls) -> 'GameState':
        gameStateJson = read_state_json(GAME_STATE_FILE)
        return cls(gameStateJson)
