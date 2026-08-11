from enum import auto, IntEnum

from interactions import BaseComponent, Embed, InputText, Modal, TextStyles

from testing.utils.discord_mocks import MockContext, MockMessage
from testing.utils.player import getCachedBasicPlayer, getCachedCurrentPlayer

from coreclasses.Player import Player, PokemonNotFoundException
from coreclasses.Pokemon import Pokemon

##################
# Player Asserts #
##################

class CacheComparison(IntEnum):
    Unspecified = 0
    BasicPlayer = auto()
    CurrentPlayer = auto()

def _getChangedFields(dict1: dict, dict2: dict) -> list[str]:
    # Compare every field and note which ones are different between
    # the two player objects.
    allKeys = set[str]()
    for key in dict1:
        allKeys.add(key)
    for key in dict2:
        allKeys.add(key)
    changedKeys = []
    for key in allKeys:
        if key in dict1 and key not in dict2:
            changedKeys.append(key)
        elif key not in dict1 and key in dict2:
            changedKeys.append(key)
        elif key in dict1 and key in dict2:
            if dict1[key] != dict2[key]:
                changedKeys.append(key)
    return changedKeys

def _getChangedPokemonFields(pokemon1: Pokemon, pokemon2: Pokemon) -> list[str]:
    pokemon1Json = pokemon1.toJson() if pokemon1 else {}
    pokemon2Json = pokemon2.toJson() if pokemon2 else {}
    return _getChangedFields(pokemon1Json, pokemon2Json)

def _getChangedPlayerFields(player1: Player, player2: Player) -> list[str]:
    player1Json = player1.toJson() if player1 else {}
    player2Json = player2.toJson() if player2 else {}
    return _getChangedFields(player1Json, player2Json)

