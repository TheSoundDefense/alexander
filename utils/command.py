from collections.abc import Callable
from functools import wraps
import re
import traceback

from interactions import Embed, InteractionContext
from interactions.client.errors import DiscordError, HTTPException

from data_private import debug
from utils.autocomplete import autocomplete_verify
from utils.cache import lock_handler
from utils.hooks import hook_handler
from utils.message_utils import send_message

def sanitize_exception(exception_lines: list[str]) -> str:
    sanitizeRegex = re.compile(r'^\s*File "[^"]+[\\\/](\w+\.py)", line')
    sanitizedLines = ['```']
    for line in exception_lines:
        match = sanitizeRegex.match(line)
        if not match:
            sanitizedLines.append(line)
            continue
        filename = match.group(1)
        lineComponents = line.split('"')
        omitText = "omitted_venv" if "venv" in line else "omitted"
        lineComponents[1] = f"--{omitText}--/{filename}"
        newLine = '"'.join(lineComponents)
        sanitizedLines.append(newLine)
    sanitizedLines.append('```')
    return "\n".join(sanitizedLines)

def general_exception_handler(func: Callable):
    @wraps(func)
    async def wrapper(ctx: InteractionContext, *args, **kwargs):
        try:
            await func(ctx, *args, **kwargs)
        except DiscordError:
            excEmbed = Embed(title="Temporary Discord error.",
                             description=("There was a temporary connection "
                                          "error that prevented your command "
                                          "from being completed. Please try "
                                          "again in a few moments."))
            await send_message(ctx, embeds=[excEmbed])
            if debug:
                raise
        except Exception as e:
            exception_text = sanitize_exception(traceback.format_exception(e))
            excEmbed = Embed(title="An error occurred.",
                             description=("An unexpected error occurred when "
                                          "processing your command. Please show "
                                          "the following error message to a bot "
                                          "developer."))
            await send_message(ctx, exception_text, embeds=[excEmbed])
            if debug:
                raise
    return wrapper


def command_handler(func: Callable):
    @general_exception_handler
    @lock_handler
    @hook_handler
    @autocomplete_verify
    @wraps(func)
    async def wrapper(ctx: InteractionContext, *args, **kwargs):
        await func(ctx, *args, **kwargs)
    return wrapper
