from testing.utils.default_values import DEFAULT_SENDER_ID
from testing.utils.import_utils import place_code_imports_here

with place_code_imports_here():
    from coreclasses.Player import BasePlayerCache, CurrentPlayerCache, Player

def newPlayer() -> Player:
    return Player(trainerName="",
                  discordId=DEFAULT_SENDER_ID,
                  discordName="",
                  avatarUrl="",
                  startTile="",
                  origin="",
                  turn=1,
                  level=0,
                  pendingLevels=0,
                  team=[],
                  box=[],
                  money=0,
                  thisTurnBattleLP=0,
                  items=[],
                  currentTile="",
                  inCave=False,
                  specializations=[],
                  queuedActions=[],
                  actionHistory=[],
                  movement=0,
                  routeBonus=0,
                  rideOrFlyUsed=False,
                  rideBonusUsed=False,
                  flyBonusUsed=False, # hasTeleported=False,
                  battleResults=[],
                  wildsSentiment=0,
                  berryFinds={},
                  badges=[],
                  blueRibbons=0,
                  whiteRibbons=0,
                  redRibbons=0,
                  rangerScore=0,
                  rangerCount=0,
                  tilesVisited=[],
                  resourcesDiscovered=0,
                  pokemonSeen=set(),
                  pokemonCaught=set(),
                  tileFinds={},
                  catchCounters={},
                  acclaim=0,
                  coordinatorFame=0,
                  sponsors=[],
                  maxSponsors=0,
                  sponsorsUsedThisTurn=0,
                  halfPriceCoordinatorTms=0,
                  elo=1000,
                  chateauTitle=False,
                  uniquePerks=[],
                  explorerPerks=[],
                  groomed=False,
                  roughedUp=False,
                  completedQuests=[],
                  unwriteable=False,
                  pendingFromBox=[],
                  studyHistory={},
                  lastGroomed=-100,
                  publishedTileFinds={},
                  tradedTileFinds={},
                  battleWins=0,
                  battleLosses=0,
                  nursery={},
                  rangerPokemonBonusSlot=None,
                  gymTMRewards=[],
                  currentGroup=None,
                  perksUsed=[])

def setPlayer(player: Player, userid: str = DEFAULT_SENDER_ID):
    BasePlayerCache[userid] = player
    CurrentPlayerCache[userid] = player.getCurrentPlayer(regenerate=True)

def getCachedBasicPlayer(userid: str = DEFAULT_SENDER_ID) -> Player:
    return BasePlayerCache[userid]

def getCachedCurrentPlayer(userid: str = DEFAULT_SENDER_ID) -> Player:
    return CurrentPlayerCache[userid]