class _PlayerPokemonAsserts:
    """Player/Pokemon assertion object. Do not invoke this class directly."""
    def __init__(self,
                 player: Player,
                 id: str = "",
                 species: str = "",
                 pokemon: Pokemon = None,
                 assertPresence: bool = True,
                 cacheComparison: CacheComparison = CacheComparison.Unspecified):
        self.player = player
        self.species = species
        self.pokemon = pokemon
        if id:
            try:
                self.pokemon = player.getPokemon(id)
            except PokemonNotFoundException:
                raise AssertionError(f"Player does not have Pokemon with ID {id}.")
        self.assertPresence = assertPresence
        self.cacheComparison = cacheComparison

    def hasNotChanged(self):
        """Assert that every single field of the Pokemon object has not
        changed.
        
        This assertion compares the provided Pokemon object to whatever is
        on the team of the player in the cache. Must be used with
        assertBasicPlayer() or assertCurrentPlayer().
        """
        if self.cacheComparison == CacheComparison.Unspecified:
            raise AssertionError("hasNotChanged() must only be used with "
                                 "assertBasicPlayer() or assertCurrentPlayer().")
        playerType = ("basic"
                      if self.cacheComparison == CacheComparison.BasicPlayer
                      else "current")
        getCachedPlayer = (getCachedBasicPlayer
                           if self.cacheComparison == CacheComparison.BasicPlayer
                           else getCachedCurrentPlayer)
        cachedPlayer = getCachedPlayer(userid=self.player.discordId)
        try:
            cachedPokemon = cachedPlayer.getPokemon(self.pokemon.id)
        except PokemonNotFoundException:
            raise AssertionError(f"Pokemon with ID {self.pokemon.id} not found on cached {playerType} player.")
        changedFields = _getChangedPokemonFields(self.pokemon, cachedPokemon)
        if changedFields:
            allChangedFields = ", ".join(changedFields)
            raise AssertionError(f"The following fields were changed on the {playerType} player's Pokemon: "
                                 f"{allChangedFields}")

    def hasChangedOnly(self, *expectedChangeJsonFields: str):
        """Assert that the only fields that have changed on the Pokemon
        object are the specified ones (provided as the names of the JSON
        fields).
        
        This assertion compares the provided Pokemon object to whatever is
        on the team of the player in the cache. Must be used with
        assertBasicPlayer() or assertCurrentPlayer().
        """
        if self.cacheComparison == CacheComparison.Unspecified:
            raise AssertionError("hasNotChanged() must only be used with "
                                 "assertBasicPlayer() or assertCurrentPlayer().")
        playerType = ("basic"
                      if self.cacheComparison == CacheComparison.BasicPlayer
                      else "current")
        getCachedPlayer = (getCachedBasicPlayer
                           if self.cacheComparison == CacheComparison.BasicPlayer
                           else getCachedCurrentPlayer)
        cachedPlayer = getCachedPlayer(userid=self.player.discordId)
        try:
            cachedPokemon = cachedPlayer.getPokemon(self.pokemon.id)
        except PokemonNotFoundException:
            raise AssertionError(f"Pokemon with ID {self.pokemon.id} not found on cached {playerType} player.")
        changedFields = _getChangedPokemonFields(self.pokemon, cachedPokemon)

        expectedAbsentChanges = []
        unexpectedPresentChanges = []
        for expectedChange in expectedChangeJsonFields:
            if expectedChange not in changedFields:
                expectedAbsentChanges.append(expectedChange)
        for change in changedFields:
            if change not in expectedChangeJsonFields:
                unexpectedPresentChanges.append(change)

        expectedAbsent = ", ".join(expectedAbsentChanges)
        unexpectedPresent = ", ".join(unexpectedPresentChanges)

        errMsg = ""
        if expectedAbsent:
            errMsg += (f"These fields should have changed, but did not: "
                       f"{expectedAbsent}\n")
        if unexpectedPresent:
            errMsg += (f"These fields should not have changed, but did: "
                       f"{unexpectedPresent}\n")
        if errMsg:
            raise AssertionError(errMsg)

    def onTeam(self):
        pokemonOnTeam = False
        pokemonId = ""
        if self.species:
            pokemonOnTeam = any([p for p in self.player.team if p.species == self.species])
            pokemonId = self.species
        elif self.pokemon:
            pokemonOnTeam = self.pokemon in self.player.team
            pokemonId = self.pokemon.id
        
        if self.assertPresence and not pokemonOnTeam:
            raise AssertionError(f"Pokemon {pokemonId} not on player team.")
        if not self.assertPresence and pokemonOnTeam:
            raise AssertionError(f"Pokemon {pokemonId} on player team.")
        
    def inBox(self):
        pokemonInBox = False
        pokemonId = ""
        if self.species:
            pokemonInBox = any([p for p in self.player.box if p.species == self.species])
            pokemonId = self.species
        elif self.pokemon:
            pokemonInBox = self.pokemon in self.player.box
            pokemonId = self.pokemon.id
        
        if self.assertPresence and not pokemonInBox:
            raise AssertionError(f"Pokemon {pokemonId} not in player box.")
        if not self.assertPresence and pokemonInBox:
            raise AssertionError(f"Pokemon {pokemonId} in player box.")

    def pendingFromBox(self):
        pokemonPending = False
        pokemonId = ""
        if self.species:
            pokemonPending = any([p for p in self.player.pendingFromBox if p.species == self.species])
            pokemonId = self.species
        elif self.pokemon:
            pokemonPending = self.pokemon in self.player.pendingFromBox
            pokemonId = self.pokemon.id
        
        if self.assertPresence and not pokemonPending:
            raise AssertionError(f"Pokemon {pokemonId} not pending in player box.")
        if not self.assertPresence and pokemonPending:
            raise AssertionError(f"Pokemon {pokemonId} pending in player box.")

