import json

from enums.battle import BattleType, ResultReport


class InvalidBattleException(Exception):
    pass


class Battle:
    def __init__(self,
                 sender: str,
                 opponent1: str,
                 turn: int,
                 public: bool,
                 type: BattleType = BattleType.Normal,
                 ally: str = "",
                 opponent2: str = "",
                 allyConfirmed: bool = False,
                 opponent1Confirmed: bool = False,
                 opponent2Confirmed: bool = False,
                 senderWinner: ResultReport = ResultReport.Unreported,
                 allyWinner: ResultReport = ResultReport.Unreported,
                 opponent1Winner: ResultReport = ResultReport.Unreported,
                 opponent2Winner: ResultReport = ResultReport.Unreported):
        self.sender = sender
        self.opponent1 = opponent1
        self.turn = turn
        self.public = public
        self.type = type
        self.ally = ally
        self.opponent2 = opponent2
        self.allyConfirmed = allyConfirmed
        self.opponent1Confirmed = opponent1Confirmed
        self.opponent2Confirmed = opponent2Confirmed
        self.senderWinner = senderWinner
        self.allyWinner = allyWinner
        self.opponent1Winner = opponent1Winner
        self.opponent2Winner = opponent2Winner
        if self.type == BattleType.Multi:
            if not self.ally or not self.opponent2:
                raise InvalidBattleException("Multi battles must have an ally and a second opponent.")
        else:
            if self.ally or self.opponent2 or self.allyConfirmed or self.opponent2Confirmed:
                raise InvalidBattleException("Normal battles cannot have allies or multiple opponents.")

    def confirmAlly(self):
        self.allyConfirmed = True

    def confirmOpponent1(self):
        self.opponent1Confirmed = True

    def confirmOpponent2(self):
        self.opponent2Confirmed = True

    def userInBattle(self, userid: str) -> bool:
        return (self.sender == userid or self.ally == userid
                or self.opponent1 == userid or self.opponent2 == userid)

    def userConfirmedForBattle(self, userid: str) -> bool:
        if self.sender == userid:
            return True
        if self.ally == userid:
            return self.allyConfirmed
        if self.opponent1 == userid:
            return self.opponent1Confirmed
        if self.opponent2 == userid:
            return self.opponent2Confirmed
        return False

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["sender"] = self.sender
        jsonObj["opponent1"] = self.opponent1
        jsonObj["turn"] = self.turn
        jsonObj["public"] = self.public
        jsonObj["type"] = self.type
        jsonObj["ally"] = self.ally
        jsonObj["opponent2"] = self.opponent2
        jsonObj["allyConfirmed"] = self.allyConfirmed
        jsonObj["opponent1Confirmed"] = self.opponent1Confirmed
        jsonObj["opponent2Confirmed"] = self.opponent2Confirmed
        jsonObj["senderWinner"] = self.senderWinner
        jsonObj["allyWinner"] = self.allyWinner
        jsonObj["opponent1Winner"] = self.opponent1Winner
        jsonObj["opponent2Winner"] = self.opponent2Winner
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj) -> 'Battle':
        sender = jsonObj["sender"]
        opponent1 = jsonObj["opponent1"]
        turn = jsonObj["turn"]
        public = jsonObj["public"]
        type = jsonObj["type"]
        ally = jsonObj["ally"]
        opponent2 = jsonObj["opponent2"]
        allyConfirmed = jsonObj["allyConfirmed"]
        opponent1Confirmed = jsonObj["opponent1Confirmed"]
        opponent2Confirmed = jsonObj["opponent2Confirmed"]
        senderWinner = jsonObj["senderWinner"]
        allyWinner = jsonObj["allyWinner"]
        opponent1Winner = jsonObj["opponent1Winner"]
        opponent2Winner = jsonObj["opponent2Winner"]
        return cls(sender=sender,
                   opponent1=opponent1,
                   turn=turn,
                   public=public,
                   type=type,
                   ally=ally,
                   opponent2=opponent2,
                   allyConfirmed=allyConfirmed,
                   opponent1Confirmed=opponent1Confirmed,
                   opponent2Confirmed=opponent2Confirmed,
                   senderWinner=senderWinner,
                   allyWinner=allyWinner,
                   opponent1Winner=opponent1Winner,
                   opponent2Winner=opponent2Winner)


class BattleResult:
    def __init__(self,
                 opponents: list[str],
                 ally: str,
                 wasWon: bool,
                 battleType: BattleType,
                 turn: int):
        self.opponents = opponents
        self.ally = ally
        self.wasWon = wasWon
        self.battleType = battleType
        self.turn = turn

    def toJson(self) -> dict:
        jsonObj = {}
        jsonObj["opponents"] = json.loads(json.dumps(self.opponents))
        jsonObj["ally"] = self.ally
        jsonObj["wasWon"] = self.wasWon
        jsonObj["battleType"] = self.battleType
        jsonObj["turn"] = self.turn
        return jsonObj

    @classmethod
    def fromJson(cls, jsonObj):
        opponents = jsonObj["opponents"]
        ally = jsonObj["ally"]
        wasWon = jsonObj["wasWon"]
        battleType = BattleType(jsonObj["battleType"])
        turn = jsonObj["turn"]
        return cls(opponents=opponents,
                   ally=ally,
                   wasWon=wasWon,
                   battleType=battleType,
                   turn=turn)
