from interactions import BaseContext

from enums.messages import ReturnField
from utils.autocomplete import AUTOCOMPLETE_FIELD_MAP, AUTOCOMPLETE_FUNC_MAP
from utils.button import build_button
from utils.interactions import InvalidModalException, ModalOptionType, SLASH_COMMAND_MAP, SUB_COMMAND_MAP

def menu_backend():
    buttons = []
    for cmdName, cmdInfo in SLASH_COMMAND_MAP.items():
        if cmdInfo.hideFromMenu:
            continue
        buttons.append(build_button("menucommand",
                                    cmdInfo.getDisplayName(),
                                    cmdName))
    message = "Please choose a sub-menu below."
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def menu_command_backend(commandName: str):
    buttons = []
    if commandName not in SLASH_COMMAND_MAP:
        raise ValueError(f"Invalid command name: {commandName}.")
    commandInfo = SLASH_COMMAND_MAP[commandName]
    for subCmd in commandInfo.subcommands:
        if subCmd.hideFromMenu:
            continue
        buttons.append(build_button("menusubcommand",
                                    subCmd.getDisplayName(),
                                    commandName,
                                    subCmd.sub_cmd_name))
    message = "Please choose a command."
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def menu_subcommand_backend(ctx: BaseContext, commandName: str, subcommandName: str):
    if commandName not in SLASH_COMMAND_MAP:
        raise ValueError(f"Invalid command name: {commandName}.")
    commandInfo = SLASH_COMMAND_MAP[commandName]
    subcommand = None
    for subCmd in commandInfo.subcommands:
        if subCmd.sub_cmd_name == subcommandName:
            subcommand = subCmd
            break
    if not subcommand:
        raise ValueError(f"Invalid subcommand name: {subcommandName}.")

    try:
        modal = subcommand.getOptionModal(ctx)
    except InvalidModalException:
        message = ("Due to technical limitations, this command cannot be "
                   "invoked through the menu. Please use the following "
                   "slash command:\n\n"
                   f"`/{commandName} {subcommandName}`")
        return {ReturnField.Message: message}
    if not modal:
        # Return the function name as a signal to invoke that function.
        return {ReturnField.Internal: subcommand.sub_cmd_func.__name__}
    return {ReturnField.Modal: modal}


async def menu_modal_backend(ctx: BaseContext, funcName: str, responses: dict):
    subcommand = SUB_COMMAND_MAP[funcName]
    # We need to unpack one-length lists from dropdowns.
    for responseName in responses:
        opt = subcommand.getOption(responseName)
        if subcommand.getModalOptionType(opt) == ModalOptionType.DropdownType:
            responseVal = responses[responseName]
            if not isinstance(responseVal, list):
                raise ValueError(f"Expected option {opt.name} on subcommand "
                                 f"{subcommand.sub_cmd_name} to be a list, "
                                 "but it was not.")
            if len(responseVal) != 1:
                raise ValueError(f"Expected option {opt.name} on subcommand "
                                 f"{subcommand.sub_cmd_name} to be a list of "
                                 f"length 1, but it was {len(responseVal)}.")
            responses[responseName] = responseVal[0]
    await subcommand.sub_cmd_func(ctx, **responses)
