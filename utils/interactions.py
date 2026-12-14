from collections.abc import Callable
from enum import IntEnum, auto
from functools import wraps

from interactions import (Absent, ChannelType, InteractionContext, LocalisedDesc, LocalizedName,
                          MISSING, Modal, OptionType, SlashCommand as IpySlashCommand,
                          SlashCommandChoice, SlashCommandOption, slash_option as ipy_slash_option)

from utils.autocomplete import AUTOCOMPLETE_FIELD_MAP, AUTOCOMPLETE_FUNC_MAP
from utils.dropdown import DropdownBuilder
from utils.modal import CheckboxGroupBuilder, ModalBuilder, RadioGroupBuilder


DISCORD_COMPONENT_LIMIT = 25


class ModalOptionType(IntEnum):
    UnknownType = 0
    DropdownType = auto()
    RadioGroupType = auto()
    CheckboxType = auto()
    ShortTextType = auto()


class InvalidModalException(Exception):
    pass


class SubCommandInfo:
    def __init__(self,
                 *,
                 sub_cmd_func: Callable,
                 sub_cmd_name: Absent[LocalizedName | str],
                 sub_cmd_display_name: str = "",
                 hideFromMenu: bool = False,
                 opts: list[SlashCommandOption] | None = None):
        self.sub_cmd_func = sub_cmd_func
        self.sub_cmd_name = sub_cmd_name
        self.sub_cmd_display_name = sub_cmd_display_name
        self.hideFromMenu = hideFromMenu
        self.opts = opts

    def getDisplayName(self) -> str:
        return (self.sub_cmd_display_name
                if self.sub_cmd_display_name
                else str(self.sub_cmd_name))

    def getAutocompleteFields(self) -> dict:
        funcName = self.sub_cmd_func.__name__
        if funcName in AUTOCOMPLETE_FIELD_MAP:
            return AUTOCOMPLETE_FIELD_MAP[funcName]
        return {}

    def getOption(self, optName: str) -> SlashCommandOption:
        for opt in self.opts:
            if str(opt.name) == optName:
                return opt
        raise ValueError(f"Subcommand {self.sub_cmd_name} has no option {optName}.")

    def getModalOptionType(self, opt: SlashCommandOption) -> ModalOptionType:
        autocompleteFields = self.getAutocompleteFields()
        if str(opt.name) in autocompleteFields:
            return ModalOptionType.DropdownType
        if opt.choices:
            return ModalOptionType.RadioGroupType
        if opt.type in [OptionType.INTEGER, OptionType.STRING]:
            return ModalOptionType.ShortTextType
        if opt.type == OptionType.BOOLEAN:
            return ModalOptionType.CheckboxType
        return ModalOptionType.UnknownType

    def getOptionModal(self, ctx: InteractionContext) -> Modal | None:
        """Build a modal based on the subcommand options, to fetch
        data needed to run the command.
        """
        if not self.opts:
            return None

        modalTitle = (self.sub_cmd_display_name
                      if self.sub_cmd_display_name
                      else str(self.sub_cmd_name))
        modalBuilder = ModalBuilder("commandmodal",
                                    modalTitle,
                                    self.sub_cmd_func.__name__)
        funcName = self.sub_cmd_func.__name__
        autocompleteFields = self.getAutocompleteFields()
        for opt in self.opts:
            name = str(opt.name)
            description = str(opt.description)
            required = opt.required
            modalOptType = self.getModalOptionType(opt)
            if (funcName in SLASH_OPTION_DISPLAY_NAME_MAP and
                name in SLASH_OPTION_DISPLAY_NAME_MAP[funcName]):
                displayName = SLASH_OPTION_DISPLAY_NAME_MAP[funcName][name]
            else:
                displayName = name
            # If this option has an autocomplete, we will always choose
            # a dropdown for the modal.
            if modalOptType == ModalOptionType.DropdownType:
                # Run the autocomplete function and get the responses.
                autoFnName = autocompleteFields[name]
                autoFn = AUTOCOMPLETE_FUNC_MAP[autoFnName]
                autoOptions = autoFn(ctx)
                # If there are too many for a modal, throw an exception.
                if len(autoOptions) > DISCORD_COMPONENT_LIMIT:
                    raise InvalidModalException(f"Too many options for field {name}.")
                # If there are no options, throw an exception.
                if len(autoOptions) == 0:
                    raise InvalidModalException(f"No options for field {name}.")
                dropdownBuilder = DropdownBuilder(id=name)
                dropdownBuilder.setMinValues(1)
                dropdownBuilder.setMaxValues(1)
                for autoOpt in autoOptions:
                    dropdownBuilder.addOption(name=autoOpt["name"],
                                              value=autoOpt["value"])
                dropdown = dropdownBuilder.build()
                modalBuilder.addDropdown(label=displayName,
                                         dropdown=dropdown,
                                         description=description,
                                         required=required)
                continue
            if modalOptType == ModalOptionType.RadioGroupType:
                radioGroupBuilder = RadioGroupBuilder(id=name,
                                                      required=required)
                for choice in opt.choices:
                    radioGroupBuilder.addOption(name=str(choice.name),
                                                value=choice.value)
                radioGroup = radioGroupBuilder.build()
                modalBuilder.addRadioGroup(label=displayName,
                                           radioGroup=radioGroup,
                                           description=description)
                continue
            # If there's no autocomplete or choices, the kind of field
            # we create depends on the option type.
            if modalOptType == ModalOptionType.ShortTextType:
                # Create short form text.
                modalBuilder.addShortText(label=displayName,
                                          id=name,
                                          placeholder=description,
                                          required=required)
                continue
            if modalOptType == ModalOptionType.CheckboxType:
                # Create a checkbox.
                modalBuilder.addCheckbox(id=name,
                                         label=displayName,
                                         description=description)
                continue
            raise InvalidModalException(f"Unknown option: {name}")
        return modalBuilder.build()


