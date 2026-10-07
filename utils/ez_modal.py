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

def easy_modal_callback(modalName: str, *args: str):
    def easy_modal_decorator(callbackFn):
        matchStr = DELIMETER.join([r"(\w+)" for _ in args])
        modalRegex = re.compile(f"^{modalName}_{matchStr}$")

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
            matches = []
            for i in range(1, len(args)+1):
                matchValue = match.group(i)
                if matchValue == NO_VALUE:
                    matches.append("")
                else:
                    matches.append(match.group(i))
            
            try:
                await callbackFn(ctx, *matches, **responses)
            except CacheItemLockedException:
                embed = Embed(title="This file is locked.",
                              description=("If you're seeing this message, the bot owner "
                                           "is probably making direct edits to a key game "
                                           "file. You have been prevented from issuing "
                                           "this command as a safety precaution. Please "
                                           "try again in a few minutes."))
                await ctx.send(content="",components=[],embeds=[embed])
        return wrapper
    return easy_modal_decorator
