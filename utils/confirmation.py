import re

from interactions import Button, ButtonStyle, ComponentContext, component_callback, spread_to_rows

from utils.cache import lock_handler
from utils.command import general_exception_handler
from utils.hooks import hook_handler
from utils.message_utils import ReturnField

class ConfirmationMessageException(Exception):
    pass

DELIMETER = "_CMB_"

NO_VALUE = "CMBNONE"

def createConfirmationMessage(id: str,
                              message: str,
                              *args: str):
    """Creates a confirmation message for the player, giving them
    the option to confirm or deny an action.

    Parameters:
        id (str): A unique identifier for this confirmation message, to
            distinguish it from other messages.
        message (str): The message text to be shown to the user.
        args (str): Any additional pieces of data that should be passed
            along with the confirmation button (generally the user-provided
            inputs to the original command).

    Returns:
        userMessage (dict[ReturnField, any]): A fully-formed message to be
            passed to processReturnFields.
    """
    argValues = [a if a else NO_VALUE for a in args]
    if len(args) == 0:
        argValues = [NO_VALUE]
    validationRegex = re.compile(r"^\w+$")
    for arg in argValues:
        if not validationRegex.match(arg):
            raise ConfirmationMessageException(f"Confirmation message argument {arg} "
                                               "contains invalid characters.")
    mergedArgs = DELIMETER.join(argValues)

    confirmButton = Button(
        style=ButtonStyle.PRIMARY,
        label="Confirm",
        custom_id=f"{id}_confirm_{mergedArgs}"
    )
    cancelButton = Button(
        style=ButtonStyle.SECONDARY,
        label="Cancel",
        custom_id=f"{id}_cancel"
    )
    buttons = spread_to_rows(confirmButton, cancelButton)

    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def confirmation_message_callback(id: str):
    def decorator(callbackFn):
        buttonRegex = re.compile(fr"^{id}_(confirm|cancel)(?:_(\w+))?$")

        @component_callback(buttonRegex)
        @general_exception_handler
        @lock_handler
        @hook_handler
        async def wrapper(ctx: ComponentContext):
            match = buttonRegex.match(ctx.custom_id)
            if not match:
                await ctx.send("Invalid selection.",components=[])
                return
            # If the cancel button was hit, return a message.
            selection = match.group(1)
            if selection == "cancel":
                await ctx.defer(edit_origin=True)
                await ctx.send("This action has been cancelled.",
                               components=[])
                return
            # If the confirm button was hit, run the callback function.
            argString = match.group(2)
            args = (argString.split(DELIMETER)
                    if argString != NO_VALUE
                    else [])
            await callbackFn(ctx, *args)
        return wrapper
    return decorator
