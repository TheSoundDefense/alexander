from unittest.mock import patch

from testing.utils.default_values import DEFAULT_ADMIN_ID, DEFAULT_GYM_LEADER_USERIDS, DEFAULT_LEADER_USERIDS_DICT, DEFAULT_LEADERS_CHANNEL, DEFAULT_QUEST_CHANNEL
from testing.utils.discord_mocks import MockClient

def _mock_slash_option_factory(name: str, *args, **kwargs):
    return lambda x: x

def _mock_slash_command_factory(*args, **kwargs):
    return MockSlashCommand(*args, **kwargs)

def _mock_client_factory(*args, **kwargs):
    return MockClient(*args, **kwargs)

def _mock_callback_decorator(*args, **kwargs):
    return lambda x: x

def _mock_always_true(*args, **kwargs):
    return True

def _mock_do_nothing(*args, **kwargs):
    pass

class MockSlashCommandException(Exception):
    pass

class MockSlashCommand:
    def __init__(self, *args, **kwargs):
        self.sub_cmd_func = None

    async def __call__(self, *args, **kwargs):
        if not self.sub_cmd_func:
            raise MockSlashCommandException("Tried to invoke a non-existent function.")
        await self.sub_cmd_func(*args, **kwargs)

    def subcommand(*scargs, **sckwargs):
        def wrapper(func):
            subcmd = MockSlashCommand()
            subcmd.sub_cmd_func = func
            return subcmd
        return wrapper
    
    def autocomplete(*acargs, **ackwargs):
        def mock_decorator(func):
            def wrapper(*args, **kwargs):
                func(*args, **kwargs)
            return wrapper
        return mock_decorator

class CommandMocker:
    def __init__(self, patchKnCallbacks = True):
        self.patchers = [patch('interactions.slash_option',
                               _mock_slash_option_factory),
                         patch('interactions.SlashCommand',
                               _mock_slash_command_factory),
                         patch('interactions.component_callback',
                               _mock_callback_decorator),
                         patch('interactions.modal_callback',
                               _mock_callback_decorator),
                         patch('interactions.Client',
                               _mock_client_factory),
                         patch('os.path.isdir',
                               _mock_always_true),
                         patch('os.path.isfile',
                               _mock_always_true),
                         patch('os.mkdir',
                               _mock_do_nothing)]
        knPatchers = [patch('easy_button.easy_button_callback',
                            _mock_callback_decorator),
                      patch('easy_button.unregistered_easy_button_callback',
                            _mock_callback_decorator),
                      patch('ez_modal.easy_modal_callback',
                            _mock_callback_decorator),
                      patch('data_private.admin_userid',
                            lambda *args, **kwargs: DEFAULT_ADMIN_ID),
                      patch('data_private.gym_leader_userids',
                            lambda *args, **kwargs: DEFAULT_GYM_LEADER_USERIDS),
                      patch('data_private.leaders_channel',
                            lambda *args, **kwargs: DEFAULT_LEADERS_CHANNEL),
                      patch('data_private.quest_channel',
                            lambda *args, **kwargs: DEFAULT_QUEST_CHANNEL),
                      patch('data_private.leader_userids_dict',
                            lambda *args, **kwargs: DEFAULT_LEADER_USERIDS_DICT)]
        if patchKnCallbacks:
            self.patchers += knPatchers

    def __enter__(self):
        for patcher in self.patchers:
            patcher.start()

    def __exit__(self, exc_type, exc_value, traceback):
        for patcher in self.patchers:
            patcher.stop()

def place_code_imports_here(patch_kn_callbacks = True) -> CommandMocker:
    return CommandMocker(patchKnCallbacks=patch_kn_callbacks)
