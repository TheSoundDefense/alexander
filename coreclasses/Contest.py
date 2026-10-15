from dataclasses import dataclass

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