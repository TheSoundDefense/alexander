import re

from interactions import Button, ButtonStyle, ComponentContext, component_callback, Embed

from utils.cache import lock_handler
from utils.command import general_exception_handler

# How to Use
#
# Say you want your Easy Buttons to pass along three pieces of data:
# playerName, location and dayOfWeek.
#
# When sending the message with the buttons in it, you would use
# build_easy_button to build your buttons. You would provide the name of
# the Easy Button, a label for the specific button you're sending, and a
# list of data values you want to pass along, like so:
#
# buttons = [
#   build_easy_button("my_button", "Jean!", "jean", "egypt", "tuesday"),
#   build_easy_button("my_button", "Bill!", "bill", "USA", "wednesday"),
#   build_easy_button("my_button", "Ina!", "ina", "germany", "friday"),
# ]
#
# Next, in main, your callback function. Write an async function that takes
# in your desired data pieces as arguments, and then processes them as you
# see fit.
#
# Decorate it with @easy_button_callback like so, specifying the name
# of the button and the arguments:
#
# @easy_button_callback("my_button", "playerName", "location", "dayOfWeek")
# async def callbackFn(ctx, playerName, location, dayOfWeek):
#   async ctx.defer(edit_origin=True)
#   message = f"{playerName} is in {location} on {dayOfWeek}."
#   async sendMessage(ctx, message)


class EasyButtonException(Exception):
    pass


DELIMETER = "_EZB_"

NO_VALUE = "EZBNONE"


def build_easy_button(name: str, label: str, *args: str) -> Button:
    argValues = [a if a else NO_VALUE for a in args]
    validationRegex = re.compile(r"^\w+$")
    for arg in argValues:
        if not validationRegex.match(arg):
            raise EasyButtonException(f"Easy button argument {arg} "
                                        "contains invalid characters.")
    buttonId = f"{name}_{DELIMETER.join(argValues)}"
    return Button(
        style=ButtonStyle.PRIMARY,
        label=label,
        custom_id=buttonId
    )

def easy_button_callback(buttonName: str, *args: str):
    def easy_button_decorator(callbackFn):
        matchStr = DELIMETER.join([r"(\w+)" for _ in args])
        buttonRegex = re.compile(fr"^{buttonName}_{matchStr}$")

        @component_callback(buttonRegex)
        @general_exception_handler
        @lock_handler
        async def wrapper(ctx: ComponentContext):
            match = buttonRegex.match(ctx.custom_id)
            if not match:
                await ctx.send("Invalid selection.",components=[])
                return
            matches = []
            for i in range(1, len(args)+1):
                matches.append(match.group(i))
            
            await callbackFn(ctx, *matches)
        return wrapper
    return easy_button_decorator
