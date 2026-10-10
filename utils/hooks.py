from abc import ABC, abstractmethod
from collections.abc import Callable
from functools import wraps
import re

from interactions import Button, ButtonStyle, ComponentContext, InteractionContext

from enums.hooks import HookPosition
from enums.messages import ReturnField
from info.state_files import HOOKS_STATE_FILE
from utils.cache import CacheItemLockedException
from utils.locks import GetStateLock
from utils.message_utils import send_message
from utils.state_io import read_state_json, write_state_json

NO_VALUE = "HBNONE"
DELIMITER = "_HB_"

class Hook(ABC):
    def __init__(self,
                 dismissedUsers: set[str] = None):
        # A set of users for whom this hook has been dismissed.
        self.dismissedUsers = dismissedUsers if dismissedUsers else set()

    # This indicates if a hook will be triggered before a command, after
    # a command, or both.
    @property
    def positions(self) -> list[HookPosition]:
        return [HookPosition.PreCommand, HookPosition.PostCommand]
    
    # This function is the "test" function. If the hook should be
    # triggered, it returns True.
    @abstractmethod
    def check(self, userid) -> bool:
        return NotImplemented

    # This function is what gets executed if the check function returns
    # True. It can return a ReturnField dict, which will be sent to the
    # player as a message, or it can return nothing, in which case no
    # message will be sent.
    @abstractmethod
    def respond(self, userid) -> dict | None:
        return NotImplemented

    # This function is executed in response to a button press from a
    # hook-sent message. It may also return nothing or a message.
    @abstractmethod
    def callback(self, userid, *args) -> dict | None:
        return NotImplemented

    # Call this function for a user to dismiss this hook for that user.
    def dismiss(self, userid):
        self.dismissedUsers.add(userid)
        self.save()

    def userDismissed(self, userid) -> bool:
        return userid in self.dismissedUsers

    # Call this function to create a button that is specific to this
    # hook.
    def createHookButton(self,
                         label: str,
                         *args: str) -> Button:
        fullName = f"hookbutton_{self.__class__.__name__}"
        argValues = [a if a else NO_VALUE for a in args]
        if len(args) == 0:
            argValues = [NO_VALUE]
        validationRegex = re.compile(r"^\w+$")
        for arg in argValues:
            if not validationRegex.match(arg):
                raise ValueError(f"Hook button argument {arg} "
                                 "contains invalid characters.")
        buttonId = f"{fullName}_{DELIMITER.join(argValues)}"
        return Button(
            style=ButtonStyle.PRIMARY,
            label=label,
            custom_id=buttonId
        )

    def save(self):
        with GetStateLock(HOOKS_STATE_FILE):
            hooks = read_state_json(HOOKS_STATE_FILE)
            hooks[self.__class__.__name__] = {
                "dismissedUsers": [u for u in self.dismissedUsers]
            }
            write_state_json(HOOKS_STATE_FILE, hooks)

    @classmethod
    def load(cls):
        with GetStateLock(HOOKS_STATE_FILE):
            hooks = read_state_json(HOOKS_STATE_FILE)
            dismissedUsers = set()
            if cls.__name__ in hooks:
                jsonObj = hooks[cls.__name__]
                dismissedUsers = set(jsonObj["dismissedUsers"])
            return cls(dismissedUsers)

AllHooks = []
HookNames = {}

def registerHook(hookClass):
    AllHooks.append(hookClass)
    HookNames[hookClass.__name__] = hookClass

def _check_hooks(userid: str, position: HookPosition) -> dict | None:
    for hook in AllHooks:
        try:
            hookObj: Hook = hook.load()
            if position not in hookObj.positions:
                continue
            if hookObj.userDismissed(userid):
                continue
            if hookObj.check(userid):
                return hookObj.respond(userid)
        # In this case, swallow cache lock exceptions.
        except CacheItemLockedException:
            continue

async def _send_message(ctx: InteractionContext, messageDict):
    msg = (messageDict[ReturnField.Message]
           if ReturnField.Message in messageDict
           else "")
    components = (messageDict[ReturnField.Components]
                  if ReturnField.Components in messageDict
                  else [])
    embeds = (messageDict[ReturnField.Embeds]
              if ReturnField.Embeds in messageDict
              else [])
    await send_message(ctx, msg, components=components, embeds=embeds)

def hook_handler(func: Callable):
    @wraps(func)
    async def wrapper(ctx: InteractionContext, *args, **kwargs):
        userid = str(ctx.author_id)
        hookMessage = _check_hooks(userid, HookPosition.PreCommand)
        if hookMessage:
            await _send_message(ctx, hookMessage)
            return
        
        await func(ctx, *args, **kwargs)

        hookMessage = _check_hooks(userid, HookPosition.PostCommand)
        if hookMessage:
            await _send_message(ctx, hookMessage)
    return wrapper

hookCallbackRegex = re.compile(fr"^hookbutton_(\w+)$")

async def handleHookButtonCallback(ctx: ComponentContext):
    userid = str(ctx.author_id)
    buttonName = ctx.custom_id
    hookRegex = re.compile(fr"^hookbutton_([A-Za-z0-9]+)_(\w+)$")
    match = hookRegex.match(buttonName)
    if not match:
        await ctx.send("Invalid hook.",components=[])
    hookName = match.group(1)
    hookArgString = match.group(2)
    hookArgs = (hookArgString.split(DELIMITER)
                if hookArgString != NO_VALUE
                else [])
    hookClass: Hook = HookNames[hookName]

    hookObj = hookClass.load()
    hookResponse = hookObj.callback(userid, *hookArgs)
    if hookResponse:
        await _send_message(ctx, hookResponse)