class _PlayerAsserts:
    """Player assertion object. Do not invoke this class directly."""
    def __init__(self,
                 player: Player,
                 cacheComparison: CacheComparison = CacheComparison.Unspecified):
        self.player = player
        self.assertPresence = True
        self.cacheComparison = cacheComparison

    def hasNotChanged(self):
        """Assert that every single field of the Player object has not
        changed.
        
        This assertion compares the provided Player object to whatever is
        in the cache. Must be used with assertBasicPlayer() or
        assertCurrentPlayer().
        """
        if self.cacheComparison == CacheComparison.Unspecified:
            raise AssertionError("hasNotChanged() must only be used with "
                                 "assertBasicPlayer() or assertCurrentPlayer().")
        getCachedPlayer = (getCachedBasicPlayer
                           if self.cacheComparison == CacheComparison.BasicPlayer
                           else getCachedCurrentPlayer)
        cachedPlayer = getCachedPlayer(userid=self.player.discordId)
        changedFields = _getChangedPlayerFields(self.player, cachedPlayer)
        if changedFields:
            playerType = ("basic"
                          if self.cacheComparison == CacheComparison.BasicPlayer
                          else "current")
            allChangedFields = ", ".join(changedFields)
            raise AssertionError(f"The following fields were changed on the {playerType} player: "
                                 f"{allChangedFields}")

    def hasChangedOnly(self, *expectedChangeJsonFields: str):
        """Assert that the only fields that have changed on the Player
        object are the specified ones (provided as the names of the JSON
        fields).
        
        This assertion compares the provided Player object to whatever is
        in the cache. Must be used with assertBasicPlayer() or
        assertCurrentPlayer().
        """
        if self.cacheComparison == CacheComparison.Unspecified:
            raise AssertionError("hasChangedOnly() must only be used with "
                                 "assertBasicPlayer() or assertCurrentPlayer().")
        getCachedPlayer = (getCachedBasicPlayer
                           if self.cacheComparison == CacheComparison.BasicPlayer
                           else getCachedCurrentPlayer)
        cachedPlayer = getCachedPlayer(userid=self.player.discordId)
        changedFields = _getChangedPlayerFields(self.player, cachedPlayer)

        expectedAbsentChanges = []
        unexpectedPresentChanges = []
        for expectedChange in expectedChangeJsonFields:
            if expectedChange not in changedFields:
                expectedAbsentChanges.append(expectedChange)
        for change in changedFields:
            if change not in expectedChangeJsonFields:
                unexpectedPresentChanges.append(change)

        expectedAbsent = ", ".join(expectedAbsentChanges)
        unexpectedPresent = ", ".join(unexpectedPresentChanges)

        errMsg = ""
        if expectedAbsent:
            errMsg += (f"These fields should have changed, but did not: "
                       f"{expectedAbsent}\n")
        if unexpectedPresent:
            errMsg += (f"These fields should not have changed, but did: "
                       f"{unexpectedPresent}\n")
        if errMsg:
            raise AssertionError(errMsg)


    def doesNot(self) -> '_PlayerAsserts':
        self.assertPresence = False
        return self
    
    def pokemon(self, id: str) -> _PlayerPokemonAsserts:
        try:
            specifiedPokemon = self.player.getPokemon(id)
        except PokemonNotFoundException:
            raise AssertionError(f"Player does not have Pokemon with ID {id}.")
        return _PlayerPokemonAsserts(player=self.player,
                                     pokemon=specifiedPokemon,
                                     cacheComparison=self.cacheComparison)

    def hasPokemon(self, pokemon: Pokemon) -> _PlayerPokemonAsserts:
        return _PlayerPokemonAsserts(player=self.player,
                                     pokemon=pokemon,
                                     assertPresence=self.assertPresence)
    
    def hasSpecies(self, species: str) -> _PlayerPokemonAsserts:
        return _PlayerPokemonAsserts(player=self.player,
                                     species=species,
                                     assertPresence=self.assertPresence)
    
    def hasPokemonWithId(self, id: str) -> _PlayerPokemonAsserts:
        return _PlayerPokemonAsserts(player=self.player,
                                     id=id,
                                     assertPresence=self.assertPresence)

###################
# Message Asserts #
###################

class _MessageContentAsserts:
    """Context message content assertion object. Do not invoke this class
    directly.
    """
    def __init__(self, content: str):
        self.content = content

    def equals(self, expectedContent: str):
        if self.content != expectedContent:
            raise AssertionError(f"Expected content to be '{expectedContent}', "
                                 f"but was '{self.content}'.")

    def contains(self, substring: str):
        if substring not in self.content:
            raise AssertionError(f"Expected content to contain '{substring}', "
                                 f"but content was '{self.content}'.")

class _MessageComponentAsserts:
    """Context message component assertion object. Do not invoke this class
    directly.
    """
    def __init__(self, component: BaseComponent):
        self.component = component

    def labelEquals(self, expectedLabel: str):
        if not self.component.label:
            raise AssertionError("Component has no label.")
        if self.component.label != expectedLabel:
            raise AssertionError(f"Expected component label to be '{expectedLabel}', "
                                 f"but label was '{self.component.label}'.")
        
    def labelContains(self, substring: str):
        if not self.component.label:
            raise AssertionError("Component has no label.")
        if substring not in self.component.label:
            raise AssertionError(f"Expected component label to contain '{substring}', "
                                 f"but label was '{self.component.label}'.")
        
    def customIdEquals(self, expectedId: str):
        if not self.component.custom_id:
            raise AssertionError("Component has no custom ID.")
        if self.component.custom_id != expectedId:
            raise AssertionError(f"Expected component custom ID to be '{expectedId}', "
                                 f"but custom ID was '{self.component.custom_id}'.")
        
    def customIdContains(self, substring: str):
        if not self.component.custom_id:
            raise AssertionError("Component has no custom ID.")
        if substring not in self.component.custom_id:
            raise AssertionError(f"Expected component custom ID to contain '{substring}', "
                                 f"but custom ID was '{self.component.custom_id}'.")

