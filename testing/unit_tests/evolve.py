from testing.utils.discord_mocks import MockContext
from testing.utils.import_utils import place_code_imports_here
from testing.utils.player import getCachedBasicPlayer, getCachedCurrentPlayer, newPlayer, setPlayer
from testing.utils.test_cases import kn_test, KNTestCase

with place_code_imports_here():
    from coreclasses.Item import Item
    from coreclasses.Player import EvolveAction
    from coreclasses.Pokemon import PendingMove, Pokemon
    from enums.messages import CardType
    from main import evolve, evolve_callback, evolve_cancel_callback

class EvolveTests(KNTestCase):
    @kn_test
    async def test_evolve_basic(self, mockContext: MockContext):
        player = newPlayer()
        nymble = Pokemon.createNewCatch(species="nymble",
                                        level=24,
                                        trainerName="default",
                                        uid="nymble-id")
        player.team.append(nymble)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        await evolve(ctx=mockContext, pokemon="nymble-id")

        self.assertBasicPlayer(player).hasNotChanged()
        self.assertCurrentPlayer(currentPlayer).hasNotChanged()

        self.assertContext(mockContext).sentTotalMessages(1)
        message = mockContext.getMessage(0)

        self.assertMessage(message).content().contains("Lokix: Evolves at level 24")
        self.assertMessage(message).content().contains("Would you like to evolve Nymble?")

        self.assertMessage(message).hasTotalComponents(2)
        self.assertMessage(message).component(0).labelEquals("Evolve into Lokix")
        self.assertMessage(message).component(0).customIdContains("evolvepokemon")
        self.assertMessage(message).component(0).customIdContains("nymble_id")
        self.assertMessage(message).component(0).customIdContains("lokix")
        self.assertMessage(message).component(1).labelEquals("Cancel")
        self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

        self.assertMessage(message).doesNot().hasEmbeds()

    @kn_test
    async def test_evolve_cancel(self, mockContext: MockContext):
        player = newPlayer()
        nymble = Pokemon.createNewCatch(species="nymble",
                                        level=24,
                                        trainerName="default",
                                        uid="nymble-id")
        player.team.append(nymble)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        await evolve_cancel_callback(ctx=mockContext)

        self.assertBasicPlayer(player).hasNotChanged()
        self.assertCurrentPlayer(currentPlayer).hasNotChanged()

        self.assertContext(mockContext).sentTotalMessages(1)
        message = mockContext.getMessage(0)

        self.assertMessage(message).content().contains("This action has been cancelled.")
        self.assertMessage(message).doesNot().hasComponents()
        self.assertMessage(message).doesNot().hasEmbeds()

    @kn_test
    async def test_evolve_confirm(self, mockContext: MockContext):
        player = newPlayer()
        nymble = Pokemon.createNewCatch(species="nymble",
                                        level=24,
                                        trainerName="default",
                                        uid="nymble-id")
        player.team.append(nymble)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        await evolve_callback(ctx=mockContext,
                              pkmnid="nymble-id",
                              evospecies="lokix")
        
        expectedEvolveAction = EvolveAction(pkmnId="nymble-id",
                                            pkmnName="Nymble",
                                            newSpecies="lokix",
                                            newMoves=["Lunge"],
                                            turn=1)

        self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
        cachedBasicPlayer = getCachedBasicPlayer()
        self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
        playerAction = cachedBasicPlayer.queuedActions[0]
        self.assertObjectsEqual(playerAction, expectedEvolveAction)

        self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
        self.assertCurrentPlayer(currentPlayer).pokemon("nymble-id").hasChangedOnly("species", "moves")
        cachedCurrentPlayer = getCachedCurrentPlayer()
        self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
        playerAction = cachedCurrentPlayer.queuedActions[0]
        self.assertObjectsEqual(playerAction, expectedEvolveAction)

        lokix = cachedCurrentPlayer.getPokemon("nymble-id")
        self.assertEqual(lokix.species, "lokix")
        expectedMoves = nymble.moves + ["Lunge"]
        self.assertCountEqual(lokix.moves, expectedMoves)

        self.assertContext(mockContext).sentTotalMessages(1)
        message = mockContext.getMessage(0)

        self.assertMessage(message).doesNot().hasContent()
        self.assertMessage(message).doesNot().hasComponents()
        self.assertMessage(message).hasTotalEmbeds(1)
        self.assertMessage(message).embed(0).titleEquals("What? Nymble is evolving!")
        self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Nymble evolved into Lokix!")
        self.assertMessage(message).embed(0).descriptionContains("Your Pokemon learned the following moves: Lunge")
        self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
        self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/lokix.png")

    @kn_test
    async def test_evolve_pokemon_not_found(self, mockContext: MockContext):
        player = newPlayer()
        nymble = Pokemon.createNewCatch(species="nymble",
                                        level=24,
                                        trainerName="default",
                                        uid="nymble-id")
        player.team.append(nymble)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="nymble-id-2")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()

            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("Where did it go?")
            self.assertMessage(message).embed(0).descriptionEquals("The Pokemon you're trying to evolve is no longer in your party.")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="nymble-id-2",
                                evospecies="lokix")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()

            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("Where did it go?")
            self.assertMessage(message).embed(0).descriptionEquals("The Pokemon you're trying to evolve is no longer in your party.")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_pokemon_not_high_enough_level(self, mockContext: MockContext):
        player = newPlayer()
        nymble = Pokemon.createNewCatch(species="nymble",
                                        level=22,
                                        trainerName="default",
                                        uid="nymble-id")
        player.team.append(nymble)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="nymble-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Nymble cannot evolve at this time.")
            self.assertMessage(message).content().contains("Nymble's evolutions:")
            self.assertMessage(message).content().contains("Lokix: Evolves at level 24")
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="nymble-id",
                                evospecies="lokix")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("It can't evolve anymore?")
            self.assertMessage(message).embed(0).descriptionEquals("For some reason, Nymble can't evolve anymore. Did you lose an evolution item?")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_with_item(self, mockContext: MockContext):
        player = newPlayer()
        gligar = Pokemon.createNewCatch(species="gligar",
                                        level=38,
                                        trainerName="default",
                                        uid="gligar-id")
        player.team.append(gligar)
        player.addItem(Item(name="razorfang", quantity=1))

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="gligar-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Gliscor: Evolves at level 38 with a Razor Fang")
            self.assertMessage(message).content().contains("Would you like to evolve Gligar?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Gliscor")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("gligar_id")
            self.assertMessage(message).component(0).customIdContains("gliscor")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="gligar-id",
                                evospecies="gliscor")
            
            expectedEvolveAction = EvolveAction(pkmnId="gligar-id",
                                                pkmnName="Gligar",
                                                newSpecies="gliscor",
                                                item="razorfang",
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions", "Items")
            self.assertCurrentPlayer(currentPlayer).pokemon("gligar-id").hasChangedOnly("species")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)
            self.assertEqual(cachedCurrentPlayer.items, [])

            gliscor = cachedCurrentPlayer.getPokemon("gligar-id")
            self.assertEqual(gliscor.species, "gliscor")

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Gligar is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Gligar evolved into Gliscor!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/gliscor.png")

    @kn_test
    async def test_evolve_pokemon_missing_item(self, mockContext: MockContext):
        player = newPlayer()
        gligar = Pokemon.createNewCatch(species="gligar",
                                        level=38,
                                        trainerName="default",
                                        uid="gligar-id")
        player.team.append(gligar)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="gligar-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Gligar cannot evolve at this time.")
            self.assertMessage(message).content().contains("Gligar's evolutions:")
            self.assertMessage(message).content().contains("Gliscor: Evolves at level 38 with a Razor Fang")
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="gligar-id",
                                evospecies="gliscor")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("It can't evolve anymore?")
            self.assertMessage(message).embed(0).descriptionEquals("For some reason, Gligar can't evolve anymore. Did you lose an evolution item?")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_with_turns(self, mockContext: MockContext):
        player = newPlayer()
        pumpkaboo = Pokemon.createNewCatch(species="pumpkaboo",
                                           level=25,
                                           trainerName="default",
                                           uid="pumpkaboo-id")
        pumpkaboo.turnsInParty = 3
        player.team.append(pumpkaboo)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="pumpkaboo-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Gourgeist: Evolves at level 25 after 3 turns on the trainer's team")
            self.assertMessage(message).content().contains("Would you like to evolve Pumpkaboo?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Gourgeist")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("pumpkaboo_id")
            self.assertMessage(message).component(0).customIdContains("gourgeist")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="pumpkaboo-id",
                                evospecies="gourgeist")
            
            expectedEvolveAction = EvolveAction(pkmnId="pumpkaboo-id",
                                                pkmnName="Pumpkaboo",
                                                newSpecies="gourgeist",
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
            self.assertCurrentPlayer(currentPlayer).pokemon("pumpkaboo-id").hasChangedOnly("species")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            gourgeist = cachedCurrentPlayer.getPokemon("pumpkaboo-id")
            self.assertEqual(gourgeist.species, "gourgeist")

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Pumpkaboo is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Pumpkaboo evolved into Gourgeist!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/gourgeist.png")

    @kn_test
    async def test_evolve_pokemon_not_enough_turns(self, mockContext: MockContext):
        player = newPlayer()
        pumpkaboo = Pokemon.createNewCatch(species="pumpkaboo",
                                           level=38,
                                           trainerName="default",
                                           uid="pumpkaboo-id")
        pumpkaboo.turnsInParty = 1
        player.team.append(pumpkaboo)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="pumpkaboo-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Pumpkaboo cannot evolve at this time.")
            self.assertMessage(message).content().contains("Pumpkaboo's evolutions:")
            self.assertMessage(message).content().contains("Gourgeist: Evolves at level 25 after 3 turns on the trainer's team")
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="pumpkaboo-id",
                                evospecies="gourgeist")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("It can't evolve anymore?")
            self.assertMessage(message).embed(0).descriptionEquals("For some reason, Pumpkaboo can't evolve anymore. Did you lose an evolution item?")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_with_tiles(self, mockContext: MockContext):
        player = newPlayer()
        rellor = Pokemon.createNewCatch(species="rellor",
                                        level=25,
                                        trainerName="default",
                                        uid="rellor-id")
        rellor.movementCount = 20
        player.team.append(rellor)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="rellor-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Rabsca: Evolves after traveling for 20 tiles")
            self.assertMessage(message).content().contains("Would you like to evolve Rellor?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Rabsca")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("rellor_id")
            self.assertMessage(message).component(0).customIdContains("rabsca")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="rellor-id",
                                evospecies="rabsca")
            
            expectedEvolveAction = EvolveAction(pkmnId="rellor-id",
                                                pkmnName="Rellor",
                                                newSpecies="rabsca",
                                                newMoves=["Revival Blessing"],
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
            self.assertCurrentPlayer(currentPlayer).pokemon("rellor-id").hasChangedOnly("species", "moves")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            rabsca = cachedCurrentPlayer.getPokemon("rellor-id")
            self.assertEqual(rabsca.species, "rabsca")
            newMoves = rellor.moves + ["Revival Blessing"]
            self.assertCountEqual(newMoves, rabsca.moves)

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Rellor is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Rellor evolved into Rabsca!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/rabsca.png")

    @kn_test
    async def test_evolve_pokemon_not_enough_tiles(self, mockContext: MockContext):
        player = newPlayer()
        rellor = Pokemon.createNewCatch(species="rellor",
                                        level=38,
                                        trainerName="default",
                                        uid="rellor-id")
        rellor.movementCount = 10
        player.team.append(rellor)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="rellor-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Rellor cannot evolve at this time.")
            self.assertMessage(message).content().contains("Rellor's evolutions:")
            self.assertMessage(message).content().contains("Rabsca: Evolves after traveling for 20 tiles")
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="rellor-id",
                                evospecies="rabsca")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("It can't evolve anymore?")
            self.assertMessage(message).embed(0).descriptionEquals("For some reason, Rellor can't evolve anymore. Did you lose an evolution item?")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_with_coins(self, mockContext: MockContext):
        player = newPlayer()
        gimmighoul = Pokemon.createNewCatch(species="gimmighoul",
                                            level=50,
                                            trainerName="default",
                                            uid="gimmighoul-id")
        player.team.append(gimmighoul)
        player.addItem(Item(name="gimmighoulcoin", quantity=999))

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="gimmighoul-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Gholdengo: Evolves at level 50 after collecting 999 Gimmighoul Coins")
            self.assertMessage(message).content().contains("Would you like to evolve Gimmighoul?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Gholdengo")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("gimmighoul_id")
            self.assertMessage(message).component(0).customIdContains("gholdengo")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="gimmighoul-id",
                                evospecies="gholdengo")
            
            expectedEvolveAction = EvolveAction(pkmnId="gimmighoul-id",
                                                pkmnName="Gimmighoul",
                                                newSpecies="gholdengo",
                                                item="gimmighoulcoin",
                                                itemQuantity=999,
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions", "Items")
            self.assertCurrentPlayer(currentPlayer).pokemon("gimmighoul-id").hasChangedOnly("species")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)
            self.assertEqual(cachedCurrentPlayer.items, [])

            gholdengo = cachedCurrentPlayer.getPokemon("gimmighoul-id")
            self.assertEqual(gholdengo.species, "gholdengo")

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Gimmighoul is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Gimmighoul evolved into Gholdengo!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/gholdengo.png")

    @kn_test
    async def test_evolve_pokemon_not_enough_coins(self, mockContext: MockContext):
        player = newPlayer()
        gimmighoul = Pokemon.createNewCatch(species="gimmighoul",
                                            level=50,
                                            trainerName="default",
                                            uid="gimmighoul-id")
        player.team.append(gimmighoul)
        player.addItem(Item(name="gimmighoulcoin", quantity=500))

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="gimmighoul-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Gimmighoul cannot evolve at this time.")
            self.assertMessage(message).content().contains("Gimmighoul's evolutions:")
            self.assertMessage(message).content().contains("Gholdengo: Evolves at level 50 after collecting 999 Gimmighoul Coins")
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="gimmighoul-id",
                                evospecies="gholdengo")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("It can't evolve anymore?")
            self.assertMessage(message).embed(0).descriptionEquals("For some reason, Gimmighoul can't evolve anymore. Did you lose an evolution item?")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_in_chamber(self, mockContext: MockContext):
        player = newPlayer()
        yamask = Pokemon.createNewCatch(species="yamask-galarian",
                                        level=50,
                                        trainerName="default",
                                        uid="yamask-id")
        player.team.append(yamask)
        player.currentTile = "10:17"
        player.inCave = True

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="yamask-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Runerigus: Evolves at level 24 in the Chamber of Emptiness")
            self.assertMessage(message).content().contains("Would you like to evolve Galarian Yamask?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Runerigus")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("yamask_id")
            self.assertMessage(message).component(0).customIdContains("runerigus")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="yamask-id",
                                evospecies="runerigus")
            
            expectedEvolveAction = EvolveAction(pkmnId="yamask-id",
                                                pkmnName="Galarian Yamask",
                                                newSpecies="runerigus",
                                                newMoves=["Shadow Claw"],
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
            self.assertCurrentPlayer(currentPlayer).pokemon("yamask-id").hasChangedOnly("species", "moves")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            runerigus = cachedCurrentPlayer.getPokemon("yamask-id")
            self.assertEqual(runerigus.species, "runerigus")
            newMoves = yamask.moves + ["Shadow Claw"]
            self.assertEqual(runerigus.moves, newMoves)

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Galarian Yamask is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Galarian Yamask evolved into Runerigus!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/runerigus.png")

    @kn_test
    async def test_evolve_pokemon_not_in_chamber(self, mockContext: MockContext):
        player = newPlayer()
        yamask = Pokemon.createNewCatch(species="yamask-galarian",
                                            level=50,
                                            trainerName="default",
                                            uid="yamask-id")
        player.team.append(yamask)
        player.currentTile = "6:12"

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="yamask-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Galarian Yamask cannot evolve at this time.")
            self.assertMessage(message).content().contains("Galarian Yamask's evolutions:")
            self.assertMessage(message).content().contains("Runerigus: Evolves at level 24 in the Chamber of Emptiness")
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="yamask-id",
                                evospecies="runerigus")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("It can't evolve anymore?")
            self.assertMessage(message).embed(0).descriptionEquals("For some reason, Galarian Yamask can't evolve anymore. Did you lose an evolution item?")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_with_bryonys_challenge(self, mockContext: MockContext):
        player = newPlayer()
        bisharp = Pokemon.createNewCatch(species="bisharp",
                                            level=50,
                                            trainerName="default",
                                            uid="bisharp-id")
        bisharp.passedBryony = True
        player.team.append(bisharp)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="bisharp-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Kingambit: Evolves at level 50 after passing Bryony's Challenge")
            self.assertMessage(message).content().contains("Would you like to evolve Bisharp?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Kingambit")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("bisharp_id")
            self.assertMessage(message).component(0).customIdContains("kingambit")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="bisharp-id",
                                evospecies="kingambit")
            
            expectedEvolveAction = EvolveAction(pkmnId="bisharp-id",
                                                pkmnName="Bisharp",
                                                newSpecies="kingambit",
                                                newMoves=["Kowtow Cleave"],
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
            self.assertCurrentPlayer(currentPlayer).pokemon("bisharp-id").hasChangedOnly("species", "moves")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            kingambit = cachedCurrentPlayer.getPokemon("bisharp-id")
            self.assertEqual(kingambit.species, "kingambit")
            newMoves = bisharp.moves + ["Kowtow Cleave"]
            self.assertCountEqual(kingambit.moves, newMoves)

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Bisharp is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Bisharp evolved into Kingambit!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/kingambit.png")

    @kn_test
    async def test_evolve_pokemon_not_passed_challenge(self, mockContext: MockContext):
        player = newPlayer()
        bisharp = Pokemon.createNewCatch(species="bisharp",
                                            level=50,
                                            trainerName="default",
                                            uid="bisharp-id")
        player.team.append(bisharp)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="bisharp-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Bisharp cannot evolve at this time.")
            self.assertMessage(message).content().contains("Bisharp's evolutions:")
            self.assertMessage(message).content().contains("Kingambit: Evolves at level 50 after passing Bryony's Challenge")
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="bisharp-id",
                                evospecies="kingambit")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("It can't evolve anymore?")
            self.assertMessage(message).embed(0).descriptionEquals("For some reason, Bisharp can't evolve anymore. Did you lose an evolution item?")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_with_dragon_cheer(self, mockContext: MockContext):
        player = newPlayer()
        dipplin = Pokemon.createNewCatch(species="dipplin",
                                            level=40,
                                            trainerName="default",
                                            uid="dipplin-id")
        dipplin.moves.append("Dragon Cheer")
        player.team.append(dipplin)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="dipplin-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Hydrapple: Evolves at level 40 after learning Dragon Cheer")
            self.assertMessage(message).content().contains("Would you like to evolve Dipplin?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Hydrapple")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("dipplin_id")
            self.assertMessage(message).component(0).customIdContains("hydrapple")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="dipplin-id",
                                evospecies="hydrapple")
            
            expectedEvolveAction = EvolveAction(pkmnId="dipplin-id",
                                                pkmnName="Dipplin",
                                                newSpecies="hydrapple",
                                                newMoves=["Fickle Beam"],
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
            self.assertCurrentPlayer(currentPlayer).pokemon("dipplin-id").hasChangedOnly("species", "moves")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            hydrapple = cachedCurrentPlayer.getPokemon("dipplin-id")
            self.assertEqual(hydrapple.species, "hydrapple")
            newMoves = dipplin.moves + ["Fickle Beam"]
            self.assertCountEqual(hydrapple.moves, newMoves)

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Dipplin is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Dipplin evolved into Hydrapple!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/hydrapple.png")

    @kn_test
    async def test_evolve_pokemon_not_learned_dragon_cheer(self, mockContext: MockContext):
        player = newPlayer()
        dipplin = Pokemon.createNewCatch(species="dipplin",
                                            level=40,
                                            trainerName="default",
                                            uid="dipplin-id")
        player.team.append(dipplin)

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Fails on initial function"):
            await evolve(ctx=mockContext, pokemon="dipplin-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Dipplin cannot evolve at this time.")
            self.assertMessage(message).content().contains("Dipplin's evolutions:")
            self.assertMessage(message).content().contains("Hydrapple: Evolves at level 40 after learning Dragon Cheer")
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Fails on callback function"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="dipplin-id",
                                evospecies="hydrapple")
            
            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("It can't evolve anymore?")
            self.assertMessage(message).embed(0).descriptionEquals("For some reason, Dipplin can't evolve anymore. Did you lose an evolution item?")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)

    @kn_test
    async def test_evolve_with_specialization_bonus(self, mockContext: MockContext):
        player = newPlayer()
        player.currentTile = "6:12"
        # Test with five normal types. Dunsparce is at level 30, and
        # evolves at level 32. The two-level bonus from specialization
        # should push it over the line.
        dunsparce = Pokemon.createNewCatch(species="dunsparce",
                                           level=29,
                                           trainerName="default",
                                           uid="dunsparce-id")
        player.team.append(dunsparce)
        player.team.append(Pokemon.createNewCatch(species="buneary",
                                                  level=10,
                                                  trainerName="default",
                                                  uid="buneary-id"))
        player.team.append(Pokemon.createNewCatch(species="zangoose",
                                                  level=10,
                                                  trainerName="default",
                                                  uid="zangoose-id"))
        player.team.append(Pokemon.createNewCatch(species="munchlax",
                                                  level=10,
                                                  trainerName="default",
                                                  uid="munchlax-id"))
        player.team.append(Pokemon.createNewCatch(species="spearow",
                                                  level=10,
                                                  trainerName="default",
                                                  uid="spearow-id"))
        # End the turn, to process the specialization.
        player = player.getTurnEndPlayer()

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="dunsparce-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Dudunsparce: Evolves at level 32")
            self.assertMessage(message).content().contains("Would you like to evolve Dunsparce?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Dudunsparce")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("dunsparce_id")
            self.assertMessage(message).component(0).customIdContains("dudunsparce")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="dunsparce-id",
                                evospecies="dudunsparce")
            
            expectedEvolveAction = EvolveAction(pkmnId="dunsparce-id",
                                                pkmnName="Dunsparce",
                                                newSpecies="dudunsparce",
                                                turn=2)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
            self.assertCurrentPlayer(currentPlayer).pokemon("dunsparce-id").hasChangedOnly("species")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            hydrapple = cachedCurrentPlayer.getPokemon("dunsparce-id")
            self.assertEqual(hydrapple.species, "dudunsparce")

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()
            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Dunsparce is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Dunsparce evolved into Dudunsparce!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/dudunsparce.png")

    @kn_test
    async def test_evolve_nincada_shedinja(self, mockContext: MockContext):
        player = newPlayer()
        nincada = Pokemon.createNewCatch(species="nincada",
                                            level=20,
                                            trainerName="default",
                                            uid="nincada-id")
        player.team.append(nincada)
        player.addItem(Item(name="pokeball", quantity=1))

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="nincada-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Ninjask: Evolves at level 20")
            self.assertMessage(message).content().contains("Shedinja will be placed in an open party slot and use one Poké Ball from your inventory.")
            self.assertMessage(message).content().contains("Would you like to evolve Nincada?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Ninjask")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("nincada_id")
            self.assertMessage(message).component(0).customIdContains("ninjask")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="nincada-id",
                                evospecies="ninjask")
            
            expectedEvolveAction = EvolveAction(pkmnId="nincada-id",
                                                pkmnName="Nincada",
                                                newSpecies="ninjask",
                                                newMoves=["Double Team", "Fury Cutter", "Screech"],
                                                shedinjaId="uuid-0",
                                                item="pokeball",
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions", "Items")
            self.assertCurrentPlayer(currentPlayer).pokemon("nincada-id").hasChangedOnly("species", "moves", "pendingMoves")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)
            self.assertEqual(len(cachedCurrentPlayer.items), 0)

            self.assertEqual(len(cachedCurrentPlayer.team), 2)
            ninjask = cachedCurrentPlayer.getPokemon("nincada-id")
            self.assertEqual(ninjask.species, "ninjask")
            newMoves = nincada.moves + ["Double Team", "Fury Cutter", "Screech"]
            self.assertCountEqual(ninjask.moves, newMoves)
            newPendingMoves = nincada.pendingMoves + [
                PendingMove(move_name="Dig", starting_timer=3),
                PendingMove(move_name="Metal Claw", starting_timer=3)
            ]
            self.assertObjectListsEqual(ninjask.pendingMoves, newPendingMoves)

            shedinja = cachedCurrentPlayer.getPokemon("uuid-0")
            self.assertEqual(shedinja.species, "shedinja")
            self.assertEqual(shedinja.level, 20)

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()

            self.assertMessage(message).hasTotalEmbeds(2)
            self.assertMessage(message).embed(0).titleEquals("What? Nincada is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Nincada evolved into Ninjask!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/ninjask.png")
            self.assertMessage(message).embed(1).titleEquals("Wait, there's more!")
            self.assertMessage(message).embed(1).descriptionContains("A Shedinja has appeared in your party! Two Pokemon from one evolution? What luck!")
            self.assertMessage(message).embed(1).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(1).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/shedinja.png")

    @kn_test
    async def test_evolve_nincada_shedinja_no_space(self, mockContext: MockContext):
        player = newPlayer()
        nincada = Pokemon.createNewCatch(species="nincada",
                                            level=20,
                                            trainerName="default",
                                            uid="nincada-id")
        player.team.append(nincada)
        nincada2 = Pokemon.createNewCatch(species="nincada",
                                            level=20,
                                            trainerName="default",
                                            uid="nincada2-id")
        player.team.append(nincada2)
        nincada3 = Pokemon.createNewCatch(species="nincada",
                                            level=20,
                                            trainerName="default",
                                            uid="nincada3-id")
        player.team.append(nincada3)
        nincada4 = Pokemon.createNewCatch(species="nincada",
                                            level=20,
                                            trainerName="default",
                                            uid="nincada4-id")
        player.team.append(nincada4)
        nincada5 = Pokemon.createNewCatch(species="nincada",
                                            level=20,
                                            trainerName="default",
                                            uid="nincada5-id")
        player.team.append(nincada5)
        nincada6 = Pokemon.createNewCatch(species="nincada",
                                            level=20,
                                            trainerName="default",
                                            uid="nincada6-id")
        player.team.append(nincada6)
        player.addItem(Item(name="pokeball", quantity=1))

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="nincada-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Ninjask: Evolves at level 20")
            self.assertMessage(message).content().contains("You will not receive a Shedinja from this evolution, as you are missing either a spare Poké Ball or an open spot on your team. Note that a Great Ball or Ultra Ball will not work.")
            self.assertMessage(message).content().contains("Would you like to evolve Nincada?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Ninjask")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("nincada_id")
            self.assertMessage(message).component(0).customIdContains("ninjask")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="nincada-id",
                                evospecies="ninjask")
            
            expectedEvolveAction = EvolveAction(pkmnId="nincada-id",
                                                pkmnName="Nincada",
                                                newSpecies="ninjask",
                                                newMoves=["Double Team", "Fury Cutter", "Screech"],
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
            self.assertCurrentPlayer(currentPlayer).pokemon("nincada-id").hasChangedOnly("species", "moves")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertEqual(len(cachedCurrentPlayer.team), 6)
            self.assertCurrentPlayer(cachedCurrentPlayer).doesNot().hasSpecies("shedinja").onTeam()

            ninjask = cachedCurrentPlayer.getPokemon("nincada-id")
            self.assertEqual(ninjask.species, "ninjask")
            newMoves = nincada.moves + ["Double Team", "Fury Cutter", "Screech"]
            self.assertCountEqual(ninjask.moves, newMoves)

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()

            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Nincada is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Nincada evolved into Ninjask!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/ninjask.png")

    @kn_test
    async def test_evolve_nincada_shedinja_no_pokeball(self, mockContext: MockContext):
        player = newPlayer()
        nincada = Pokemon.createNewCatch(species="nincada",
                                            level=20,
                                            trainerName="default",
                                            uid="nincada-id")
        player.team.append(nincada)
        player.addItem(Item(name="greatball", quantity=1))

        setPlayer(player)
        currentPlayer = player.getCurrentPlayer(regenerate=True)

        with self.subTest("Initial request passes"):
            await evolve(ctx=mockContext, pokemon="nincada-id")

            self.assertBasicPlayer(player).hasNotChanged()
            self.assertCurrentPlayer(currentPlayer).hasNotChanged()

            self.assertContext(mockContext).sentTotalMessages(1)
            message = mockContext.getMessage(0)

            self.assertMessage(message).content().contains("Ninjask: Evolves at level 20")
            self.assertMessage(message).content().contains("You will not receive a Shedinja from this evolution, as you are missing either a spare Poké Ball or an open spot on your team. Note that a Great Ball or Ultra Ball will not work.")
            self.assertMessage(message).content().contains("Would you like to evolve Nincada?")

            self.assertMessage(message).hasTotalComponents(2)
            self.assertMessage(message).component(0).labelEquals("Evolve into Ninjask")
            self.assertMessage(message).component(0).customIdContains("evolvepokemon")
            self.assertMessage(message).component(0).customIdContains("nincada_id")
            self.assertMessage(message).component(0).customIdContains("ninjask")
            self.assertMessage(message).component(1).labelEquals("Cancel")
            self.assertMessage(message).component(1).customIdEquals("evolvepokemoncancel")

            self.assertMessage(message).doesNot().hasEmbeds()

        with self.subTest("Evolution succeeds"):
            await evolve_callback(ctx=mockContext,
                                pkmnid="nincada-id",
                                evospecies="ninjask")
            
            expectedEvolveAction = EvolveAction(pkmnId="nincada-id",
                                                pkmnName="Nincada",
                                                newSpecies="ninjask",
                                                newMoves=["Double Team", "Fury Cutter", "Screech"],
                                                turn=1)

            self.assertBasicPlayer(player).hasChangedOnly("QueuedActions")
            cachedBasicPlayer = getCachedBasicPlayer()
            self.assertEqual(len(cachedBasicPlayer.queuedActions), 1)
            playerAction = cachedBasicPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertCurrentPlayer(currentPlayer).hasChangedOnly("Team", "QueuedActions")
            self.assertCurrentPlayer(currentPlayer).pokemon("nincada-id").hasChangedOnly("species", "moves")
            cachedCurrentPlayer = getCachedCurrentPlayer()
            self.assertEqual(len(cachedCurrentPlayer.queuedActions), 1)
            playerAction = cachedCurrentPlayer.queuedActions[0]
            self.assertObjectsEqual(playerAction, expectedEvolveAction)

            self.assertEqual(len(cachedCurrentPlayer.team), 1)
            ninjask = cachedCurrentPlayer.getPokemon("nincada-id")
            self.assertEqual(ninjask.species, "ninjask")
            newMoves = nincada.moves + ["Double Team", "Fury Cutter", "Screech"]
            self.assertCountEqual(ninjask.moves, newMoves)

            self.assertContext(mockContext).sentTotalMessages(2)
            message = mockContext.getMessage(1)

            self.assertMessage(message).doesNot().hasContent()
            self.assertMessage(message).doesNot().hasComponents()

            self.assertMessage(message).hasTotalEmbeds(1)
            self.assertMessage(message).embed(0).titleEquals("What? Nincada is evolving!")
            self.assertMessage(message).embed(0).descriptionContains("Congratulations! Your Nincada evolved into Ninjask!")
            self.assertMessage(message).embed(0).colorEquals(CardType.Trainer)
            self.assertMessage(message).embed(0).thumbnailUrlEquals("https://img.pokemondb.net/sprites/home/normal/1x/ninjask.png")
