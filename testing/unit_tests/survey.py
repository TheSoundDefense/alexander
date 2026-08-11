from interactions import TextStyles

from testing.utils.discord_mocks import MockContext
from testing.utils.import_utils import place_code_imports_here
from testing.utils.player import getCachedBasicPlayer, getCachedCurrentPlayer, newPlayer, setPlayer
from testing.utils.test_cases import kn_test, KNTestCase

with place_code_imports_here():
    from coreclasses.Item import Item
    from coreclasses.Player import CatchHolder, SurveyAction
    from enums.pokemon import Sex
    from main import BtnSurveyCatchCallback, survey, survey_modal_callback
    from utils.evolution_level import EvolutionLevelOptions

class SurveyTests(KNTestCase):
    @kn_test
    async def test_survey_basic(self, mockContext: MockContext):
        basic_player = newPlayer()
        basic_player.level = 40
        basic_player.badges = ["Falling Badge", "Hunt Badge", "Fairy Badge", "Psychic Badge", "Plant Badge", "Rumble Badge", "Detox Badge"]
        basic_player.currentTile = "8:12"
        basic_player.addItem(Item(name="pokeball", quantity=1))
        basic_player.addItem(Item(name="ultraball", quantity=1))
        setPlayer(basic_player)
        current_player = basic_player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial survey"):
            await survey(ctx=mockContext)

            expectedSurveyAction = SurveyAction(location="8:12",
                                                spots=['pichu'],
                                                catches=[],
                                                markForCatch='',
                                                catchesLeft=1,
                                                ballsRemaining=[1,0,1],
                                                tileFinds={'pichu': 2},
                                                resolved=False,
                                                actionTurn=1)

            self.assertBasicPlayer(basic_player).hasChangedOnly("QueuedActions")
            self.assertCurrentPlayer(current_player).hasChangedOnly("QueuedActions")

            cached_basic_player = getCachedBasicPlayer()
            player_action = cached_basic_player.queuedActions[0]
            self.assertObjectsEqual(player_action, expectedSurveyAction)

            cached_current_player = getCachedCurrentPlayer()
            player_action = cached_current_player.queuedActions[0]
            self.assertObjectsEqual(player_action, expectedSurveyAction)

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("While exploring Tile 8:12, you encountered:")
            self.assertMessage(message).content().contains("Catch-rate: 2,  [Pichu]")
            self.assertMessage(message).content().contains("You can make up to 1 catch this survey.")
            self.assertMessage(message).content().contains("[Poké Balls: 1]   [Great Balls: 0]   [Ultra Balls: 1]")
            self.assertMessage(message).content().contains("What would you like to do next?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Catch Pichu")
            self.assertMessage(message).component(0).customIdContains("BtnSurveyCatch_2")
            self.assertMessage(message).component(0).customIdContains("pichu")
            self.assertMessage(message).component(1).labelEquals("Move On")
            self.assertMessage(message).component(1).customIdContains("BtnSurveyCatch_0")
            self.assertMessage(message).component(1).customIdContains("end")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Begin catch"):
            await BtnSurveyCatchCallback(ctx=mockContext, selection="12", species="pichu")

            expectedSurveyAction = SurveyAction(location="8:12",
                                                spots=['pichu'],
                                                catches=[],
                                                markForCatch='',
                                                catchesLeft=1,
                                                ballsRemaining=[1,0,1],
                                                tileFinds={'pichu': 2},
                                                resolved=False,
                                                actionTurn=1)

            self.assertBasicPlayer(basic_player).hasChangedOnly("QueuedActions")
            self.assertCurrentPlayer(current_player).hasChangedOnly("QueuedActions")

            cached_basic_player = getCachedBasicPlayer()
            player_action = cached_basic_player.queuedActions[0]
            self.assertObjectsEqual(player_action, expectedSurveyAction)

            cached_current_player = getCachedCurrentPlayer()
            player_action = cached_current_player.queuedActions[0]
            self.assertObjectsEqual(player_action, expectedSurveyAction)

            self.assertContext(mockContext).sentTotalMessages(1)
            self.assertContext(mockContext).sentModal()

            self.assertContext(mockContext).modal().titleEquals("Evolve Pichu?")
            self.assertContext(mockContext).modal().customIdEquals("evoModalSurvey_pichu_KNM_37_KNM_12")
            self.assertContext(mockContext).modal().hasTotalInputTexts(1)

            self.assertContext(mockContext).modal().inputText(0).labelEquals("Pichu evolved at (0 to not evolve)")
            self.assertContext(mockContext).modal().inputText(0).placeholderEquals("11 (max 37)")
            self.assertContext(mockContext).modal().inputText(0).customIdEquals("evoLevel1")
            self.assertContext(mockContext).modal().inputText(0).styleEquals(TextStyles.SHORT)

        with self.subTest("Complete catch"):
            await survey_modal_callback(ctx=mockContext,
                                        species="pichu",
                                        catchLevel="37",
                                        selection="12",
                                        evoLevel1="20")
            
            evoOptions = EvolutionLevelOptions(evoLevel1=20,
                                               evoSpecies1="pikachu")
            catchHolders = [CatchHolder(species="pichu",
                                        ball="ultraball",
                                        level=37,
                                        id="uuid-0",
                                        evoOptions=evoOptions,
                                        sex=Sex.Female)]
            expectedSurveyAction = SurveyAction(location="8:12",
                                                spots=[],
                                                catches=catchHolders,
                                                markForCatch="",
                                                catchesLeft=1,
                                                ballsRemaining=[1,0,1],
                                                tileFinds={"pichu": 2},
                                                resolved=True,
                                                actionTurn=1)

            self.assertBasicPlayer(basic_player).hasChangedOnly("QueuedActions")
            self.assertCurrentPlayer(current_player).hasChangedOnly("QueuedActions", "Team", "PokemonSeen", "TileFinds", "Items", "PokemonCaught", "Level")

            cached_basic_player = getCachedBasicPlayer()
            player_action = cached_basic_player.queuedActions[0]
            self.assertObjectsEqual(player_action, expectedSurveyAction)

            cached_current_player = getCachedCurrentPlayer()
            player_action = cached_current_player.queuedActions[0]
            self.assertObjectsEqual(player_action, expectedSurveyAction)

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)
            self.assertMessage(message).doesNot().hasEmbeds()

            self.assertMessage(message).content().contains("While exploring Tile 8:12, you encountered:")
            self.assertMessage(message).content().contains("Catch-rate: 2,  [Pichu]  (Caught with Ultra Ball!)")
            self.assertMessage(message).content().contains("Pichu caught!")
            self.assertMessage(message).content().contains("Survey complete!")

            self.assertMessage(message).hasTotalComponents(1)
            self.assertMessage(message).component(0).labelEquals("Move On")
            self.assertMessage(message).component(0).customIdContains("BtnSurveyCatch_0")
            self.assertMessage(message).component(0).customIdContains("end")

        with self.subTest("Finish survey"):
            await BtnSurveyCatchCallback(ctx=mockContext, selection="0", species="end")

            evoOptions = EvolutionLevelOptions(evoLevel1=20,
                                               evoSpecies1="pikachu")
            catchHolders = [CatchHolder(species="pichu",
                                        ball="ultraball",
                                        level=37,
                                        id="uuid-0",
                                        evoOptions=evoOptions,
                                        sex=Sex.Female)]
            expectedSurveyAction = SurveyAction(location="8:12",
                                                spots=[],
                                                catches=catchHolders,
                                                markForCatch="",
                                                catchesLeft=1,
                                                ballsRemaining=[1,0,1],
                                                tileFinds={"pichu": 2},
                                                resolved=True,
                                                actionTurn=1)

            self.assertBasicPlayer(basic_player).hasChangedOnly("QueuedActions")
            self.assertCurrentPlayer(current_player).hasChangedOnly("QueuedActions", "Team", "PokemonSeen", "TileFinds", "Items", "PokemonCaught", "Level")

            cached_basic_player = getCachedBasicPlayer()
            player_action = cached_basic_player.queuedActions[0]
            self.assertObjectsEqual(player_action, expectedSurveyAction)

            cached_current_player = getCachedCurrentPlayer()
            player_action = cached_current_player.queuedActions[0]
            self.assertObjectsEqual(player_action, expectedSurveyAction)

            self.assertContext(mockContext).sentTotalMessages(3)
            message = mockContext.getMessage(2)
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

            self.assertMessage(message).content().equals("Survey complete!")