class _MessageEmbedAsserts:
    """Context message embed assertion object. Do not invoke this class
    directly.
    """
    def __init__(self, embed: Embed):
        self.embed = embed

    def titleEquals(self, expectedTitle):
        if self.embed.title != expectedTitle:
            raise AssertionError(f"Expected embed title to be '{expectedTitle}', "
                                 f"but title was '{self.embed.title}'.")
        
    def titleContains(self, substring):
        if substring not in self.embed.title:
            raise AssertionError(f"Expected embed title to contain '{substring}', "
                                 f"but title was '{self.embed.title}'.")
        
    def descriptionEquals(self, expectedDesc):
        if self.embed.description != expectedDesc:
            raise AssertionError(f"Expected embed description to be '{expectedDesc}', "
                                 f"but description was '{self.embed.description}'.")
        
    def descriptionContains(self, substring):
        if substring not in self.embed.description:
            raise AssertionError(f"Expected embed description to contain '{substring}', "
                                 f"but description was '{self.embed.description}'.")
        
    def colorEquals(self, expectedColor):
        if self.embed.color != expectedColor:
            raise AssertionError(f"Expected embed color to be '{expectedColor}', "
                                 f"but color was '{self.embed.color}'.")
        
    def thumbnailUrlEquals(self, expectedThumbnailUrl):
        if self.embed.thumbnail.url != expectedThumbnailUrl:
            raise AssertionError(f"Expected embed thumbnail URL to be '{expectedThumbnailUrl}', "
                                 f"but thumbnail was '{self.embed.thumbnail.url}'.")

class _MessageAsserts:
    """Context message assertion object. Do not invoke this class directly."""
    def __init__(self, message: MockMessage):
        self.message = message
        self.assertPresence = True

    def doesNot(self) -> '_MessageAsserts':
        self.assertPresence = False
        return self

    def hasContent(self):
        if self.assertPresence and not self.message.content:
            raise AssertionError("Message does not have content.")
        elif not self.assertPresence and self.message.content:
            raise AssertionError("Message has content.")

    def content(self):
        if not self.message.content:
            raise AssertionError("Message has no content.")
        return _MessageContentAsserts(self.message.content)
    
    def hasComponents(self):
        if self.assertPresence and not self.message.components:
            raise AssertionError("Message does not have components.")
        elif not self.assertPresence and self.message.components:
            raise AssertionError("Message has components.")

    def hasTotalComponents(self, quantity: int):
        totalComponents = len(self.message.components)
        if totalComponents != quantity:
            raise AssertionError(f"Expected {quantity} components, "
                                 f"but found {totalComponents}.")

    def component(self, componentIdx: int) -> _MessageComponentAsserts:
        if not self.message.components:
            raise AssertionError("Message has no components.")
        try:
            return _MessageComponentAsserts(self.message.components[componentIdx])
        except IndexError:
            raise AssertionError(f"Requested component {componentIdx}, ",
                                 f"but found only {len(self.message.components)} components.")
    
    def hasEmbeds(self):
        if self.assertPresence and not self.message.embeds:
            raise AssertionError("Message does not have embeds.")
        elif not self.assertPresence and self.message.embeds:
            raise AssertionError("Message has embeds.")
        
    def hasTotalEmbeds(self, quantity: int):
        totalEmbeds = len(self.message.embeds)
        if totalEmbeds != quantity:
            raise AssertionError(f"Expected {quantity} embeds, "
                                 f"but found {totalEmbeds}.")

    def embed(self, embedIdx: int) -> _MessageEmbedAsserts:
        if not self.message.embeds:
            raise AssertionError("Message has no embeds.")
        try:
            return _MessageEmbedAsserts(self.message.embeds[embedIdx])
        except IndexError:
            raise AssertionError(f"Requested embed {embedIdx}, "
                                 f"but found only {len(self.message.embeds)} embeds.")

