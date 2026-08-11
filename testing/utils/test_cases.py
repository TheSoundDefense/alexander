import random
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from testing.utils.custom_assertions import CustomAssertions
from testing.utils.discord_mocks import clearReadWriteStorage, clearSentMessages, MockContext, MockOpen, MockUuid
from testing.utils.import_utils import place_code_imports_here

with place_code_imports_here():
    from coreclasses.Player import BasePlayerCache, CurrentPlayerCache

class KNTestCase(IsolatedAsyncioTestCase, CustomAssertions):
    def setUp(self):
        random.seed(0)
        BasePlayerCache.contentMap = {}
        BasePlayerCache.lockedMap = {}
        CurrentPlayerCache.contentMap = {}
        CurrentPlayerCache.lockedMap = {}
        clearReadWriteStorage()
        clearSentMessages()

def _mock_read_write(file, mode, encoding, *args, **kwargs):
    return MockOpen(file, mode, encoding)

def _mock_do_nothing(*args, **kwargs):
    pass

def kn_test(func):
    async def wrapper(self):
        mockContext = MockContext()
        mockUuid = MockUuid()
        with patch("builtins.open", _mock_read_write):
            with patch("os.mkdir", _mock_do_nothing):
                with patch("uuid.uuid1", lambda *args, **kwargs: mockUuid()):
                    await func(self, mockContext)
    return wrapper
