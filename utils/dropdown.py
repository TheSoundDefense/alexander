import re

from interactions import component_callback, ComponentContext, PartialEmoji, StringSelectMenu, StringSelectOption

from utils.cache import CacheItemLockedException, lock_handler
from utils.command import general_exception_handler
from utils.hooks import hook_handler


class DropdownBuilderException(Exception):
    pass

DELIMITER = "_EZD_"

NO_VALUE = "EZDNONE"


class DropdownBuilder():
    """A class for easily building a dropdown menu."""
    def __init__(self, id: str, *args: str):
        filteredArgs = [a if a else NO_VALUE for a in args]
        if len(args) > 0:
            argString = DELIMITER.join(filteredArgs)
            self.id = f"{id}_{argString}"
        else:
            self.id = id
        self.options: list[StringSelectOption] = []
        self.placeholder = ""
        self.minValues = 1
        self.maxValues = 1

    def setPlaceholder(self, placeholder: str) -> 'DropdownBuilder':
        self.placeholder = placeholder
        return self

    def setMinValues(self, minValues: int) -> 'DropdownBuilder':
        self.minValues = minValues
        return self

    def setMaxValues(self, maxValues: int) -> 'DropdownBuilder':
        self.maxValues = maxValues
        return self

    def addOption(self,
                  name: str,
                  value: str,
                  description: str = "",
                  emoji: str | None = None,
                  default: bool = False) -> 'DropdownBuilder':
        partialEmoji = PartialEmoji.from_str(emoji) if emoji else None
        selectOption = StringSelectOption(label=name,
                                          value=value,
                                          description=description,
                                          emoji=partialEmoji,
                                          default=default)
        self.options.append(selectOption)
        return self

    def build(self) -> StringSelectMenu:
        if len(self.options) == 0:
            raise DropdownBuilderException("Dropdowns must have at least one option.")
        if len(self.options) > 25:
            raise DropdownBuilderException("Dropdowns must have at most 25 options.")
        return StringSelectMenu(*self.options,
                                placeholder=self.placeholder,
                                min_values=self.minValues,
                                max_values=self.maxValues,
                                custom_id=self.id)


def dropdown_callback(dropdownId: str):
    def easy_dropdown_decorator(callbackFn):
        dropdownRegex = re.compile(fr"^{dropdownId}(?:_(\w+))?$")

        @component_callback(dropdownRegex)
        @general_exception_handler
        @lock_handler
        @hook_handler
        async def wrapper(ctx: ComponentContext):
            match = dropdownRegex.match(ctx.custom_id)
            if not match:
                await ctx.send("Invalid selection.",components=[])
                return
            matches = []
            if match.lastindex > 0:
                matchString = match.group(1)
                matches = (matchString.split(DELIMITER)
                           if matchString != NO_VALUE
                           else [])
            
            await callbackFn(ctx, *matches, *ctx.values)
        return wrapper
    return easy_dropdown_decorator