###################
# Modal Asserts #
###################

class _ModalInputTextAsserts:
    def __init__(self, inputText: InputText):
        self.inputText = inputText

    def labelEquals(self, expectedlabel: str):
        if not self.inputText.label:
            raise AssertionError("Input text has no label.")
        if self.inputText.label != expectedlabel:
            raise AssertionError(f"Expected input text label to be '{expectedlabel}', "
                                 f"but label was '{self.inputText.label}'.")
        
    def labelContains(self, substring: str):
        if not self.inputText.label:
            raise AssertionError("Input text has no label.")
        if substring not in self.inputText.label:
            raise AssertionError(f"Expected input text label to contain '{substring}', "
                                 f"but label was '{self.inputText.label}'.")
        
    def styleEquals(self, style: TextStyles):
        if self.inputText.style != style:
            raise AssertionError(f"Expected input text to have style {style.name}, "
                                 f"but style was {self.inputText.style.name}.")
    
    def customIdEquals(self, expectedId: str):
        if not self.inputText.custom_id:
            raise AssertionError("Input text has no custom ID.")
        if self.inputText.custom_id != expectedId:
            raise AssertionError(f"Expected input text custom ID to be '{expectedId}', "
                                 f"but custom ID was '{self.inputText.custom_id}'.")
        
    def customIdContains(self, substring: str):
        if not self.inputText.custom_id:
            raise AssertionError("Input text has no custom ID.")
        if substring not in self.inputText.custom_id:
            raise AssertionError(f"Expected input text custom ID to contain '{substring}', "
                                 f"but custom ID was '{self.inputText.custom_id}'.")
        
    def placeholderEquals(self, expectedPlaceholder: str):
        if not self.inputText.placeholder:
            raise AssertionError("Input text has no placeholder.")
        if self.inputText.placeholder != expectedPlaceholder:
            raise AssertionError(f"Expected input text placeholder to be '{expectedPlaceholder}', "
                                 f"but placeholder was '{self.inputText.placeholder}'.")
        
    def placeholderContains(self, substring: str):
        if not self.inputText.placeholder:
            raise AssertionError("Input text has no placeholder.")
        if substring not in self.inputText.placeholder:
            raise AssertionError(f"Expected input text placeholder to contain '{substring}', "
                                 f"but placeholder was '{self.inputText.placeholder}'.")

class _ModalAsserts:
    """Context modal assertion object. Do not invoke this class directly."""
    def __init__(self, modal: Modal):
        self.modal = modal
        
    def titleEquals(self, expectedTitle):
        if self.modal.title != expectedTitle:
            raise AssertionError(f"Expected modal title to be '{expectedTitle}', "
                                 f"but title was '{self.modal.title}'.")
        
    def titleContains(self, substring):
        if substring not in self.modal.title:
            raise AssertionError(f"Expected modal title to contain '{substring}', "
                                 f"but title was '{self.modal.title}'.")
        
    def customIdEquals(self, expectedId: str):
        if not self.modal.custom_id:
            raise AssertionError("Modal has no custom ID.")
        if self.modal.custom_id != expectedId:
            raise AssertionError(f"Expected modal custom ID to be '{expectedId}', "
                                 f"but custom ID was '{self.modal.custom_id}'.")
        
    def customIdContains(self, substring: str):
        if not self.modal.custom_id:
            raise AssertionError("Modal has no custom ID.")
        if substring not in self.modal.custom_id:
            raise AssertionError(f"Expected modal custom ID to contain '{substring}', "
                                 f"but custom ID was '{self.modal.custom_id}'.")
        
    def hasTotalInputTexts(self, quantity: int):
        totalComponents = len(self.modal.components)
        if totalComponents != quantity:
            raise AssertionError(f"Expected {quantity} input texts, "
                                 f"but found {totalComponents}.")
        
    def inputText(self, inputIdx: int):
        if not self.modal.components:
            raise AssertionError("Modal has no input texts.")
        try:
            return _ModalInputTextAsserts(self.modal.components[inputIdx])
        except IndexError:
            raise AssertionError(f"Requested input text {inputIdx}, "
                                 f"but found only {len(self.modal.components)} input texts.")
    
    # components
    # title
    # custom_id

###################
# Context Asserts #
###################