class SlashCommand:
    def __init__(self,
                 *,
                 name: LocalizedName | str,
                 display_name: str = "",
                 description: LocalisedDesc | str = "No Description Set",
                 hideFromMenu: bool = False,
                 **kwargs):
        self.name = name
        self.display_name = display_name
        self.description = description
        self.hideFromMenu = hideFromMenu
        self.internal_command = IpySlashCommand(name=name,
                                                description=description,
                                                **kwargs)
        self.subcommands: list[SubCommandInfo] = []
        # Add this slash command to the map.
        SLASH_COMMAND_MAP[str(self.name)] = self

    def getDisplayName(self) -> str:
        return self.display_name if self.display_name else str(self.name)

    def subcommand(self,
                   sub_cmd_name: Absent[LocalizedName | str],
                   sub_cmd_display_name: str = "",
                   sub_cmd_description: Absent[LocalisedDesc | str] = MISSING,
                   hideFromMenu: bool = False,
                   *args,
                   **kwargs):
        def decorator(func: Callable):
            # Create a SubCommandInfo for this subcommand and add it to
            # the map.
            func_opts = func.options if hasattr(func, "options") else None
            subCommandInfo = SubCommandInfo(sub_cmd_func=func,
                                            sub_cmd_name=sub_cmd_name,
                                            sub_cmd_display_name=sub_cmd_display_name,
                                            hideFromMenu=hideFromMenu,
                                            opts=func_opts)
            SUB_COMMAND_MAP[func.__name__] = subCommandInfo
            # Also add it to this command's list of subcommands.
            self.subcommands.append(subCommandInfo)

            @self.internal_command.subcommand(*args,
                                              sub_cmd_name=sub_cmd_name,
                                              sub_cmd_description=sub_cmd_description,
                                              **kwargs)
            @wraps(func)
            async def wrapper(*wargs, **wkwargs):
                await func(*wargs, **wkwargs)
            return wrapper
        return decorator


def slash_option(name: str,
                 description: str,
                 opt_type: OptionType | int,
                 display_name: str = "",
                 required: bool = False,
                 autocomplete: bool = False,
                 choices: list[SlashCommandChoice | dict] | None = None,
                 channel_types: list[ChannelType | int] | None = None,
                 min_value: float | None = None,
                 max_value: float | None = None,
                 min_length: int | None = None,
                 max_length: int | None = None,
                 argument_name: str | None = None):
    def decorator(func: Callable):
        # Because we can't store the display name on the slash option
        # itself (at least not easily), we've created a map.
        if display_name:
            func_name = func.__name__
            if func_name not in SLASH_OPTION_DISPLAY_NAME_MAP:
                SLASH_OPTION_DISPLAY_NAME_MAP[func_name] = {}
            SLASH_OPTION_DISPLAY_NAME_MAP[func_name][name] = display_name
        @ipy_slash_option(name=name,
                          description=description,
                          opt_type=opt_type,
                          required=required,
                          autocomplete=autocomplete,
                          choices=choices,
                          channel_types=channel_types,
                          min_value=min_value,
                          max_value=max_value,
                          min_length=min_length,
                          max_length=max_length,
                          argument_name=argument_name)
        @wraps(func)
        async def wrapper(ctx: InteractionContext, *args, **kwargs):
            await func(ctx, *args, **kwargs)
        return wrapper
    return decorator


# This maps slash command names to the SlashCommand data.
SLASH_COMMAND_MAP: dict[str, SlashCommand] = {}

# This maps function names to their related SubCommandInfo.
SUB_COMMAND_MAP: dict[str, SubCommandInfo] = {}

# This maps slash_option names to display names.
SLASH_OPTION_DISPLAY_NAME_MAP: dict[str, dict[str, str]] = {}
