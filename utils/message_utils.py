from interactions import (ActionRow, BaseComponent, BaseContext, ComponentContext, ContextMenuContext,
                          ModalContext, Embed, File, spread_to_rows)
from enums.messages import ReturnField, CardType

CONTENT_CHAR_LIMIT = 2000
COMPONENT_LIMIT = 25
EMBED_LIMIT = 10
EMBED_LENGTH_LIMIT = 6000

class DiscordMessageException(Exception):
    pass

ordinal = {1: 'first', 2: 'second', 3: 'third', 4: 'fourth',
           5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth', 9: 'ninth'}

class PlayerMessage:
    def __init__(self,
                 *,
                 playerId: str = "",
                 playerMessage: str = "",
                 playerComponents: list[BaseComponent] = None,
                 playerEmbeds: list[Embed] = None):
        self.playerId = playerId
        self.playerMessage = playerMessage
        self.playerComponents = playerComponents if playerComponents else None
        self.playerEmbeds = playerEmbeds if playerEmbeds else None

class MessageContents:
    def __init__(self,
                 *,
                 content: str = "",
                 components: list[BaseComponent] | list[ActionRow] = None,
                 embeds: list[Embed] = None,
                 file: File = None):
        self.content = content
        self.components = components if components else []
        self.embeds = embeds if embeds else []
        self.file = file

def _hasEditOrigin(ctx: BaseContext):
    return (isinstance(ctx, ContextMenuContext) or
            isinstance(ctx, ComponentContext) or
            isinstance(ctx, ModalContext))

async def defer(ctx: BaseContext, ephemeral: bool = True):
    if _hasEditOrigin(ctx):
        edit_origin = not not ctx.message
        ephemeral_final = not edit_origin and ephemeral
        await ctx.defer(ephemeral=ephemeral_final, edit_origin=edit_origin)
    else:
        await ctx.defer(ephemeral=ephemeral)

async def send_message(send_object,
                       content: str = "",
                       *,
                       components: list[BaseComponent] | list[ActionRow] = [],
                       embeds: Embed | list[Embed] = [],
                       file: File = None,
                       ephemeral: bool = True):
    """Send a message to a context object. If the message is too
    large for one Discord message, split it into multiple messages
    as appropriate.

    The one exception is components. This function will reject any
    attempt to send more than 25 buttons in one message. We cannot
    split those across multiple messages, for technical reasons.
    """
    # Determine the number of components.
    total_components = 0
    for component in components:
        if isinstance(component, ActionRow):
            total_components += len(component.components)
        else:
            total_components += 1
    if total_components > COMPONENT_LIMIT:
        raise DiscordMessageException(f"Message has a total of {total_components} components. "
                                      f"The limit is {COMPONENT_LIMIT} components. These cannot "
                                      "be spread across multiple messages.")

    # Split the content into groups.
    content_groups = []
    if len(content) > CONTENT_CHAR_LIMIT:
        # Split the content into lines, and add them to groups
        # to keep each group under 2000 characters.
        content_lines = content.split("\n")
        current_content = ""
        for line in content_lines:
            if len(current_content) + len(line) + 1 <= CONTENT_CHAR_LIMIT:
                current_content += f"{line}\n"
            else:
                content_groups.append(current_content)
                current_content = f"{line}\n"
        # Add the last group.
        content_groups.append(current_content)
    else:
        content_groups = [content]

    # Split the embeds into groups.
    embed_groups = []
    if isinstance(embeds, Embed):
        embed_groups = [embeds]
    else:
        # Split the embeds into groups of ten, or into groups of
        # total length 6000 or less.
        current_length = 0
        current_index = 0
        current_group = []
        while current_index < len(embeds):
            current_group = []
            while len(current_group) < 10:
                current_embed = embeds[current_index]
                current_length += len(current_embed)
                if current_length > EMBED_LENGTH_LIMIT:
                    if len(current_group) == 0:
                        raise DiscordMessageException("Individual embed is larger than 6000 characters.")
                    embed_groups.append(current_group)
                    current_group = []
                    current_length = 0
                    break
                else:
                    current_group.append(current_embed)
                    current_index += 1
                    if current_index >= len(embeds):
                        break
                if len(current_group) >= 10:
                    embed_groups.append(current_group)
                    current_group = []
                    current_length = 0
                    break
        if current_group:
            embed_groups.append(current_group)

    # Group all of our message information into messages.
    messages: list[MessageContents] = []
    current_message = MessageContents()
    # Start by creating messages of only content, if we have more than
    # one content group. Do this for every message group except the last.
    if content_groups:
        if len(content_groups) > 1:
            for content_group in content_groups[:-1]:
                messages.append(MessageContents(content=content_group))
        current_message.content = content_groups[-1]

    # If we have any embeds, start assigning them next.
    if embed_groups:
        current_message.embeds = embed_groups[0]
        # If there are more embeds, append the current message and
        # start making more messages.
        if len(embed_groups) > 1:
            messages.append(current_message)
            current_message = MessageContents()
            for embed_group in embed_groups[1:-1]:
                messages.append(MessageContents(embeds=embed_group))
            # Set the new current message to the last group of embeds.
            current_message = MessageContents(embeds=embed_groups[-1])

    # If we have any components, assign those.
    if components:
        flattened_components = []
        for comp in components:
            if isinstance(comp, ActionRow):
                for button in comp.components:
                    flattened_components.append(button)
            else:
                flattened_components.append(comp)
        current_message.components = spread_to_rows(*flattened_components)
    # Lastly, if we have a file, assign it.
    if file:
        current_message.file = file
    # Add this last message to the list.
    messages.append(current_message)

    # Now send all of the messages.
    for message in messages:
        # If we are sending these to a BaseContext object, apply the
        # ephemeral value.
        if isinstance(send_object, BaseContext):
            await send_object.send(content=message.content,
                                   components=message.components,
                                   embeds=message.embeds,
                                   file=message.file,
                                   ephemeral=ephemeral)
        else:
            await send_object.send(content=message.content,
                                   components=message.components,
                                   embeds=message.embeds,
                                   file=file)

def error_embed(message: str) -> dict:
    embed = Embed(title="Error",
                  description=message,
                  color=CardType.Error)
    embed.set_thumbnail("https://tse1.mm.bing.net/th/id/OIP."
                        "LMDVPwMTFGpnqJI7U3msywHaHL?r=0&rs=1&pid=ImgDetMain&o=7&rm=3")
    return {ReturnField.Embeds: embed}

def unreachable_code_embed() -> dict:
    return error_embed("This is awkward. You're not supposed to see this message. Please contact the bot team "
                       "and let them know how you got here.")

class unreachableCodeException(Exception):
    pass

def format_list_with_and(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    all_but_one = ", ".join(items[:-1])
    return f"{all_but_one} and {items[-1]}"

def clean_and_split(text: str) -> list[str]:
    clean_text = ''.join(char for char in text if char.isalnum() or char.isspace())
    return clean_text.split()

def set_typed_items_to_string(items: list[str], itemType: set, notItemType: set = set()) -> str: # Receives the player's inventory, a set of desired items and undesired items to display
    typedItemList = []
    typedItemString = ' '
    if not items: # If the list is empty
        return typedItemString
    else:
        for currentItem in items: # for every currentItem in the items list
            currentItemSet = set(currentItem.types)
            if currentItemSet.isdisjoint(notItemType) == True: # if these two sets have nothing in common
                if currentItemSet.isdisjoint(itemType) == False: # if these two sets have something in common
                    typedItemList.append(currentItem.getInventoryString())
            
    if (typedItemList):
        typedItemString = ", ".join(typedItemList) # Concatenate everything in the list in that format
    return f"{typedItemString}"

def items2string(items: list, compressed: bool = False) -> str:
    if len(items) == 0:
        return ''
    if len(items) == 1:
        item = items[0]
        if compressed:
            return f"{item.quantity}x{item.displayName}"
        else:
            return f"{item.displayName} ({item.quantity})"
    else:
        if compressed:
            items_str = [f"{item.quantity}x{item.displayName}" for item in items]
            msg = ', '.join(items_str)
        else:
            items_str = [f"{item.displayName} ({item.quantity})" for item in items]
            final_item = items_str[-1]
            first_items = items_str[:-1]
            msg = ', '.join(first_items) + ' and ' + final_item
    return msg
