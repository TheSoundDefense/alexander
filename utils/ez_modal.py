import re

from interactions import Embed, Modal, ModalContext, modal_callback, ParagraphText, ShortText

from utils.cache import CacheItemLockedException, lock_handler
from utils.command import general_exception_handler
from utils.hooks import hook_handler


class ModalBuilderException(Exception):
    pass

DELIMETER = "_EZM_"

NO_VALUE = "EZMNONE"


class ModalBuilder():
    """A class for easily building a modal."""
    def __init__(self, id: str, title: str, *args: str):
        filteredArgs = [a if a else NO_VALUE for a in args]
        if len(args) == 0:
            filteredArgs = [NO_VALUE]
        argString = DELIMETER.join(filteredArgs)
        self.id = f"{id}_{argString}"
        self.title = title
        self.texts = []

    def addShortText(self, label: str, id: str, placeholder: str = "", value: str = "", required: bool = True) -> 'ModalBuilder':
        validationRegex = re.compile(r"^\w+$")
        if not validationRegex.match(id):
            raise ModalBuilderException(f"Easy modal text ID {id} contains invalid characters.")
        shortText = ShortText(
            label=label,
            custom_id=id,
            placeholder=placeholder,
            value=value,
            required=required
        )
        self.texts.append(shortText)
        return self

    def addParagraphText(self, label: str, id: str, placeholder: str = "", value: str = "", required: bool = True) -> 'ModalBuilder':
        validationRegex = re.compile(r"^\w+$")
        if not validationRegex.match(id):
            raise ModalBuilderException(f"Easy modal text ID {id} contains invalid characters.")
        paragraphText = ParagraphText(
            label=label,
            custom_id=id,
            placeholder=placeholder,
            value=value,
            required=required
        )
        self.texts.append(paragraphText)
        return self

    def build(self) -> Modal:
        easyModal = Modal(*self.texts, title=self.title, custom_id=self.id)
        return easyModal

def easy_modal_callback(modalName: str):
    def easy_modal_decorator(callbackFn):
        modalRegex = re.compile(fr"^{modalName}_(\w+)$")

        @modal_callback(modalRegex)
        @general_exception_handler
        @lock_handler
        @hook_handler
        async def wrapper(ctx: ModalContext, **responses):
            edit_origin = not not ctx.message
            await ctx.defer(ephemeral=True,edit_origin=edit_origin)

            match = modalRegex.match(ctx.custom_id)
            if not match:
                await ctx.send("Invalid selection.",components=[])
                return
            matchString = match.group(1)
            matches = (matchString.split(DELIMETER)
                       if matchString != NO_VALUE
                       else [])
            
            await callbackFn(ctx, *matches, **responses)
        return wrapper
    return easy_modal_decorator
