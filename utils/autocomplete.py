from collections.abc import Callable
from functools import wraps
from threading import Lock

from interactions import AutocompleteContext, ModalContext, SlashCommand, SlashContext

from utils.cache import autocomplete_lock_handler

AUTOCOMPLETE_FUNC_MAP = {}

AUTOCOMPLETE_FIELD_MAP = {}

# This cache stores the most recent option selected by a player for each
# option in each command.
AUTOCOMPLETE_CACHE = {}
AUTOCOMPLETE_CACHE_LOCK = Lock()

def add_to_cache(userid: str, func_name: str, opt_name: str, opt_value):
    with AUTOCOMPLETE_CACHE_LOCK:
        if userid not in AUTOCOMPLETE_CACHE:
            AUTOCOMPLETE_CACHE[userid] = {}
        if func_name not in AUTOCOMPLETE_CACHE[userid]:
            AUTOCOMPLETE_CACHE[userid][func_name] = {}
        AUTOCOMPLETE_CACHE[userid][func_name][opt_name] = opt_value

def find_in_cache(userid: str, func_name: str, opt_name: str):
    with AUTOCOMPLETE_CACHE_LOCK:
        if userid not in AUTOCOMPLETE_CACHE:
            return None
        if func_name not in AUTOCOMPLETE_CACHE[userid]:
            return None
        if opt_name not in AUTOCOMPLETE_CACHE[userid][func_name]:
            return None
        return AUTOCOMPLETE_CACHE[userid][func_name][opt_name]

def autocomplete_verify(func: Callable):
    @wraps(func)
    async def wrapper(ctx: SlashContext, *args, **kwargs):
        # If we're dealing with a ModalContext, then the user ran this
        # command from the menu. No need to verify anything.
        if not isinstance(ctx, ModalContext) and func.__name__ in AUTOCOMPLETE_FIELD_MAP:
            autocomplete_fields = AUTOCOMPLETE_FIELD_MAP[func.__name__]
            for field_name in kwargs:
                if field_name in autocomplete_fields:
                    auto_fn_name = autocomplete_fields[field_name]
                    auto_fn = AUTOCOMPLETE_FUNC_MAP[auto_fn_name]
                    selected_value = kwargs[field_name]
                    auto_options = auto_fn(ctx)
                    validated_value = validate_autocomplete(selected_value, auto_options)
                    kwargs[field_name] = validated_value
                add_to_cache(userid=str(ctx.author_id),
                             func_name=ctx._command_name,
                             opt_name=field_name,
                             opt_value=kwargs[field_name])
        await func(ctx, *args, **kwargs)
    return wrapper

def autocomplete_handler(use_cache: bool = True):
    def decorator(func: Callable):
        AUTOCOMPLETE_FUNC_MAP[func.__name__] = func

        @wraps(func)
        @autocomplete_lock_handler
        async def wrapper(ctx: AutocompleteContext):
            user_input = ctx.input_text
            raw_options = func(ctx)
            # Apply the user's input to limit the options.
            choices = autocomplete_filter(raw_options, user_input)
            if use_cache:
                # Look for a cached option from a previous use of this command.
                cached_value = find_in_cache(userid=str(ctx.author_id),
                                             func_name=ctx._command_name,
                                             opt_name=str(ctx.focussed_option.name))
                if cached_value is not None:
                    matching_option = None
                    # Find the option with the matching value and move it to the
                    # front of the options list.
                    for i, choice in enumerate(choices):
                        if choice["value"] == cached_value:
                            matching_option = choices.pop(i)
                            break
                    if matching_option is not None:
                        choices = [matching_option] + choices
            # Pare the list down to 25 options.
            choices = autocomplete_limit(choices)
            await ctx.send(choices=choices)
        return wrapper
    return decorator

def autocomplete_field(slash_fn: SlashCommand, field: str):
    def decorator(func: Callable):
        fn_name = slash_fn.callback.__name__
        if fn_name not in AUTOCOMPLETE_FIELD_MAP:
            AUTOCOMPLETE_FIELD_MAP[fn_name] = {}
        AUTOCOMPLETE_FIELD_MAP[fn_name][field] = func.__name__

        @wraps(func)
        @slash_fn.autocomplete(field)
        async def wrapper(ctx: AutocompleteContext):
            await func(ctx)
        return wrapper
    return decorator

def sanitize_match_word(match_word: str) -> str:
    """Sanitizes a match_words value for an autocomplete."""
    remove_chars = "()\"'"
    word = match_word.lower().replace("é","e")
    for char in remove_chars:
        word = word.replace(char,"")
    return word

def autocomplete_filter(option_list: list[dict], user_input: str) -> list[dict]:
    """
    Function to filter a list of autocomplete options.
    
    Args:
        option_list (list[dict]): A full list of possible options for
        the autocomplete. Each option MUST be a dict with the following
        fields:
            name - The display string to be shown to the user.
            value - The actual value associated with the option.
            match_words - A list of strings that we want to try comparing
                to the user's input so far. (For example, it could be
                ["Galarian", "Meowth"]).
        user_input (str): The user's input so far.

    Returns:
        filtered_options: A list of options that passed the filter. Each
        option is a dict with just "name" and "value" so it can be
        directly returned as the autocomplete options.
    """
    filtered_options = []
    for option in option_list:
        addOption = False
        if not user_input:
            addOption = True
        else:
            for word in option["match_words"] + [option["name"]]:
                match_word = sanitize_match_word(word)
                if match_word.startswith(user_input.lower()):
                    addOption = True
                    break
        if addOption:
            filtered_options.append({
                "name": option["name"],
                "value": option["value"]
            })
    return filtered_options

def autocomplete_limit(option_list: list[dict]) -> list[dict]:
    """Function to truncate a list of autocomplete options to 25, the Discord limit.
    Also limits the length of each item to 100 characters.
    """
    if len(option_list) > 25:
        option_list = option_list[:24]
        option_list.append({
            "name": "Some options not shown. Try typing to refine your search.",
            "value": ""
        })
    for option in option_list:
        if len(option["name"]) > 100:
            option["name"] = option["name"][:97] + "..."
    return option_list

def validate_autocomplete(selected_value: str, all_options: list[dict]) -> str:
    """Confirm that the selected value exists, or try to replace it."""
    replacement_value = None
    for result in all_options:
        # If the provided value matches the value in this
        # result, it's valid, so return it.
        if selected_value == result["value"]:
            return selected_value
        # If the provided value matches the name in this
        # result, use the corresponding value as a potential
        # replacement.
        if selected_value == result["name"]:
            replacement_value = result["value"]
            break
    # If we didn't find the value in our list, but we found a
    # name that matches the provided value, use the candidate
    # value.
    if replacement_value:
        return replacement_value
    # Otherwise, return the original value, which will likely break.
    # But in this case, it wasn't due to the common autocomplete bug.
    # It was just a bad value, which we can't do anything about.
    return selected_value
