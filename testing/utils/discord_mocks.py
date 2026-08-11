import json
from pathlib import Path

from interactions import BaseComponent, Embed, Modal

from testing.utils.default_values import DEFAULT_ADMIN_ID, DEFAULT_BOT_OWNER, DEFAULT_LEADERS_CHANNEL, DEFAULT_QUEST_CHANNEL, DEFAULT_SENDER_ID

class MockUuid:
    def __init__(self):
        self.currentId = 0

    def __call__(self):
        return f"uuid-{self.currentId}"

class MockMessage:
    def __init__(self,
                 content: str = "",
                 components: list[BaseComponent] = [],
                 embeds: list[Embed] = [],
                 ephemeral: bool = True):
        self.content = content
        self.components = components
        self.embeds = embeds
        self.ephemeral = ephemeral

    def __str__(self):
        componentStr = ", ".join([f"{c.to_dict()}" for c in self.components])
        embedStr = ", ".join([f"{e.to_dict()}" for e in self.embeds])
        return (f"Content: {self.content}\n"
                f"Components: {componentStr}\n"
                f"Embeds: {embedStr}\n")

class MockContext:
    def __init__(self):
        self.sentMessages: list[MockMessage] = []
        self.sentModal: Modal = None
        self.deferEphemeral = False
        self.deferEditOrigin = False
    
    async def defer(self, ephemeral: bool = True, edit_origin: bool = True):
        self.deferEphemeral = ephemeral
        self.deferEditOrigin = edit_origin

    @property
    def author_id(self):
        return DEFAULT_SENDER_ID
    
    async def send(self,
             content: str = "",
             components: list[BaseComponent] = [],
             embeds: list[Embed] = [],
             ephemeral=True):
        message = MockMessage(content, components, embeds)
        self.sentMessages.append(message)

    async def send_modal(self, modal: Modal):
        self.sentModal = modal

    def getMessage(self, messageIdx: int) -> MockMessage:
        return self.sentMessages[messageIdx]

class MockMessageStorage:
    def __init__(self):
        self.adminMessages: list[MockMessage] = []
        self.leaderChannelMessages: list[MockMessage] = []
        self.questChannelMessages: list[MockMessage] = []
        self.otherMessages: dict[str, list[MockMessage]] = {}

    def addAdminMessage(self, message: MockMessage):
        self.adminMessages.append(message)

    def addLeaderChannelMessage(self, message: MockMessage):
        self.leaderChannelMessages.append(message)

    def addQuestChannelMessage(self, message: MockMessage):
        self.questChannelMessages.append(message)

    def addOtherMessage(self, recipientId: str, message: MockMessage):
        if recipientId not in self.otherMessages:
            self.otherMessages[recipientId] = []
        self.otherMessages[recipientId].append(message)

    def clearMessages(self):
        self.adminMessages = []
        self.leaderChannelMessages = []
        self.questChannelMessages = []
        self.otherMessages = {}

_messageStorage = MockMessageStorage()

def getAdminMessages() -> list[MockMessage]:
    return _messageStorage.adminMessages

def getLeaderChannelMessages() -> list[MockMessage]:
    return _messageStorage.leaderChannelMessages

def getQuestChannelMessages() -> list[MockMessage]:
    return _messageStorage.questChannelMessages

def getOtherMessages() -> dict[str, MockMessage]:
    return _messageStorage.otherMessages

def clearSentMessages():
    _messageStorage.clearMessages()

class MockMessageSender:
    def __init__(self, userOrChannelId):
        self.id = userOrChannelId

    async def send(self,
                   content: str = "",
                   components: list[BaseComponent] = [],
                   embeds: list[Embed] = [],
                   ephemeral=True):
        message = MockMessage(content, components, embeds)
        if self.id == DEFAULT_ADMIN_ID:
            _messageStorage.addAdminMessage(message)
        elif self.id == DEFAULT_LEADERS_CHANNEL:
            _messageStorage.addLeaderChannelMessage(message)
        elif self.id == DEFAULT_QUEST_CHANNEL:
            _messageStorage.addQuestChannelMessage(message)
        else:
            _messageStorage.addOtherMessage(self.id, message)

class MockClient:
    def __init__(self, intents):
        self.intents = intents

    @property
    def owner(self):
        return DEFAULT_BOT_OWNER
    
    async def fetch_user(self, userid):
        return MockMessageSender(userid)

    def get_channel(self, channelid):
        return MockMessageSender(channelid)

class MockReadWriteStorage:
    def __init__(self):
        self.reads: dict[str, int] = {}
        self.writes: dict[str, list[str]] = {}

    def addRead(self, file):
        if file not in self.reads:
            self.reads[file] = 1
        else:
            self.reads[file] += 1

    def addWrite(self, file, writtenData):
        if file not in self.writes:
            self.writes[file] = []
        self.writes[file].append(writtenData)

    def getReads(self, file) -> int:
        if file not in self.reads:
            return 0
        return self.reads[file]
    
    def getWrites(self, file) -> list[str]:
        if file not in self.writes:
            return []
        return self.writes[file]
    
    def listReadFiles(self) -> list[str]:
        return list(self.reads.keys())
    
    def listWrittenFiles(self) -> list[str]:
        return list(self.writes.keys())
    
    def clearData(self):
        self.reads = {}
        self.writes = {}

_readWriteStorage = MockReadWriteStorage()

def getPlayerFileName(userid: str = DEFAULT_SENDER_ID) -> str:
    """Return the file name for a given player."""
    return str(Path('players') / userid / f"{userid}.json")

def getFileReads(filename) -> dict[str, int]:
    """Return the number of times a file was read during a unit test."""
    return _readWriteStorage.getReads(filename)

def getFileWrites(filename) -> dict[str, list[str]]:
    """Return all content written to a file during a unit test."""
    return _readWriteStorage.getWrites(filename)

def listReadFiles() -> list[str]:
    """Return a list of all files read during a unit test."""
    return _readWriteStorage.listReadFiles()

def listWrittenFiles() -> list[str]:
    """Return a list of all files written to during a unit test."""
    return _readWriteStorage.listWrittenFiles()

def clearReadWriteStorage():
    """Erase all stored reads and writes. Called automatically before
    every unit test.
    """
    _readWriteStorage.clearData()

_mock_file_defaults = {
    "gamestate/active_battles.json": {"battles": []},
    "gamestate/wild_encounters.json": {"encounters": []}
}

class MockReaderWriter:
    def __init__(self, filestr):
        self.filestr = filestr
        self.written = []

    def read(self):
        return json.dumps(_mock_file_defaults[self.filestr])
    
    def write(self, *args, **kwargs):
        writtenLine = args[0]
        self.written.append(writtenLine)

    def getWritePayload(self):
        return "".join(self.written)

class MockOpen:
    def __init__(self, file, mode, encoding):
        self.file = str(file)
        self.mode = mode
        self.encoding = encoding
        self.currentReaderWriter = None

    def __enter__(self):
        self.currentReaderWriter = MockReaderWriter(str(self.file))
        return self.currentReaderWriter

    def __exit__(self, exc_type, exc_value, traceback):
        if self.mode == "r":
            _readWriteStorage.addRead(self.file)
        elif self.mode == "w":
            payload = self.currentReaderWriter.getWritePayload()
            _readWriteStorage.addWrite(self.file, payload)
        self.currentReaderWriter = None