class _ContextAsserts:
    """Context assertion object. Do not invoke this class directly."""
    def __init__(self, ctx: MockContext):
        self.ctx = ctx

    def sentTotalMessages(self, expectedMessages: int):
        numSentMessages = len(self.ctx.sentMessages)
        if numSentMessages != expectedMessages:
            raise AssertionError(f"Expected {expectedMessages} to be sent, "
                                 f"but {numSentMessages} were sent.")
        
    def sentModal(self):
        if not self.ctx.sentModal:
            raise AssertionError("Modal was not sent.")
        
    def didNotSendModal(self):
        if self.ctx.sentModal:
            raise AssertionError("Modal was sent.")
        
    def message(self, messageIdx: int) -> _MessageAsserts:
        try:
            retMessage = self.ctx.sentMessages[messageIdx]
        except IndexError:
            numSentMessages = len(self.ctx.sentMessages)
            raise AssertionError(f"Requested sent message {messageIdx}, "
                                 f"but {numSentMessages} were sent.")
        return _MessageAsserts(retMessage)
    
    def modal(self) -> _ModalAsserts:
        if not self.ctx.sentModal:
            raise AssertionError("Modal was not sent.")
        return _ModalAsserts(self.ctx.sentModal)
        

###############
# Entry Point #
###############

class CustomAssertions:
    def assertPlayer(self, player: Player) -> _PlayerAsserts:
        """Make assertions about a Player object."""
        return _PlayerAsserts(player=player)
    
    def assertBasicPlayer(self, player: Player) -> _PlayerAsserts:
        """Make assertions about a basic player."""
        # Assert this is a basic player.
        if player.unwriteable_doNotAccess:
            raise AssertionError("assertBasicPlayer cannot be used with a current player.")
        return _PlayerAsserts(player=player,
                              cacheComparison=CacheComparison.BasicPlayer)
    
    def assertCurrentPlayer(self, player: Player) -> _PlayerAsserts:
        """Make assertions about a current player."""
        # Assert this is a current player.
        if not player.unwriteable_doNotAccess:
            raise AssertionError("assertCurrentPlayer cannot be uesd with a basic player.")
        return _PlayerAsserts(player=player,
                              cacheComparison=CacheComparison.CurrentPlayer)
    
    def assertContext(self, ctx: MockContext) -> _ContextAsserts:
        """Make assertions about a MockContext object."""
        return _ContextAsserts(ctx=ctx)
    
    def assertMessage(self, message: MockMessage) -> _MessageAsserts:
        """Make assertions about a message sent to a MockContext object."""
        return _MessageAsserts(message=message)
    
    def assertObjectsEqual(self, obj1, obj2):
        """Takes in two objects with toJson() methods. Fails if the two
        objects are not equal, or if either of them do not have a
        toJson() method.
        """
        if not callable(getattr(obj1, "toJson", None)):
            raise AssertionError("First argument to assertObjectsEqual has no toJson() method.")
        if not callable(getattr(obj2, "toJson", None)):
            raise AssertionError("Second argument to assertObjectsEqual has no toJson() method.")
        obj1Json = obj1.toJson()
        obj2Json = obj2.toJson()
        if obj1Json != obj2Json:
            changedFields = _getChangedFields(obj1Json, obj2Json)
            changedStr = ", ".join(_getChangedFields(obj1Json, obj2Json))
            diffReport = f"Objects are not equal. Differing fields: {changedStr}\n"
            for field in changedFields:
                obj1Field = obj1Json[field] if field in obj1Json else "Absent"
                obj2Field = obj2Json[field] if field in obj2Json else "Absent"
                diffReport += (f"\nFirst object {field} value: {obj1Field}"
                               f"\nSecond object {field} value: {obj2Field}")
            raise AssertionError(diffReport)
        
    def assertObjectListsEqual(self, list1: list, list2: list):
        """Takes in two lists of objects with toJson() methods. Fails
        if the two lists are not equal, or if either of them have items
        that do not have a toJson() method.
        """
        jsonList1 = [o.toJson() for o in list1]
        jsonList2 = [o.toJson() for o in list2]
        for jsonObj in jsonList1:
            if jsonObj not in jsonList2:
                raise AssertionError("Item present in first list but not the second: "
                                     f"{jsonObj}")
        for jsonObj in jsonList2:
            if jsonObj not in jsonList1:
                raise AssertionError("Item present in second list but not the first: "
                                     f"{jsonObj}")
