from dataclasses import dataclass, field

from coreclasses.Pokemon import SpeciesMap

@dataclass
class FishingContestData:
    heaviestWeight: float = 0.0
    waterRouteMovement: int = 0
    oceanMovement: int = 0
    whirlpoolMovement: int = 0

    def getWeightMultiplier(self) -> float:
        baseMultiplier = 1.0
        for _ in range(self.waterRouteMovement):
            baseMultiplier *= 1.1
        for _ in range(self.oceanMovement):
            baseMultiplier *= 1.2
        for _ in range(self.whirlpoolMovement):
            baseMultiplier *= 1.3
        return baseMultiplier

    def clearMovement(self):
        self.waterRouteMovement = 0
        self.oceanMovement = 0
        self.whirlpoolMovement = 0

    def toJson(self) -> dict:
        return {
            "heaviestWeight": self.heaviestWeight,
            "waterRouteMovement": self.waterRouteMovement,
            "oceanMovement": self.oceanMovement,
            "whirlpoolMovement": self.whirlpoolMovement
        }

    @classmethod
    def fromJson(cls, jsonObj) -> 'FishingContestData':
        heaviestWeight = jsonObj["heaviestWeight"]
        waterRouteMovement = jsonObj["waterRouteMovement"]
        oceanMovement = jsonObj["oceanMovement"]
        whirlpoolMovement = jsonObj["whirlpoolMovement"]
        return cls(heaviestWeight=heaviestWeight,
                   waterRouteMovement=waterRouteMovement,
                   oceanMovement=oceanMovement,
                   whirlpoolMovement=whirlpoolMovement)


@dataclass
class FishingContestWinner:
    discordId: str
    weight: float

    def toJson(self):
        return {
            "discordId": self.discordId,
            "weight": self.weight
        }

    @classmethod
    def fromJson(cls, jsonObj) -> 'FishingContestWinner':
        discordId = jsonObj["discordId"]
        weight = jsonObj["weight"]
        return cls(discordId=discordId,
                   weight=weight)


@dataclass
class FishingContestFinalScore:
    winners: list[FishingContestWinner] = field(default_factory=list)
    # The list of Pokemon rewards, mapped to the player who claimed them.
    rewards: dict[str, str] = field(default_factory=dict)

    def nextPlayer(self) -> str | None:
        """Returns the ID of the next player to claim a reward."""
        for winner in self.winners:
            if winner.discordId not in list(self.rewards.values()):
                return winner.discordId
        return None

    def availablePokemonRewards(self) -> list[str]:
        """Returns all Pokemon rewards still available."""
        return [reward for reward, player in self.rewards.items() if not player]

    def toJson(self):
        return {
            "winners": [w.toJson() for w in self.winners],
            "rewards": {pk: pl for pk, pl in self.rewards.items()}
        }

    @classmethod
    def fromJson(cls, jsonObj) -> 'FishingContestFinalScore':
        winners = [FishingContestWinner.fromJson(w) for w in jsonObj["winners"]]
        rewards = jsonObj["rewards"]
        return cls(winners=winners,
                   rewards=rewards)


@dataclass
class BugContestData:
    bestCatches: list[tuple[str, int]] = field(default_factory=list)

    def addCatch(self, species, score):
        self.bestCatches.append((species, score))
        self.bestCatches.sort(key=lambda x: x[1], reverse=True)
        if len(self.bestCatches) > 3:
            self.bestCatches = self.bestCatches[:3]

    def displayString(self) -> str:
        if not self.bestCatches:
            return "No catches yet!"
        return ", ".join([f"{SpeciesMap[p].displayName} ({s})" for p, s in self.bestCatches])

    def toJson(self):
        return [(p, s) for p, s in self.bestCatches]

    @classmethod
    def fromJson(cls, jsonObj) -> 'BugContestData':
        bestCatches = [(p, s) for p, s in jsonObj]
        return cls(bestCatches=bestCatches)
