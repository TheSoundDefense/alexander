from testing.utils.discord_mocks import getFileReads, getFileWrites, listReadFiles, listWrittenFiles, MockContext
from testing.utils.import_utils import place_code_imports_here
from testing.utils.player import getCachedBasicPlayer, getCachedCurrentPlayer, newPlayer, setPlayer
from testing.utils.test_cases import kn_test, KNTestCase

with place_code_imports_here():
    from main import battle, report_result, respond

class BattleTests(KNTestCase):
    @kn_test
    async def test_unranked_basic(self, mockContext: MockContext):
        basic_player_1 = newPlayer()
        basic_player_1.trainerName = "Player1"
        basic_player_1.discordName = "DiscordUser1"
        setPlayer(basic_player_1)
        player1 = basic_player_1.getCurrentPlayer(regenerate=True)

        basic_player_2 = newPlayer()
        basic_player_2.discordId = "123456789012345678"
        basic_player_2.trainerName = "Player2"
        basic_player_2.discordName = "DiscordUser2"
        setPlayer(basic_player_2, "123456789012345678")
        player2 = basic_player_2.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request"):
            await battle(mockContext, "123456789012345678")

            print(listWrittenFiles())

            self.assertContext(mockContext).sentTotalMessages(1)
            print(mockContext.getMessage(0))