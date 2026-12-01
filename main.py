from interactions import (AutocompleteContext, BaseContext, Client, ComponentContext, component_callback, ContextType,
                          Intents, InteractionContext, ModalContext, listen, OptionType, slash_option, Embed,
                          SlashCommand, SlashCommandChoice, SlashContext, check, is_owner, Attachment)
from interactions.client.errors import HTTPException


from commands.register import register_backend, finalize_registration, cancel_registration, starters4autocomplete
from commands.card import trainer_card_backend, summary_backend
from commands.shopping import shop_backend, shopInventory4autocomplete
from commands.turn_in_starter import turn_in_starter_backend
from commands.user_updates import (nickname_backend, sprite_override_backend, my_actions_backend, players_backend,
                                   change_portrait_backend, action_history_backend, party4autocomplete,
                                   currentparty4autocomplete, currentpokemon4autocomplete, showdown_name_backend)
from commands.battle_management import (battle_backend, respond_backend, cancel_backend, cancel_rated_backend,
                                        report_results_backend, close_rated_signups_backend, leader_rated_input_backend,
                                        trainers4autocomplete, mybattles4autocomplete, reset_rated_signups_backend)
from commands.catch import (catch_backend, catch_confirmed, catch_select_slot, catch_select_specialization, catch_status_backend,
                            catchablepokemon4autocomplete, catchesinprogress4autocomplete, pokeballs4autocomplete,
                            catch_evolution_selected, catch_evo_levels_selected, bug_contest_history_backend)
from commands.challenge import (challenge_backend, complete_gym_challenge_backend, gymchallengers4autocomplete,
                                plushies4autocomplete, challenge_confirmed, override_challenge_limit_backend)
from commands.craft import craft_backend, available_crafts4autocomplete, mats_in_this_craft4autocomplete
from commands.daycare import daycare_backend
from commands.evolve import evolve_backend, evolve_chosen_evolution
from commands.excavate import (excavate_backend, excavate_confirmed, excavate_evo_levels_selected, excavate_evolution_selected, excavate_pokemon_selected,
                               excavate_slot_selected, excavate_specialization_selected, fossil_exchange_backend, fossileventitems4autocomplete)
from commands.files import download_state_file_backend, update_player_file_backend, update_state_file_backend
from commands.heart_scale import heart_scale_backend, heartscalemoves4autocomplete
from commands.informative import leaderboard_backend, get_user_json, get_all_challenges, commands_backend, get_user_name
from commands.lock import lock_all_caches_backend, lock_file_backend, lock_player_backend, lock_all_players_backend, lockedfiles4autocomplete, lockedplayers4autocomplete
from commands.move import move_backend, movedestinations4autocomplete
from commands.inventory import inventory_display, mycards_backend
from commands.investigate import investigate_backend, investigate_confirmed, investigate_remove_item
from commands.party_management import box_backend, boxedpokemon4autocomplete, release_backend, release_confirmed, unboxedpokemon4autocomplete
from commands.pokedex import allpokemon4autocomplete, pokedex_backend
from commands.restore import restore_backend, restore_slot_selected, restore_specialization_selected, restoreItems4autocomplete
from commands.reward import (professionLv2_reward_backend, thirdBadge_reward_backend, first_stages4autocomplete,
                             profession2_prizes4autocomplete)
from commands.search import search_backend, search_confirmed, search_remove_item
from commands.study import study_backend, opponents_this_turn4autocomplete
from commands.survey import (fishing_backend, fishing_confirmed, fishingtiles4autocomplete, survey_backend, survey_confirmed,
                             surveylist_backend, foundTerrains4autocomplete, haul_backend, haul_confirmed, gyarados4autocomplete,
                             resolve_gyarados_backend)
from commands.tasks import (turn_in_task_backend, create_survey_search_task_backend, create_catch_task_backend,
                            create_craft_task_backend, availableTasks4autocomplete, allOwnedPokemon4autocomplete,
                            allItems4autocomplete, allTiles4autocomplete, allTerrains4autocomplete,
                            create_speciesCatch_task_backend, turn_in_task_confirmed, lab_journal_backend)
from commands.team_break import (open_pack_backend, promotion_duel_backend, complete_promotion_duel_backend,
                                 view_card_backend, breakchallengers4autocomplete, ownedCards4autocomplete,
                                 refund_gimmick_cards_backend, sell_card_backend, ultra_expedition_backend,
                                 ultra_expedition_confirmed, complete_ultra_expedition_backend,
                                 ultraExpeditions4autocomplete, executive_perk_backend, ultrabeast_reward_backend,
                                 move_ultra_beasts_backend, ubLocations4autocomplete)
from commands.trade import (trade_item_backend, trade_item_confirmed, trade_money_backend, trade_money_confirmed, trade_pokemon_backend,
                            trade_pokemon_confirmed, receive_pokemon_backend, receive_pokemon_confirmed, receive_pokemon_rejected,
                            tradeableitems4autocomplete, trade_card_backend, trade_card_confirmed, tradeablecards4autocomplete,
                            receivedtrades4autocomplete, tradeablepkmn4autocomplete)
from commands.transit import transit_backend, transit_destinations4autocomplete
from commands.turnend import endturn_backend, endturn_confirmed, summer_backend, summer_confirmed
from commands.undo import undo_backend, undo_confirmed
from commands.use_item import consumables4autocomplete, tms4autocomplete, use_consumable_backend, use_tm_backend
from commands.voucher import voucher_backend, vouchers4autocomplete, voucher_rewards4autocomplete
from commands.wallet import wallet_display
from commands.choose_second_specialization import choose_second_specialization
from commands.choose_ace import choose_ace, eligible_ace_pokemon_autocomplete
from commands.choose_hotshot import choose_hotshot, eligible_hotshot_pokemon_autocomplete
from coreclasses.GameState import GameState
from coreclasses.Tile import Tile
from data_private import (gm_userid, cogm_userids, private_bot_token, leader_alerts_channel, leader_userids_dict,
                          gm_alerts_channel, announcements_channel, lab_assistant_alerts_channel, players_role,
                          backup_admin_userids, developer_ids, break_admin_alerts_channel, break_admin_userids,
                          spreadsheeters)
from enums.battle import BattleType
from enums.items import Badge, Plushie, Shop
from enums.messages import CardType, ReturnField
from enums.player import Start, JsonType
from enums.pokemon import EnergyType
from enums.task import TaskType, TaskDifficulty
from enums.world import Terrain
from info.state_files import ALL_STATE_FILES
from info.world import Cities
from utils.autocomplete import autocomplete_field, autocomplete_handler
from utils.command import command_handler
from utils.confirmation import confirmation_message_callback
from utils.easy_button import easy_button_callback
from utils.ez_modal import easy_modal_callback
from utils.hooks import handleHookButtonCallback, hookCallbackRegex
from utils.message_utils import send_message
from utils.registry import PlayerRegistry
from utils.startup import initialize_caches, startup_cleanup, loadWorldData, populateShops, registerHooks

bot = Client(intents=Intents.DEFAULT)

# Listeners

@listen()
async def on_ready():
    print("Ready")
    print(f"This bot is owned by {bot.owner}")

# Slash Commands

dtd = SlashCommand(
    name="dtd",
    description="Basic commands for interacting with the DTD bot.")

battle = SlashCommand(
    name="dtdbattle",
    description="Commands for managing battles.")

move = SlashCommand(
    name="dtdmove",
    description="Commands for movement.")

explore = SlashCommand(
    name="dtdexplore",
    description="Commands for exploring.")

trade = SlashCommand(
    name="dtdtrade",
    description="Commands for trading.")

shop = SlashCommand(
    name="dtdshop",
    description="Commands for shopping.")

info = SlashCommand(
    name="dtdinfo",
    description="Commands for getting information.")

team = SlashCommand(
    name="dtdteam",
    description="Commands for team management.")

contest = SlashCommand(
    name="dtdcontest",
    description="Commands for contests.")

botcmd = SlashCommand(
    name="dtdbot",
    description="Commands for bot management.")

base_admin_command = SlashCommand(
    name="dtdadmin",
    description="Admin commands for interacting with the DTD bot.")

tasks_admin = SlashCommand(
    name="dtdtasksadmin",
    description="Admin commands for creating tasks.")


def is_admin():
    """This command may only be ran by an admin."""

    async def check(ctx: BaseContext) -> bool:
        return (ctx.author_id in cogm_userids
                or ctx.author_id == gm_userid
                or ctx.author_id in backup_admin_userids)

    return check


def is_gym_leader():
    """This command may only be ran by an admin or Gym Leader."""

    async def check(ctx: BaseContext) -> bool:
        return (ctx.author_id in list(leader_userids_dict.values()) or
                ctx.author_id in cogm_userids or
                ctx.author_id in backup_admin_userids or
                ctx.author_id == gm_userid)

    return check


def is_break_admin():
    """This command may only be ran by an admin or Break Admin."""

    async def check(ctx: BaseContext) -> bool:
        return (ctx.author_id in break_admin_userids or
                ctx.author_id in cogm_userids or
                ctx.author_id in backup_admin_userids or
                ctx.author_id == gm_userid)

    return check


def is_developer():
    """This command may only be ran by a developer or admin."""

    async def check(ctx: BaseContext) -> bool:
        return (ctx.author_id in cogm_userids
                or ctx.author_id == gm_userid
                or ctx.author_id in backup_admin_userids
                or ctx.author_id in developer_ids)

    return check


def is_contributor():
    """This command may only be ran by a developer, gym leader, break admin, or game admin."""

    async def check(ctx: BaseContext) -> bool:
        return (ctx.author_id in cogm_userids
                or ctx.author_id == gm_userid
                or ctx.author_id in backup_admin_userids
                or ctx.author_id in developer_ids
                or ctx.author_id in list(leader_userids_dict.values())
                or ctx.author_id in break_admin_userids)
      
    return check


def is_member_of(*player_groups: list[int]):
    """This command may only be run by a member of any of the provided groups."""

    async def check(ctx: BaseContext) -> bool:
        all_groups = player_groups
        for player_group in all_groups:
            if ctx.author_id in player_group:
                return True
        return False

    return check


async def process_return_fields(ctx: InteractionContext, return_fields: dict, ephemeral=True):
    # If a modal is present, we cannot send any other messages
    # back to the player.
    if ReturnField.Modal in return_fields:
        await ctx.send_modal(modal=return_fields[ReturnField.Modal])
        return

    if ReturnField.OtherPlayerMessages in return_fields:
        playerMessages = return_fields[ReturnField.OtherPlayerMessages]
        for message in playerMessages:
            player_object = await bot.fetch_user(message.playerId)
            try:
                await player_object.send(content=message.playerMessage,
                                        components=message.playerComponents,
                                        embeds=message.playerEmbeds)
            except HTTPException as e:
                print(f"Could not send message to player with ID {message.playerId}.")
                print(str(e))
        
    if ReturnField.AdminMessages in return_fields:
        adminMessages = return_fields[ReturnField.AdminMessages]
        channel = bot.get_channel(gm_alerts_channel)
        for message in adminMessages:
            await channel.send(content=message.playerMessage,
                               components=message.playerComponents,
                               embeds=message.playerEmbeds)

    if ReturnField.Announcement in return_fields:
        announcements = return_fields[ReturnField.Announcement]
        channel = bot.get_channel(announcements_channel)
        if isinstance(announcements, list):
            for announcement in announcements:
                await channel.send(content=announcement.playerMessage,
                                   components=announcement.playerComponents,
                                   embeds=announcement.playerEmbeds)
        else:
            await channel.send(content=announcements.playerMessage,
                               components=announcements.playerComponents,
                               embeds=announcements.playerEmbeds)
            
    if ReturnField.LeaderMessages in return_fields:
        leaderMessages = return_fields[ReturnField.LeaderMessages]
        channel = bot.get_channel(leader_alerts_channel)
        for message in leaderMessages:
            await channel.send(content=message.playerMessage,
                               components=message.playerComponents,
                               embeds=message.playerEmbeds)

    if ReturnField.BreakAdminMessages in return_fields:
        breakAdminMessages = return_fields[ReturnField.BreakAdminMessages]
        channel = bot.get_channel(break_admin_alerts_channel)
        for message in breakAdminMessages:
            await channel.send(content=message.playerMessage,
                               components=message.playerComponents,
                               embeds=message.playerEmbeds)

    if ReturnField.LabAssistantMessages in return_fields:
        labAssistantMessages = return_fields[ReturnField.LabAssistantMessages]
        channel = bot.get_channel(lab_assistant_alerts_channel)
        for message in labAssistantMessages:
            await channel.send(content=message.playerMessage,
                               components=message.playerComponents,
                               embeds=message.playerEmbeds)

    defaultMessage = ""
    defaultComponents = []
    defaultEmbeds = []
    defaultFile = None
    if (ReturnField.PreserveLastMessage in return_fields and
        return_fields[ReturnField.PreserveLastMessage]):
        defaultMessage = None
        defaultComponents = None
        defaultEmbeds = None
    message = (return_fields[ReturnField.Message]
               if ReturnField.Message in return_fields
               else defaultMessage)
    components = (return_fields[ReturnField.Components]
                  if ReturnField.Components in return_fields
                  else defaultComponents)
    embeds = (return_fields[ReturnField.Embeds]
              if ReturnField.Embeds in return_fields
              else defaultEmbeds)
    file = (return_fields[ReturnField.File]
            if ReturnField.File in return_fields
            else defaultFile)

    await send_message(ctx,
                       content=message,
                       components=components,
                       embeds=embeds,
                       file=file,
                       ephemeral=ephemeral)


# -------------------------------------------------------------------------------------------------------------------- #
"""register"""


@dtd.subcommand(sub_cmd_name="register",
                sub_cmd_description="Register your character for Destined to Defend!")
@slash_option(name="player_name", description="What is your character's name?",
              opt_type=OptionType.STRING, required=True, max_length=79)
@slash_option(name="start", description="How will your character start their journey? "
                                       "Please select one from the list in the guide.",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name=start.name, value=start.value) for start in Start])
@slash_option(name="city", description="Which city will your trainer begin their journey in?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name=f"{n} ({c})", value=c) for c, n in Cities.items()])
@slash_option(name="first_type", description="Trainers in Laurum have two type specializations. "
                                             "What will be your first?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name=type.name, value=type.name) for type in EnergyType])
@slash_option(name="starter", description="What kind of pokemon is your starter?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="second_type", description="(Gym Trainers only) If necessary, declare your second type.",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name=type.name, value=type.name) for type in EnergyType])
@slash_option(name="second_starter", description="(Gym Trainers only) What kind of pokemon is your other starter?",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@command_handler
async def register_fn(ctx: SlashContext, player_name: str, start: str, city: str, first_type: str, starter: str,
                      second_type: str =None, second_starter: str =None):

    await ctx.defer(ephemeral=True)

    first_type = EnergyType(first_type)
    if second_type:
        second_type = EnergyType(second_type)

    # Start the registration process
    return_fields = register_backend(user_id=str(ctx.author_id),
                                     user_name=f"{ctx.user.global_name} - {ctx.user.username}",
                                     player_name=player_name,
                                     start=Start(start),
                                     start_coords=city,
                                     first_type=first_type,
                                     starter=starter,
                                     second_type=second_type,
                                     second_starter=second_starter)

    # Send a success message to the user
    await process_return_fields(ctx, return_fields)


# This function is called when a user confirms their registration.
@component_callback("registration_confirm")
@command_handler
async def reg_confirm_callback(ctx: ComponentContext):
    await ctx.defer(edit_origin=True)
    return_fields = finalize_registration(user_id=str(ctx.author_id),
                                          user_name=f"{ctx.user.global_name} - {ctx.user.username}")
    # Assign the Players role to this user in Discord.
    member = ctx.member
    if not not member:
        await member.add_role(players_role)
    else:
        errMessage = ("Due to a bug outside of our control, you could "
                      "not be assigned the `DtD Players` role automatically. "
                      "Please ask an admin to assign you this role.")
        return_fields[ReturnField.Message] = errMessage
    await process_return_fields(ctx, return_fields)


# This function is called when a user cancels their registration.
@component_callback("registration_cancel")
@command_handler
async def reg_cancel_callback(ctx: ComponentContext):
    await ctx.defer(edit_origin=True)
    return_fields = cancel_registration(str(ctx.author_id))
    await process_return_fields(ctx, return_fields)

# -------------------------------------------------------------------------------------------------------------------- #
"""add_second_specialization"""

@dtd.subcommand(sub_cmd_name="add_second_specialization",
                sub_cmd_description="Choose a second type specialization for your character!")
@slash_option(name="second_type", description="What Type of energy calls to you?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name=type.name, value=type.name) for type in EnergyType])

@command_handler
async def second_specialization(ctx: SlashContext, second_type: str):
    await ctx.defer(ephemeral=True)
    return_fields = choose_second_specialization(userid=str(ctx.author_id), second_type=second_type)
    await process_return_fields(ctx, return_fields)

# -------------------------------------------------------------------------------------------------------------------- #
"choose_ace_pokemon"

@team.subcommand(sub_cmd_name="choose_ace_pokemon",
                sub_cmd_description="Choose a pokémon to be your ace pokémon!")
@slash_option(name="pokemon", description="Which pokémon will be your ace?",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def choose_ace_pokemon(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = choose_ace(userid=str(ctx.author_id), pokemonid=pokemon)

    await process_return_fields(ctx, return_fields)

# -------------------------------------------------------------------------------------------------------------------- #

"choose_hotshot_pokemon"

@team.subcommand(sub_cmd_name="choose_hotshot_pokemon",
                sub_cmd_description="Choose a pokémon to be your hotshot pokémon! (Ace Rank 7 or above)")
@slash_option(name="pokemon", description="Which pokémon will be your hotshot?",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def choose_hotshot_pokemon(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = choose_hotshot(userid=str(ctx.author_id), pokemonid=pokemon)

    await process_return_fields(ctx, return_fields)

# -------------------------------------------------------------------------------------------------------------------- #
"""card"""


@dtd.subcommand(sub_cmd_name="card",
                sub_cmd_description="Generate your trainer card. Only you will be able to see it.")
@command_handler
async def trainer_card(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = trainer_card_backend(userid=str(ctx.author_id), card_type=CardType.Trainer)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""professioncard"""


@dtd.subcommand(sub_cmd_name="professioncard",
                sub_cmd_description="Generate your profession card. Only you will be able to see it.")
@command_handler
async def profession_card(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = trainer_card_backend(userid=str(ctx.author_id), card_type=CardType.Profession)

    await process_return_fields(ctx, return_fields)


# # -------------------------------------------------------------------------------------------------------------------- #
"""battlecard"""


@dtd.subcommand(sub_cmd_name="battlecard",
                sub_cmd_description="Generate your battle card. Only you will be able to see it.")
@command_handler
async def battle_card(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = trainer_card_backend(userid=str(ctx.author_id), card_type=CardType.Battle)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""wallet"""
@dtd.subcommand(sub_cmd_name="wallet",
                sub_cmd_description="Check your wallet.")
@command_handler
async def wallet(ctx: SlashContext):
    await ctx.defer(ephemeral=True)
    return_fields = wallet_display(userid=str(ctx.author_id))
    await process_return_fields(ctx, return_fields  )

# -------------------------------------------------------------------------------------------------------------------- #

"""inventory"""

@dtd.subcommand(sub_cmd_name="inventory",
                sub_cmd_description="Check your inventory.")
@command_handler
async def inventory(ctx: SlashContext):
    await ctx.defer(ephemeral=True)
    return_fields = inventory_display(userid=str(ctx.author_id))
    await process_return_fields(ctx, return_fields  )


# -------------------------------------------------------------------------------------------------------------------- #
"""actions"""


@dtd.subcommand(sub_cmd_name="actions",
                sub_cmd_description="Check what actions you've taken so far this turn")
@command_handler
async def actions(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = my_actions_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields, ephemeral=True)


# -------------------------------------------------------------------------------------------------------------------- #
"""action_history"""


@dtd.subcommand(sub_cmd_name="action_history",
                sub_cmd_description="Check all the actions you've ever taken (warning: huge block of text)")
@slash_option(name="turn", description="Which turn would you like to see your actions for?",
              opt_type=OptionType.INTEGER, required=True)
@command_handler
async def action_history(ctx: SlashContext, turn: int):
    await ctx.defer(ephemeral=True)

    return_fields = action_history_backend(userid=str(ctx.author_id),
                                           turn=turn)

    await process_return_fields(ctx, return_fields, ephemeral=True)


# -------------------------------------------------------------------------------------------------------------------- #
"""peek"""


@botcmd.subcommand(sub_cmd_name="peek",
                sub_cmd_description="Spy on your subjects")
@slash_option(name="player", description="Who are we taking a peek at?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="info_type", description="What would you like to see?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name='Trainer Card', value='trainercard'),
                       SlashCommandChoice(name='Battle Card', value='battlecard'),
                       SlashCommandChoice(name='Profession Card', value='professioncard'),
                       SlashCommandChoice(name='Trading Cards', value='tcg'),
                       SlashCommandChoice(name='Actions', value='actions'),
                       SlashCommandChoice(name='Action History', value='actionHistory'),
                       SlashCommandChoice(name='Inventory', value='inventory'),
                       SlashCommandChoice(name='Wallet', value='wallet'),
                       SlashCommandChoice(name='Player JSON', value='baseJson'),
                       SlashCommandChoice(name='Current Player JSON', value='currentJson'),
                       SlashCommandChoice(name='Action History JSON', value='actionHistoryJson')])
@check(is_member_of(developer_ids, cogm_userids, list(leader_userids_dict.values()), backup_admin_userids,
                    [gm_userid], spreadsheeters, break_admin_userids))
@command_handler
async def peek(ctx: SlashContext, player: str, info_type: str):
    await ctx.defer(ephemeral=True)

    if info_type == 'trainercard':
        return_fields = trainer_card_backend(userid=player, card_type=CardType.Trainer)
    elif info_type == 'battlecard':
        return_fields = trainer_card_backend(userid=player, card_type=CardType.Battle)
    elif info_type == 'professioncard':
        return_fields = trainer_card_backend(userid=player, card_type=CardType.Profession)
    elif info_type == 'tcg':
        return_fields = mycards_backend(userid=player)
    elif info_type == 'actions':
        return_fields = my_actions_backend(userid=player)
    elif info_type == 'actionHistory':
        return_fields = action_history_backend(userid=player,fullHistory=True)
    elif info_type == 'inventory':
        return_fields = inventory_display(userid=player)
    elif info_type == 'wallet':
        return_fields = wallet_display(userid=player)
    elif info_type == 'baseJson':
        return_fields = get_user_json(userid=player, type=JsonType.BasePlayer)
    elif info_type == 'currentJson':
        return_fields = get_user_json(userid=player, type=JsonType.CurrentPlayer)
    elif info_type == 'actionHistoryJson':
        return_fields = get_user_json(userid=player, type=JsonType.ActionHistory)
    else:
        return_fields = {ReturnField.Message: "Something weird has happened. Contact a bot dev"}

    await process_return_fields(ctx, return_fields, ephemeral=True)


# -------------------------------------------------------------------------------------------------------------------- #
"""print"""


@dtd.subcommand(sub_cmd_name="print",
                sub_cmd_description="Make a permanent copy of your DtD information")
@slash_option(name="info", description="What would you like to print? This will be seen by everyone; do not spam.",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name='Trainer Card', value='trainercard'),
                       SlashCommandChoice(name='Battle Card', value='battlecard'),
                       SlashCommandChoice(name='Profession Card', value='professioncard'),
                       SlashCommandChoice(name='Full Summary', value='fullsummary'),
                       SlashCommandChoice(name='Inventory', value='inventory'),
                       SlashCommandChoice(name='Wallet', value='wallet')])
@command_handler
async def summary(ctx: SlashContext, info: str):
    await ctx.defer(ephemeral=False)

    player = str(ctx.author_id)
    unsuccessful = False
    if info == 'trainercard':
        return_fields = summary_backend(userid=player, card_type=CardType.Trainer)
    elif info == 'battlecard':
        return_fields = summary_backend(userid=player, card_type=CardType.Battle)
    elif info == 'professioncard':
        return_fields = trainer_card_backend(userid=player, card_type=CardType.Profession)
        return_fields.pop(ReturnField.Message, None)
    elif info == 'fullsummary':
        return_fields = summary_backend(userid=player, card_type=CardType.Box)
    elif info == 'inventory':
        return_fields = inventory_display(userid=player)
        defaultEmbeds = []
        embeds = (return_fields[ReturnField.Embeds]
                  if ReturnField.Embeds in return_fields
                  else defaultEmbeds)
        if len(embeds) > 0:
            playername = get_user_name(userid=player)
            embeds[0].title = f"{playername}'s Inventory"
            return_fields[ReturnField.Embeds] = embeds
    elif info == 'wallet':
        return_fields = wallet_display(userid=player)
        defaultEmbeds = []
        embeds = (return_fields[ReturnField.Embeds]
                  if ReturnField.Embeds in return_fields
                  else defaultEmbeds)
        if len(embeds) > 0:
            playername = get_user_name(userid=player)
            embeds[0].title = f"{playername}'s Wallet"
            return_fields[ReturnField.Embeds] = embeds
    else:
        unsuccessful = True
        return_fields = {ReturnField.Message: "Something weird has happened. Contact a bot dev"}

    await process_return_fields(ctx, return_fields, ephemeral=unsuccessful)


# -------------------------------------------------------------------------------------------------------------------- #
"""players"""


@info.subcommand(sub_cmd_name="players",
                sub_cmd_description="Get information about your fellow adventurers")
@command_handler
async def players(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = players_backend()

    await process_return_fields(ctx, return_fields, ephemeral=True)


# -------------------------------------------------------------------------------------------------------------------- #
"""leaderboard"""


@battle.subcommand(sub_cmd_name="leaderboard",
                sub_cmd_description="Check the Ace leaderboard to see who's the acest of Aces")
@command_handler
async def leaderboard(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = leaderboard_backend()

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""commands"""


@info.subcommand(sub_cmd_name="commands",
                 sub_cmd_description="See all that Alexander can do!")
@command_handler
async def commands(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = commands_backend(ctx.bot.interaction_tree[0])

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""challenge_history"""


@base_admin_command.subcommand(sub_cmd_name="challenge_history",
                               sub_cmd_description="Check all the challenges that have ever happened")
@check(is_member_of(developer_ids, cogm_userids, list(leader_userids_dict.values()), backup_admin_userids,
       [gm_userid], spreadsheeters))
@command_handler
async def challenge_history(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = get_all_challenges()

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""showdown_name"""


@dtd.subcommand(sub_cmd_name="showdown_name",
                sub_cmd_description="Specify your username on Showdown.")
@slash_option(name="username", description="What is your Showdown username?",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def showdown_command(ctx: SlashContext, username):
    await ctx.defer(ephemeral=True)

    return_fields = showdown_name_backend(userid=str(ctx.author_id),
                                          showdownName=username)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""nickname"""


@team.subcommand(sub_cmd_name="nickname",
               sub_cmd_description="Give your pokemon a nickname!")
@slash_option(name="pokemon", description="Whose name will be changed?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="new_name", description="What should we call your partner from now on?",
              opt_type=OptionType.STRING, required=True, max_length=60)
@command_handler
async def nickname(ctx: SlashContext, pokemon, new_name):
    await ctx.defer(ephemeral=True)
    # Sanitize pokemon selection
    if pokemon not in [p['value'] for p in party4autocomplete(str(ctx.author_id))]:
        error = Embed(title="Something went wrong",
                      description='Please make sure you select one of the options offered in the `Pokemon` field.',
                      color=CardType.Trainer)
        await ctx.send(embeds=error, ephemeral=True)
        return

    return_fields = nickname_backend(userid=str(ctx.author_id), pokemon_id=pokemon, new_name=new_name)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""sprite_override"""


@team.subcommand(sub_cmd_name="sprite_override",
               sub_cmd_description="Change your pokemon's sprite!")
@slash_option(name="pokemon", description="Whose sprite will be changed?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="image_url", description="Please input a url that points to the desired sprite.",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def sprite_override(ctx: SlashContext, pokemon: str, image_url: str):
    await ctx.defer(ephemeral=True)
    # Sanitize pokemon selection
    if pokemon not in [p['value'] for p in party4autocomplete(str(ctx.author_id))]:
        error = Embed(title="Something went wrong",
                      description='Please make sure you select one of the options offered in the `Pokemon` field.',
                      color=CardType.Trainer)
        await ctx.send(embeds=error, ephemeral=True)
        return

    return_fields = sprite_override_backend(userid=str(ctx.author_id), pokemon_id=pokemon, image_url=image_url)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""change_portrait"""


@dtd.subcommand(sub_cmd_name="change_portrait",
                sub_cmd_description="Change how you look")
@slash_option(name="image_url", description="Please input a url that points to the desired image.",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def change_portrait(ctx: SlashContext, image_url: str):
    await ctx.defer(ephemeral=True)

    return_fields = change_portrait_backend(userid=str(ctx.author_id), new_image=image_url)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""daycare"""


@team.subcommand(sub_cmd_name="daycare",
                sub_cmd_description="Level a pokemon up to your Bond Level for 1000 LP. Must be in a town")
@slash_option(name="pokemon", description="Which pokemon would you like to level up?",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def daycare(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = daycare_backend(userid=str(ctx.author_id), pokemonid=pokemon)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""turn_in_starter"""


@team.subcommand(sub_cmd_name="turn_in_starter",
                 sub_cmd_description="For Gym trainers: turn one of your starters in to a Gym that shares its typing")
@slash_option(name="pokemon", description="Which pokemon would you like to turn in?",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def turn_in_starter(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = turn_in_starter_backend(userid=str(ctx.author_id), pokemonid=pokemon)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""unrated"""


@battle.subcommand(sub_cmd_name="unrated",
                sub_cmd_description="Take on a fellow trainer on the casual")
@slash_option(name="opponent", description="Who will you be challenging to a battle?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def unrated(ctx: SlashContext, opponent: str):
    await ctx.defer(ephemeral=True)

    return_fields = battle_backend(battleType=BattleType.Unrated,
                                   senderId=str(ctx.author_id), opponentId=opponent)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""unrated_multi"""


@battle.subcommand(sub_cmd_name="unrated_multi",
                   sub_cmd_description="Challenge two other players -- and invite an ally to stand with you")
@slash_option(name="opponent", description="Who will you be challenging to a battle?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="opponent_two", description="Who else will you be challenging to a battle?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="ally", description="Who will you invite to be on your team?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def unrated_multi(ctx: SlashContext, opponent: str, ally: str, opponent_two: str):
    await ctx.defer(ephemeral=True)

    return_fields = battle_backend(battleType=BattleType.UnratedMulti,
                                   senderId=str(ctx.author_id), opponentId=opponent,
                                   allyId=ally, opponent2Id=opponent_two)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""duel"""


@battle.subcommand(sub_cmd_name="duel",
                   sub_cmd_description="Challenge a trainer to a duel played through the Pokemon TCG")
@slash_option(name="opponent", description="Who will you be challenging?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def duel(ctx: SlashContext, opponent: str):
    await ctx.defer(ephemeral=True)

    return_fields = battle_backend(battleType=BattleType.Duel, senderId=str(ctx.author_id), opponentId=opponent)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""skit"""


@battle.subcommand(sub_cmd_name="skit",
                   sub_cmd_description="Invite a trainer to do a skit played through the Pokemon TCG")
@slash_option(name="opponent", description="Who will you be inviting?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def skit(ctx: SlashContext, opponent: str):
    await ctx.defer(ephemeral=True)

    return_fields = battle_backend(battleType=BattleType.Skit, senderId=str(ctx.author_id), opponentId=opponent)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""rated"""


@battle.subcommand(sub_cmd_name="rated",
                   sub_cmd_description="Sign up for a rated battle! Matchups announced 24h after turn start")
@command_handler
async def rated(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = battle_backend(battleType=BattleType.Rated, senderId=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""respond"""


@battle.subcommand(sub_cmd_name="respond",
                   sub_cmd_description="Someone has challenged you to a battle. How will you respond?")
@slash_option(name="challenge", description="Which challenge will you be responding to?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="response", description="How will you respond?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Accept the challenge", value="True"),
                       SlashCommandChoice(name="Reject the challenge", value="False")])
@command_handler
async def respond(ctx: SlashContext, challenge: str, response: str):
    await ctx.defer(ephemeral=True)

    # Convert the response option to the right type.
    if response == 'True':
        response = True
    else:
        response = False

    return_fields = respond_backend(userid=str(ctx.author_id), battleId=challenge, accept=response)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""cancel"""


@battle.subcommand(sub_cmd_name="cancel",
                   sub_cmd_description="Cancel a battle. To cancel a rated battle, use /cancel_rated")
@slash_option(name="battle", description="Which battle would you like to cancel?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def cancel(ctx: SlashContext, battle: str):
    await ctx.defer(ephemeral=True)

    return_fields = cancel_backend(userid=str(ctx.author_id), battleId=battle)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""cancel_rated"""


@battle.subcommand(sub_cmd_name="cancel_rated",
                   sub_cmd_description="Cancel all your rated battles. Cannot be done after matchups are set")
@command_handler
async def cancel_rated(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = cancel_rated_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""report_result"""


@battle.subcommand(sub_cmd_name="report_result",
                   sub_cmd_description="Everyone please report who won. Rated battles: also report unfainted pokemon")
@slash_option(name="battle", description="Which challenge are you reporting on?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="win_loss", description="Is it so over? Or are we so back?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="I won", value="True"),
                       SlashCommandChoice(name="I lost", value="False")])
@slash_option(name="my_unfainted_pkmn", description="Rated battles: How many pokemon were left standing on your team?",
              opt_type=OptionType.INTEGER, required=False)
@slash_option(name="opp_unfainted_pkmn", description="Rated battles: How many pokemon were left standing "
                                                     "on your opponent's team?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def report_result(ctx: SlashContext, battle: str, win_loss: str,
                        my_unfainted_pkmn: int = None, opp_unfainted_pkmn: int = None):
    await ctx.defer(ephemeral=True)

    # Convert the win_loss option to the right type.
    if win_loss == 'True':
        win_loss = True
    else:
        win_loss = False

    return_fields = report_results_backend(userid=str(ctx.author_id), battleId=battle, won=win_loss,
                                           my_unfainted=my_unfainted_pkmn, opponent_unfainted=opp_unfainted_pkmn)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""study"""


@battle.subcommand(sub_cmd_name="study",
                   sub_cmd_description="Study an opponent you battled this turn to improve your battling ability")
@slash_option(name="opponent", description="Which of your opponents this turn do you want to study?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def study(ctx: SlashContext, opponent: str):
    await ctx.defer(ephemeral=True)

    return_fields = study_backend(userid=str(ctx.author_id), opponent=opponent)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""close_rated_signups"""


@base_admin_command.subcommand(sub_cmd_name="close_rated_signups",
                   sub_cmd_description="Close signups for rated battles, calculate matchups and announce them")
@command_handler
async def close_rated_signups(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = close_rated_signups_backend()

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""reset_rated_signups"""


@base_admin_command.subcommand(sub_cmd_name="reset_rated_signups",
                               sub_cmd_description="Close signups for rated battles, calculate matchups and announce them")
@command_handler
async def reset_rated_signups(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = reset_rated_signups_backend()

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""leader_ratedBattle_input"""


@base_admin_command.subcommand(sub_cmd_name="leader_ratedbattle_input",
                               sub_cmd_description="Input the result of a rated battle you participated in")
@slash_option(name="player_won", description="Did the player win?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Yes, the player won :)", value="True"),
                       SlashCommandChoice(name="No, I won :3", value="False")])
@slash_option(name="player_mons_left", description="How many pokemon were left unfeinted on the player's team (not your team)",
              opt_type=OptionType.INTEGER, required=True)
@command_handler
async def leader_ratedBattle_input(ctx: SlashContext, player_won: str, player_mons_left: int):
    await ctx.defer(ephemeral=True)

    # Convert the player_won option to the right type.
    if player_won == 'True':
        player_won = True
    else:
        player_won = False

    return_fields = leader_rated_input_backend(player_won=player_won, player_mons_left=player_mons_left)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""promotion_duel"""


@battle.subcommand(sub_cmd_name="promotion_duel",
                   sub_cmd_description="Take on a Break Admin in a battle for a promotion.")
@command_handler
async def promotion_duel(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = promotion_duel_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""complete_promotion_duel"""


@base_admin_command.subcommand(sub_cmd_name="complete_promotion_duel",
                               sub_cmd_description="Award a promotion if the player won it")
@slash_option(name="challenge", description="Which duel challenge are you addressing?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="success", description="Will you award them a promotion?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Yes, they succeeded", value="True"),
                       SlashCommandChoice(name="No, they didn't succeed", value="False")])
@check(is_break_admin())
@command_handler
async def complete_promotion_duel(ctx: SlashContext, challenge: str, success: str):
    await ctx.defer(ephemeral=True)

    if success == 'True':
        success = True
    else:
        success = False
    return_fields = complete_promotion_duel_backend(challengeId=challenge,
                                                    success=success)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""ultra_expedition"""


@explore.subcommand(sub_cmd_name="ultra_expedition",
                   sub_cmd_description="Enter an ultra wormhole to take on the fearsome beasts lurking within...")
@command_handler
async def ultra_expedition(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = ultra_expedition_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("ultraexpeditionconfirmation")
async def ultra_expedition_callback(ctx: ComponentContext, normalizedCoords: str):
    await ctx.defer(edit_origin=True)

    coords = normalizedCoords.replace("__",",").replace("_","-")
    return_fields = ultra_expedition_confirmed(userid=str(ctx.author_id),
                                               challengeCoords=coords)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""complete_ultra_expedition"""


@base_admin_command.subcommand(sub_cmd_name="complete_ultra_expedition",
                               sub_cmd_description="Finish an ultra expedition for a member of Team Break")
@slash_option(name="expedition", description="Which expedition are you resolving?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="success", description="Did they defeat the Ultra Beast(s)?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Yes, they succeeded", value="True"),
                       SlashCommandChoice(name="No, I beat them ;)", value="False")])
@check(is_break_admin())
@command_handler
async def complete_ultra_expedition(ctx: SlashContext, expedition: str, success: str):
    await ctx.defer(ephemeral=True)

    if success == 'True':
        success = True
    else:
        success = False
    actionId, trainer = expedition.split(' | ')
    return_fields = complete_ultra_expedition_backend(userid=trainer,
                                                      actionId=actionId,
                                                      success=success)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""move_ultra_beasts"""


@base_admin_command.subcommand(sub_cmd_name="move_ultra_beasts",
                               sub_cmd_description="Move the location of an Ultra Wormhole to new coordinates")
@slash_option(name="old_coordinates", description="Which Ultra Wormhole do you want to move?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="new_coordinates", description="Where do you want to move the Ultra Wormhole to?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@check(is_admin())
@command_handler
async def move_ultra_beasts(ctx: SlashContext, old_coordinates: str, new_coordinates: str):
    await ctx.defer(ephemeral=True)

    return_fields = move_ultra_beasts_backend(oldCoords=old_coordinates, newCoords=new_coordinates)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""challenge"""


@battle.subcommand(sub_cmd_name="challenge",
                     sub_cmd_description="Take on a gym leader in a battle for a badge.")
@command_handler
async def challenge(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = challenge_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("challengeconfirmation")
async def challenge_callback(ctx: ComponentContext, normalizedCoords: str):
    await ctx.defer(edit_origin=True)

    coords = normalizedCoords.replace("__",",").replace("_","-")
    return_fields = challenge_confirmed(userid=str(ctx.author_id),
                                        challengeCoords=coords)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""complete_gym_challenge"""


@base_admin_command.subcommand(sub_cmd_name="complete_gym_challenge",
                               sub_cmd_description="Award a badge if the player beat you -- or don't if you won ;)")
@slash_option(name="badge", description="Which badge were they challenging for?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name=b.name, value=b.value) for b in Badge])
@slash_option(name="trainer", description="Which trainer issued this challenge?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="success", description="Will you award them a badge?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Yes, they succeeded", value="True"),
              SlashCommandChoice(name="No, I beat them ;)", value="False")])
@slash_option(name="plushie1", description="Did they earn a plushie? Give them their prize! :)",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="plushie2", description="Did they earn a plushie? Give them their prize! :)",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="plushie3", description="Did they earn a plushie? Give them their prize! :)",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@check(is_gym_leader())
@command_handler
async def complete_gym_challenge(ctx: SlashContext, trainer: str, badge: str, success: str,
                                 plushie1: str = None, plushie2: str = None, plushie3: str = None):
    await ctx.defer(ephemeral=True)

    if success == 'True':
        success = True
    else:
        success = False
    return_fields = complete_gym_challenge_backend(badge=Badge(badge),
                                                   userid=trainer,
                                                   success=success,
                                                   plushie1=Plushie(plushie1) if plushie1 else None,
                                                   plushie2=Plushie(plushie2) if plushie2 else None,
                                                   plushie3=Plushie(plushie3) if plushie3 else None)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""override_challenge_limit"""


@base_admin_command.subcommand(sub_cmd_name="override_challenge_limit",
                   sub_cmd_description="Toggle whether you're accepting challenges past your limit of 8")
@slash_option(name="badge", description="Which Gym badge do you give out?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name=b.name, value=b.value) for b in Badge])
@command_handler
async def override_challenge_limit(ctx: SlashContext, badge: str):
    await ctx.defer(ephemeral=True)

    return_fields = override_challenge_limit_backend(badge=Badge(badge))

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""third_badge_reward"""


@base_admin_command.subcommand(sub_cmd_name="third_badge_reward",
                               sub_cmd_description="Give a reward to a player when they get their 3rd badge")
@slash_option(name="badge", description="Which badge did they just win? (Which gym leader is doing the giving IC?)",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name=b.name, value=b.value) for b in Badge])
@slash_option(name="trainer", description="Which trainer is getting the reward?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="pokemon", description="Which pokemon do they want/want information on?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="wants_info", description="Select this if they want to know a pokemon's location "
                                             "instead of getting a pokemon from you.",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="They want a tip on where a certain pokemon can be found", value="True"),
                       SlashCommandChoice(name="They want you to give them a pokemon", value="False")])
@check(is_gym_leader())
@command_handler
async def third_badge_reward(ctx: SlashContext, badge: str, trainer: str, pokemon: str, wants_info: str = False):
    await ctx.defer(ephemeral=True)

    if wants_info == 'True':
        wants_info = True
    else:
        wants_info = False
    return_fields = thirdBadge_reward_backend(badge=Badge(badge),
                                              trainerId=trainer,
                                              pokemon=pokemon,
                                              wantsInfo=wants_info)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""prize_pokemon"""


@dtd.subcommand(sub_cmd_name="prize_pokemon",
                sub_cmd_description="Get a pokemon as a reward")
@slash_option(name="pokemon", description="Which pokemon do you want? You may need to declare a second type to get more options",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def prize_pokemon(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = professionLv2_reward_backend(userid=str(ctx.author_id), pokemon=pokemon)

    await process_return_fields(ctx, return_fields)



# -------------------------------------------------------------------------------------------------------------------- #
"""voucher"""


@dtd.subcommand(sub_cmd_name="redeem_voucher",
                sub_cmd_description="Redeem a voucher for a reward")
@slash_option(name="voucher", description="Which of your vouchers would you like to redeem?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="reward", description="Please choose one of the available rewards",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def voucher(ctx: SlashContext, voucher: str, reward: str):
    await ctx.defer(ephemeral=True)

    return_fields = voucher_backend(userid=str(ctx.author_id), voucher=voucher, reward=reward)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""travel"""


@move.subcommand(sub_cmd_name="travel",
                 sub_cmd_description="Travel by foot to a new location.")
@slash_option(name="destination", description="Which tile are you moving to?",
              opt_type=OptionType.INTEGER, required=True, autocomplete=True)
@slash_option(name="force_normal_movement", description="Would you like to use normal movement, even if route movement is available?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@slash_option(name="force_route_movement", description="Would you like to use route movement, even if normal movement is available?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@command_handler
async def travel_command(ctx: SlashContext, destination: int, force_normal_movement: str = "False", force_route_movement: str = "False"):
    await ctx.defer(ephemeral=True)

    forceNormal = True if force_normal_movement == "True" else False
    forceRoute = True if force_route_movement == "True" else False
    return_fields = move_backend(userid=str(ctx.author_id),
                                 directionInt=destination,
                                 forceNormal=forceNormal,
                                 forceRoute=forceRoute)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""transit"""


@move.subcommand(sub_cmd_name="transit",
                 sub_cmd_description="Travel by Dodrio taxi, flyway, or ferry to a new location.")
@slash_option(name="destination", description="Where are you off to?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def transit(ctx: SlashContext, destination: str):
    await ctx.defer(ephemeral=True)

    return_fields = transit_backend(userid=str(ctx.author_id),
                                    destination=destination)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""survey"""


@explore.subcommand(sub_cmd_name="survey",
                    sub_cmd_description="Scout for new species in your current location.")
@slash_option(name="free", description="Would you like to use a free explore action?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@command_handler
async def survey_command(ctx: SlashContext, free: str = "False"):
    await ctx.defer(ephemeral=True)

    freeAction = True if free == "True" else False
    return_fields = survey_backend(userid=str(ctx.author_id),
                                   freeAction=freeAction)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("surveyconfirmation")
async def survey_callback(ctx: ComponentContext, normalizedCoords: str, freeAction: str):
    await ctx.defer(edit_origin=True)

    coords = normalizedCoords.replace("__",",").replace("_","-")
    freeAction = True if freeAction == "True" else False
    return_fields = survey_confirmed(userid=str(ctx.author_id),
                                     coords=coords,
                                     freeAction=freeAction)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""surveylist"""


@explore.subcommand(sub_cmd_name="surveylist",
                    sub_cmd_description="Find information on Pokemon in a certain biome, or of a certain type.")
@slash_option(name="biome", description="What biome do you want to search?",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="type", description="What Pokemon type do you want to search for?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name=t.value, value=t.value) for t in EnergyType])
@command_handler
async def surveylist_command(ctx: SlashContext, biome: str = "", type: str = ""):
    await ctx.defer(ephemeral=True)

    return_fields = surveylist_backend(biome=biome, type=type)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""search"""


@explore.subcommand(sub_cmd_name="search",
                    sub_cmd_description="Look for useful items in your current location.")
@slash_option(name="free", description="Would you like to use a free explore action?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@command_handler
async def search_command(ctx: SlashContext, free: str = "False"):
    await ctx.defer(ephemeral=True)

    freeAction = True if free == "True" else False
    return_fields = search_backend(userid=str(ctx.author_id),
                                   freeAction=freeAction)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("searchconfirmation")
async def search_callback(ctx: ComponentContext, normalizedCoords: str, freeAction: str):
    await ctx.defer(edit_origin=True)

    coords = normalizedCoords.replace("__",",").replace("_","-")
    freeAction = True if freeAction == "True" else False
    return_fields = search_confirmed(userid=str(ctx.author_id),
                                     coords=coords,
                                     freeAction=freeAction)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("searchitemselect")
async def search_remove_item_callback(ctx: ComponentContext, normalizedItem: str, normalizedActionId: str):
    await ctx.defer(edit_origin=True)

    removedItem = normalizedItem.replace("_","-")
    actionId = normalizedActionId.replace("_","-")
    return_fields = search_remove_item(userid=str(ctx.author_id),
                                       removedItem=removedItem,
                                       actionId=actionId)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""excavate"""


@contest.subcommand(sub_cmd_name="excavate",
                    sub_cmd_description="Dig up ancient items, fossils and more.")
@slash_option(name="profession", description="Will you use a profession action to get +1 Trainer and +1 Bond level?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@command_handler
async def excavate_command(ctx: SlashContext, profession: str = False):
    # Don't defer until after the function returns.
    profession = True if profession == "True" else False
    return_fields = excavate_backend(userid=str(ctx.author_id),
                                     profession=profession)
    if ReturnField.Modal not in return_fields:
        await ctx.defer(ephemeral=True)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("excavateconfirmation")
async def excavate_callback(ctx: ComponentContext, normalizedCoords: str, profession: str):
    await ctx.defer(edit_origin=True)

    coords = normalizedCoords.replace("__",",").replace("_","-")
    profession = True if profession == "True" else False
    return_fields = excavate_confirmed(userid=str(ctx.author_id),
                                       coords=coords,
                                       profession=profession)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("excavateselectpokemon")
async def excavate_pokemon_callback(ctx: ComponentContext, speciesOrNone: str):
    await ctx.defer(edit_origin=True)

    if speciesOrNone != "no_catch":
        speciesOrNone = speciesOrNone.replace("_","-")
    return_fields = excavate_pokemon_selected(userid=str(ctx.author_id),
                                              speciesOrNone=speciesOrNone)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("excavateevolution")
async def excavate_evolution_callback(ctx: ComponentContext, evolution: str):
    # Do not defer immediately, as modals don't work well with deferring.
    evoSpecies = evolution.replace("_","-")
    return_fields = excavate_evolution_selected(userid=str(ctx.author_id),
                                                evolution=evoSpecies)
    # Now determine if we defer.
    if ReturnField.Modal not in return_fields:
        await ctx.defer(edit_origin=True)

    await process_return_fields(ctx, return_fields)


@easy_modal_callback("excavateevolevels")
async def excavate_evo_modal_callback(ctx: ModalContext, evolevel1: str, evolevel2: str = ""):
    evoLevels = [int(evolevel1)]
    if evolevel2:
        evoLevels.append(int(evolevel2))

    return_fields = excavate_evo_levels_selected(userid=str(ctx.author_id),
                                                 evoLevels=evoLevels)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("excavateregistration")
async def excavate_registration_callback(ctx: ComponentContext, regStatus: str):
    await ctx.defer(edit_origin=True)

    return_fields = excavate_slot_selected(userid=str(ctx.author_id),
                                           regStatus=regStatus)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("excavatespecialization")
async def excavate_specialization_callback(ctx: ComponentContext, selection: str):
    await ctx.defer(edit_origin=True)

    return_fields = excavate_specialization_selected(userid=str(ctx.author_id),
                                                     selection=selection)

    await process_return_fields(ctx, return_fields)


@contest.subcommand(sub_cmd_name="excavate_redeem",
                    sub_cmd_description="Turn in your finds for Archaeological Credit.")
@slash_option(name="item", description="Which item are you trading in?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="Trading in bulk? How many are you trading in?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def excavate_redeem_command(ctx: SlashContext, item: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = fossil_exchange_backend(userid=str(ctx.author_id),
                                            exchangeItem=item,
                                            quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""restore"""


@contest.subcommand(sub_cmd_name="restore",
                    sub_cmd_description="Restore an ancient item into another item or Pokemon.")
@slash_option(name="item", description="Which item do you want to restore?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def restore_command(ctx: SlashContext, item: str):
    await ctx.defer(ephemeral=True)

    return_fields = restore_backend(userid=str(ctx.author_id),
                                    itemName=item)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("restoreregistration")
async def restore_registration_callback(ctx: ComponentContext, regStatus: str):
    await ctx.defer(edit_origin=True)

    return_fields = restore_slot_selected(userid=str(ctx.author_id),
                                          regStatus=regStatus)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("restorespecialization")
async def restore_specialization_callback(ctx: ComponentContext, selection: str):
    await ctx.defer(edit_origin=True)

    return_fields = restore_specialization_selected(userid=str(ctx.author_id),
                                                    selection=selection)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""investigate"""


@explore.subcommand(sub_cmd_name="investigate",
                    sub_cmd_description="Look for useful items and new Pokemon in your current location.")
@command_handler
async def investigate_command(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = investigate_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("investigateconfirmation")
async def investigate_callback(ctx: ComponentContext, normalizedCoords: str):
    await ctx.defer(edit_origin=True)

    coords = normalizedCoords.replace("__",",").replace("_","-")
    return_fields = investigate_confirmed(userid=str(ctx.author_id),
                                          coords=coords)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("investigateitemselect")
async def investigate_remove_item_callback(ctx: ComponentContext, normalizedItem: str, normalizedActionId: str):
    await ctx.defer(edit_origin=True)

    removedItem = normalizedItem.replace("_","-")
    actionId = normalizedActionId.replace("_","-")
    return_fields = investigate_remove_item(userid=str(ctx.author_id),
                                            removedItem=removedItem,
                                            actionId=actionId)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""catch"""


@explore.subcommand(sub_cmd_name="catch",
                    sub_cmd_description="Make progress toward catching a Pokemon in this biome.")
@slash_option(name="pokemon", description="Which Pokemon are you trying to catch?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="ball", description="Which Poke Ball will you use to catch?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def catch_command(ctx: SlashContext, pokemon: str, ball: str):
    # Don't defer until after the function returns.
    return_fields = catch_backend(userid=str(ctx.author_id),
                                  pokemon=pokemon,
                                  ball=ball)
    if ReturnField.Modal not in return_fields:
        await ctx.defer(ephemeral=True)

    await process_return_fields(ctx, return_fields)


@contest.subcommand(sub_cmd_name="bug_catch",
                    sub_cmd_description="Make progress toward catching a Bug Pokemon for the contest.")
@slash_option(name="pokemon", description="Which Pokemon are you trying to catch?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="profession", description="Will you use a profession action to get +1 Trainer and +1 Bond level?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@command_handler
async def bug_catch_command(ctx: SlashContext, pokemon: str, profession: str = "False"):
    # Don't defer until after the function returns.
    profession = True if profession == "True" else False
    return_fields = catch_backend(userid=str(ctx.author_id),
                                  pokemon=pokemon,
                                  ball="contest-ball",
                                  contest=True,
                                  profession=profession)
    if ReturnField.Modal not in return_fields:
        await ctx.defer(ephemeral=True)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("catchconfirmation")
async def catch_callback(ctx: ComponentContext, normalizedPokemon: str, normalizedBall: str, contest: str, profession: str):
    await ctx.defer(edit_origin=True)

    pokemon = normalizedPokemon.replace("_","-")
    ball = normalizedBall.replace("_","-")
    contest = True if contest == "True" else False
    profession = True if profession == "True" else False

    return_fields = catch_confirmed(userid=str(ctx.author_id),
                                    pokemon=pokemon,
                                    ball=ball,
                                    contest=contest,
                                    profession=profession)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("catchevolution")
async def catch_evolution_callback(ctx: ComponentContext, evolution: str):
    # Do not defer immediately, as modals don't work well with deferring.
    evoSpecies = evolution.replace("_","-")
    return_fields = catch_evolution_selected(userid=str(ctx.author_id),
                                             evolution=evoSpecies)
    # Now determine if we defer.
    if ReturnField.Modal not in return_fields:
        await ctx.defer(edit_origin=True)

    await process_return_fields(ctx, return_fields)


@easy_modal_callback("catchevolevels")
async def catch_evo_modal_callback(ctx: ModalContext, evolevel1: str, evolevel2: str = ""):
    evoLevels = [int(evolevel1)]
    if evolevel2:
        evoLevels.append(int(evolevel2))

    return_fields = catch_evo_levels_selected(userid=str(ctx.author_id),
                                              evoLevels=evoLevels)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("catchregistration")
async def catch_registration_callback(ctx: ComponentContext, regStatus: str):
    await ctx.defer(edit_origin=True)

    return_fields = catch_select_slot(userid=str(ctx.author_id),
                                      regStatus=regStatus)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("catchspecialization")
async def catch_specialization_callback(ctx: ComponentContext, selection: str):
    await ctx.defer(edit_origin=True)

    return_fields = catch_select_specialization(userid=str(ctx.author_id),
                                                selection=selection)

    await process_return_fields(ctx, return_fields)


@contest.subcommand(sub_cmd_name="bug_contest_catches",
                    sub_cmd_description="See the most recent catches for the Bug Catching Contest.")
@command_handler
async def bug_contest_catches_command(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = bug_contest_history_backend()

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""fishing"""


@explore.subcommand(sub_cmd_name="fish",
                    sub_cmd_description="Fish for new species in or around your current location.")
@slash_option(name="tile", description="Which tile will you fish on?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="free", description="Would you like to use a free explore action?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@command_handler
async def fishing_command(ctx: SlashContext, tile: str, free: str = "False"):
    await ctx.defer(ephemeral=True)

    freeAction = True if free == "True" else False
    return_fields = fishing_backend(userid=str(ctx.author_id),
                                    coords=tile,
                                    freeAction=freeAction)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("fishingconfirmation")
async def fishing_callback(ctx: ComponentContext, normalizedCoords: str, free: str):
    await ctx.defer(edit_origin=True)

    coords = normalizedCoords.replace("__",",").replace("_","-")
    freeAction = True if free == "True" else False
    return_fields = fishing_confirmed(userid=str(ctx.author_id),
                                      coords=coords,
                                      freeAction=freeAction)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""haul_in_catch"""


@contest.subcommand(sub_cmd_name="haul_in_catch",
                    sub_cmd_description="Fish up something for the fishing contest!")
@slash_option(name="tile", description="Which tile will you fish on?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="profession", description="Will you use a profession action to get +1 Trainer and +1 Bond level?",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@command_handler
async def haul_command(ctx: SlashContext, tile: str, profession: str = "False"):
    await ctx.defer(ephemeral=True)

    profession = True if profession == "True" else False
    return_fields = haul_backend(userid=str(ctx.author_id),
                                 coords=tile,
                                 profession=profession)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("haulconfirmation")
async def haul_callback(ctx: ComponentContext, normalizedCoords: str, profession: str):
    await ctx.defer(edit_origin=True)

    coords = normalizedCoords.replace("__",",").replace("_","-")
    profession = True if profession == "True" else False
    return_fields = haul_confirmed(userid=str(ctx.author_id),
                                   coords=coords,
                                   profession=profession)

    await process_return_fields(ctx, return_fields)


@base_admin_command.subcommand(sub_cmd_name="deep_blue",
                               sub_cmd_description="Deep. Blue.")
@slash_option(name="player", description="Which player is battling?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="success", description="Did they defeat the Gyarados?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Yes", value="True"),
                       SlashCommandChoice(name="No", value="False")])
@check(is_gym_leader())
@command_handler
async def finish_wild_battle_command(ctx: SlashContext, player: str, success: str):
    await ctx.defer(ephemeral=True)

    success = True if success == "True" else False
    return_fields = resolve_gyarados_backend(actionAndUser=player,
                                             success=success)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""craft"""


@explore.subcommand(sub_cmd_name="craft",
                    sub_cmd_description="Craft items. Please carefully fill out the "
                                        "fields from left to right without skipping any.")
@slash_option(name="item1", description="What item would you like to craft?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="item2", description="What item would you like to craft?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="item3", description="What item would you like to craft?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="item4", description="What item would you like to craft?",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="task_free_craft", description="Use free crafting earned from tasks completed "
                                                  "this turn instead of spending an action",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes, I'd like to use my free crafts", value="True"),
                       SlashCommandChoice(name="No, I'm spending one of my actions or free berry crafts on this crafting", value="False")])
@slash_option(name="gym_free_berry_craft", description="(only for berries) Use free crafting from gym "
                                                       "challenges this turn instead of spending an action",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes, I'd like to use my free berry craft", value="True"),
                       SlashCommandChoice(name="No, I'm spending one of my actions or free crafts from tasks on this crafting", value="False")])
@slash_option(name="refunded_resource", description="If you're a Researcher (or higher), "
                                                    "you can get one resource refunded",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="move_sharing_tms", description="# of TMs that are untradeable; no lv requirement; no shard cost. "
                                                   "Put these TMs as the first items",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="None of my items are TMs meant for sharing moves among my team", value="0"),
                       SlashCommandChoice(name="The first TM in my list of crafted items is for move-sharing", value="1"),
                       SlashCommandChoice(name="The first two TMs in my list of crafted items are for move-sharing", value="2"),
                       SlashCommandChoice(name="The first three TMs in my list of crafted items are for move-sharing", value="3"),
                       SlashCommandChoice(name="The first four TMs in my list of crafted items are for move-sharing", value="4")])
@slash_option(name="prefer_support_shards", description="Preferentially use Support Shards over Type Shards for "
                                                        "crafting status move TMs (no by default)",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes, please use Support Shard where possible", value="True"),
                       SlashCommandChoice(name="No, I'd rather use Type Shards", value="False")])
@command_handler
async def craft(ctx: SlashContext, item1: str, item2: str, item3: str, item4: str = None,
                task_free_craft: str = "False", gym_free_berry_craft: str = "False",
                refunded_resource: str = None, move_sharing_tms: str = "0",
                prefer_support_shards: str = "False"):
    await ctx.defer(ephemeral=True)

    if task_free_craft == 'True':
        task_free_craft = True
    else:
        task_free_craft = False

    if gym_free_berry_craft == 'True':
        gym_free_berry_craft = True
    else:
        gym_free_berry_craft = False

    if prefer_support_shards == 'True':
        prefer_support_shards = True
    else:
        prefer_support_shards = False

    if move_sharing_tms in ['0', '1', '2', '3', '4']:
        move_sharing_tms = int(move_sharing_tms)
    else:
        return {ReturnField.Message, "Please pick a number from the dropdown for the `move_sharing_tms` field."}

    return_fields = craft_backend(userid=str(ctx.author_id),
                                  item1=item1,
                                  item2=item2,
                                  item3=item3,
                                  item4=item4,
                                  free=task_free_craft,
                                  freeBerry=gym_free_berry_craft,
                                  refunded_mat=refunded_resource,
                                  move_sharing=move_sharing_tms,
                                  supportShardsPreferred=prefer_support_shards)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""wilds_shop"""


@shop.subcommand(sub_cmd_name="wilds_shop",
                sub_cmd_description="Go shop at the Wilds Shop")
@slash_option(name="item", description="What would you like to buy today?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="Buying in bulk? How many would you like to buy?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def wilds_shop(ctx: SlashContext, item: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = shop_backend(userid=str(ctx.author_id), shop=Shop.Wilds, item=item, quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""item_market"""


@shop.subcommand(sub_cmd_name="item_market",
                sub_cmd_description="Go shop at the Item Market")
@slash_option(name="item", description="What would you like to buy today?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="Buying in bulk? How many would you like to buy?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def item_market(ctx: SlashContext, item: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = shop_backend(userid=str(ctx.author_id), shop=Shop.Item, item=item, quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""card_market"""


@shop.subcommand(sub_cmd_name="card_market",
                sub_cmd_description="Buy some power-ups for your partners in Team Break shenanigans")
@slash_option(name="card", description="What friend would you like to boost?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def card_market(ctx: SlashContext, card: str):
    await ctx.defer(ephemeral=True)

    return_fields = shop_backend(userid=str(ctx.author_id), shop=Shop.Card, item=card, quantity=1)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""angler_store"""


@shop.subcommand(sub_cmd_name="angler_store",
                 sub_cmd_description="Spend Angler Coins from the fishing event to buy fabulous prizes")
@slash_option(name="item", description="What would you like to buy today?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="Buying in bulk? How many would you like to buy?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def angler_store(ctx: SlashContext, item: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = shop_backend(userid=str(ctx.author_id), shop=Shop.Fishing, item=item, quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""bugcatcher_emporium"""


@shop.subcommand(sub_cmd_name="bugcatcher_emporium",
                 sub_cmd_description="Spend Bug Catcher Points from the bug catching event to buy fabulous prizes")
@slash_option(name="item", description="What would you like to buy today?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="Buying in bulk? How many would you like to buy?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def bugcatcher_emporium(ctx: SlashContext, item: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = shop_backend(userid=str(ctx.author_id), shop=Shop.Bug, item=item, quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""archaeologist_exchange"""


@shop.subcommand(sub_cmd_name="archaeologist_exchange",
                 sub_cmd_description="Spend Archaeological Credit from the fossil event to buy fabulous prizes")
@slash_option(name="item", description="What would you like to buy today?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="Buying in bulk? How many would you like to buy?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def archaeologist_exchange(ctx: SlashContext, item: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = shop_backend(userid=str(ctx.author_id), shop=Shop.Fossil, item=item, quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""ace_battleware"""


@shop.subcommand(sub_cmd_name="ace_battleware",
                 sub_cmd_description="ACE Battleware is an exclusive shop serving only proven ACE trainers. "
                                     "Spend your League Points here!")
@slash_option(name="item", description="What would you like to buy today?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="Buying in bulk? How many would you like to buy?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def ace_battleware(ctx: SlashContext, item: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = shop_backend(userid=str(ctx.author_id), shop=Shop.Ace, item=item, quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""redeem_heart_scales"""


@team.subcommand(sub_cmd_name="redeem_heart_scales",
                sub_cmd_description="Teach your Pokemon a move in exchange for Heart Scales.")
@slash_option(name="pokemon", description="Which Pokemon will you teach?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="move", description="Which move will you teach your Pokemon?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def heart_scale_command(ctx: SlashContext, pokemon: str, move: str):
    await ctx.defer(ephemeral=True)

    return_fields = heart_scale_backend(userid=str(ctx.author_id),
                                        pkmnId=pokemon,
                                        move=move)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""sell_card"""


@shop.subcommand(sub_cmd_name="sell_card",
                 sub_cmd_description="Sell cards you don't need for 10 LP per copy")
@slash_option(name="card", description="What card you like to sell?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="Selling in bulk? How many copies would you like to sell?",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def sell_card(ctx: SlashContext, card: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = sell_card_backend(userid=str(ctx.author_id), card=card, quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""evolve"""


@team.subcommand(sub_cmd_name="evolve",
                sub_cmd_description="Evolve one of your Pokemon, or check evolution requirements.")
@slash_option(name="pokemon", description="Which Pokemon do you want to evolve?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def evolve_command(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = evolve_backend(userid=str(ctx.author_id), pkmnId=pokemon)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("evolutionselect")
async def evolve_callback(ctx: ComponentContext, normalizedId: str, normalizedSpecies: str):
    await ctx.defer(edit_origin=True)

    pkmnId = normalizedId.replace("_","-")
    species = normalizedSpecies.replace("_","-")
    return_fields = evolve_chosen_evolution(userid=str(ctx.author_id),
                                            pkmnId=pkmnId,
                                            newSpecies=species)

    await process_return_fields(ctx, return_fields)


@component_callback("evolutioncancel")
@command_handler
async def evolve_cancel_callback(ctx: ComponentContext):
    await ctx.defer(edit_origin=True)

    return_fields = {ReturnField.Message: "This action has been cancelled."}

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""open_pack"""


@dtd.subcommand(sub_cmd_name="open_pack",
                sub_cmd_description="Open a pack of pokemon cards for your Team Break shenanigans")
@slash_option(name="draft_code", description="Please paste in the 'Text' export output from View Draft -> Export Deck",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="quantity", description="Make sure to copy everything directly from the site all at once",
              opt_type=OptionType.INTEGER, required=False)
@command_handler
async def open_pack(ctx: SlashContext, draft_code: str, quantity: int = 1):
    await ctx.defer(ephemeral=True)

    return_fields = open_pack_backend(userid=str(ctx.author_id), draft_code=draft_code, quantity=quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""executive_perk"""


@dtd.subcommand(sub_cmd_name="executive_perk",
                sub_cmd_description="Get extra supplies with your executive privilege")
@slash_option(name="code", description="Please paste in the 'Text' export output from View Draft -> Export Deck",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def executive_perk(ctx: SlashContext, code: str):
    await ctx.defer(ephemeral=True)

    return_fields = executive_perk_backend(userid=str(ctx.author_id), draft_code=code)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""ultrabeast_reward"""


@dtd.subcommand(sub_cmd_name="ultrabeast_reward",
                sub_cmd_description="Get any one Pokemon card")
@slash_option(name="code", description="Please paste in the 'Text' export output from View Draft -> Export Deck",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def ultrabeast_reward(ctx: SlashContext, code: str):
    await ctx.defer(ephemeral=True)

    return_fields = ultrabeast_reward_backend(userid=str(ctx.author_id), draft_code=code)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""refund_gimmick_cards"""


@dtd.subcommand(sub_cmd_name="refund_gimmick_cards",
                sub_cmd_description="Turn in illegal gimmick cards you'd like to refund for an extra pack")
@slash_option(name="card1", description="Pick a gimmick card to submit",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="card2", description="Pick a gimmick card to submit",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="card3", description="Pick a gimmick card to submit",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="card4", description="Pick a gimmick card to submit",
              opt_type=OptionType.STRING, required=True)
@command_handler
async def refund_gimmick_cards(ctx: SlashContext, card1: str, card2: str, card3: str, card4: str):
    await ctx.defer(ephemeral=True)

    return_fields = refund_gimmick_cards_backend(userid=str(ctx.author_id),
                                                 card1=card1,
                                                 card2=card2,
                                                 card3=card3,
                                                 card4=card4)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""mycards"""


@dtd.subcommand(sub_cmd_name="mycards",
                sub_cmd_description="Take inventory of all the Pokemon TCG cards you have for Team Break shenanigans")
@command_handler
async def mycards(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = mycards_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""view_card"""


@dtd.subcommand(sub_cmd_name="view_card",
                sub_cmd_description="Get the image for a trading card that you own as a URL")
@slash_option(name="card", description="Which of your cards would you like to see?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def view_card(ctx: SlashContext, card: str):
    await ctx.defer(ephemeral=True)

    return_fields = view_card_backend(card=card)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""use_tm"""


@team.subcommand(sub_cmd_name="use_tm",
                 sub_cmd_description="Use a TM to teach one of your Pokemon a move.")
@slash_option(name="tm", description="Which TM will you use?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="pokemon", description="Which Pokemon will you teach this move to?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def use_tm_command(ctx: SlashContext, tm: str, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = use_tm_backend(userid=str(ctx.author_id),
                                   tmName=tm,
                                   pkmnId=pokemon)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""use_consumable"""


@battle.subcommand(sub_cmd_name="use_consumable",
                   sub_cmd_description="Use a consumable item and feel its effects for the next two turns.")
@slash_option(name="item", description="Which item will you use?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def use_consumable_command(ctx: SlashContext, item: str):
    await ctx.defer(ephemeral=True)

    return_fields = use_consumable_backend(userid=str(ctx.author_id),
                                           consumable=item)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""store/retrieve/release"""


@team.subcommand(sub_cmd_name="store",
                 sub_cmd_description="Send one of your Pokemon to your storage box.")
@slash_option(name="pokemon", description="Which Pokemon do you want to store?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def store_command(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = box_backend(userid=str(ctx.author_id),
                                pkmnId=pokemon,
                                store=True)

    await process_return_fields(ctx, return_fields)


@team.subcommand(sub_cmd_name="retrieve",
                 sub_cmd_description="Obtain one of your Pokemon from your storage box.")
@slash_option(name="pokemon", description="Which Pokemon do you want to retrieve?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def retrieve_command(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = box_backend(userid=str(ctx.author_id),
                                pkmnId=pokemon,
                                store=False)

    await process_return_fields(ctx, return_fields)


@team.subcommand(sub_cmd_name="release",
                 sub_cmd_description="Release one of your Pokemon back into the wild.")
@slash_option(name="pokemon", description="Which Pokemon do you want to release?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def release_command(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = release_backend(userid=str(ctx.author_id),
                                    pkmnId=pokemon)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("releaseconfirmation")
async def release_callback(ctx: ComponentContext, normalizedId: str):
    await ctx.defer(edit_origin=True)

    pkmnId = normalizedId.replace("_","-")
    return_fields = release_confirmed(userid=str(ctx.author_id),
                                      pkmnId=pkmnId)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""trade"""


@trade.subcommand(sub_cmd_name="item",
                  sub_cmd_description="Send an item to another player.")
@slash_option(name="recipient", description="Which player are you sending this item to?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="item", description="Which item are you sending?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="How many are you sending?",
              opt_type=OptionType.INTEGER, required=True)
@command_handler
async def trade_item_command(ctx: SlashContext, recipient: str, item: str, quantity: int):
    await ctx.defer(ephemeral=True)

    return_fields = trade_item_backend(userid=str(ctx.author_id),
                                       recipientId=recipient,
                                       itemName=item,
                                       quantity=quantity)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("itemtradeconfirmation")
async def trade_item_callback(ctx: ComponentContext, recipientId: str, normalizedItemName: str, quantity: str):
    await ctx.defer(edit_origin=True)

    itemName = normalizedItemName.replace("_","-")
    quantity = int(quantity)
    return_fields = trade_item_confirmed(userid=str(ctx.author_id),
                                         recipientId=recipientId,
                                         itemName=itemName,
                                         quantity=quantity)

    await process_return_fields(ctx, return_fields)


@trade.subcommand(sub_cmd_name="card",
                  sub_cmd_description="Send a trading card to another player.")
@slash_option(name="recipient", description="Which player are you sending this card to?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="card", description="Which card are you sending?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="quantity", description="How many are you sending?",
              opt_type=OptionType.INTEGER, required=True)
@command_handler
async def trade_card_command(ctx: SlashContext, recipient: str, card: str, quantity: int):
    await ctx.defer(ephemeral=True)

    return_fields = trade_card_backend(userid=str(ctx.author_id),
                                       recipientId=recipient,
                                       cardId=card,
                                       quantity=quantity)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("cardtradeconfirmation")
async def trade_card_callback(ctx: ComponentContext, recipientId: str, normalizedCardId: str, quantity: str):
    await ctx.defer(edit_origin=True)

    cardId = normalizedCardId.replace("_","-")
    quantity = int(quantity)
    return_fields = trade_card_confirmed(userid=str(ctx.author_id),
                                         recipientId=recipientId,
                                         cardId=cardId,
                                         quantity=quantity)

    await process_return_fields(ctx, return_fields)


@trade.subcommand(sub_cmd_name="money",
                  sub_cmd_description="Send LP to another player.")
@slash_option(name="recipient", description="Which player are you sending LP to?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="amount", description="How much are you sending?",
              opt_type=OptionType.INTEGER, required=True)
@command_handler
async def trade_money_command(ctx: SlashContext, recipient: str, amount: int):
    await ctx.defer(ephemeral=True)

    return_fields = trade_money_backend(userid=str(ctx.author_id),
                                       recipientId=recipient,
                                       lp=amount)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("moneytradeconfirmation")
async def trade_money_callback(ctx: ComponentContext, recipientId: str, amount: str):
    await ctx.defer(edit_origin=True)

    amount = int(amount)
    return_fields = trade_money_confirmed(userid=str(ctx.author_id),
                                          recipientId=recipientId,
                                          lp=amount)

    await process_return_fields(ctx, return_fields)


@trade.subcommand(sub_cmd_name="pokemon",
                  sub_cmd_description="Send a Trade Pokemon to another player.")
@slash_option(name="recipient", description="Which player are you sending this Pokemon to?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="pokemon", description="Which Pokemon are you sending?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def trade_pokemon_command(ctx: SlashContext, recipient: str, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = trade_pokemon_backend(userid=str(ctx.author_id),
                                          recipientId=recipient,
                                          pkmnId=pokemon)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("pokemontradeconfirmation")
async def trade_pokemon_callback(ctx: ComponentContext, recipientId: str, normalizedPkmnId: str):
    await ctx.defer(edit_origin=True)

    pkmnId = normalizedPkmnId.replace("_","-")
    return_fields = trade_pokemon_confirmed(userid=str(ctx.author_id),
                                            recipientId=recipientId,
                                            pkmnId=pkmnId)

    await process_return_fields(ctx, return_fields)


@trade.subcommand(sub_cmd_name="receive_pokemon",
                  sub_cmd_description="Review your unresolved Pokemon trades that have been sent to you.")
@slash_option(name="pokemon", description="Which Pokemon trade do you want to review?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def receive_pokemon_command(ctx: SlashContext, pokemon: str):
    await ctx.defer(ephemeral=True)

    return_fields = receive_pokemon_backend(userid=str(ctx.author_id),
                                            actionId=pokemon)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("pokemontradeaccept")
async def receive_pokemon_accept_callback(ctx: ComponentContext, normalizedActionId: str, regStatus: str):
    await ctx.defer(edit_origin=True)

    actionId = normalizedActionId.replace("_","-")
    return_fields = receive_pokemon_confirmed(userid=str(ctx.author_id),
                                              actionId=actionId,
                                              regStatus=regStatus)

    await process_return_fields(ctx, return_fields)


@easy_button_callback("pokemontradereject")
async def receive_pokemon_reject_callback(ctx: ComponentContext, normalizedActionId: str):
    await ctx.defer(edit_origin=True)

    actionId = normalizedActionId.replace("_","-")
    return_fields = receive_pokemon_rejected(userid=str(ctx.author_id),
                                              actionId=actionId)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""turn_in_task"""


@explore.subcommand(sub_cmd_name="turn_in_task",
                sub_cmd_description="Turn in a task given to you by Maya")
@slash_option(name="task", description="Select a task to turn in",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="pokemon1", description="(For tasks that involve turning in caught Pokemon) Select a Pokemon to give to Maya",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="pokemon2", description="(For tasks that involve turning in caught Pokemon) Select a Pokemon to give to Maya",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="pokemon3", description="(For tasks that involve turning in caught Pokemon) Select a Pokemon to give to Maya",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="pokemon4", description="(For tasks that involve turning in caught Pokemon) Select a Pokemon to give to Maya",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="pokemon5", description="(For tasks that involve turning in caught Pokemon) Select a Pokemon to give to Maya",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="pokemon6", description="(For tasks that involve turning in caught Pokemon) Select a Pokemon to give to Maya",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="pokemon7", description="(For tasks that involve turning in caught Pokemon) Select a Pokemon to give to Maya",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@command_handler
async def turn_in_task(ctx: SlashContext, task: str, pokemon1: str = None, pokemon2: str = None, pokemon3: str = None,
                       pokemon4: str = None, pokemon5: str = None, pokemon6: str = None, pokemon7: str = None):
    await ctx.defer(ephemeral=True)

    return_fields = turn_in_task_backend(userid=str(ctx.author_id),
                                         taskId=task,
                                         pokemon1=pokemon1,
                                         pokemon2=pokemon2,
                                         pokemon3=pokemon3,
                                         pokemon4=pokemon4,
                                         pokemon5=pokemon5,
                                         pokemon6=pokemon6,
                                         pokemon7=pokemon7)

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("tasksubconfirmation")
async def turn_in_task_callback(ctx: ComponentContext, task: str, saveId: str):
    await ctx.defer(edit_origin=True)

    taskId = task.replace("_"," ")
    return_fields = turn_in_task_confirmed(userid=str(ctx.author_id),
                                           taskId=taskId,
                                           saveId=saveId)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""create_survey_search_task"""


@tasks_admin.subcommand(sub_cmd_name="create_survey_search_task",
                sub_cmd_description="Create a task where players need to survey or search where you specify")
@slash_option(name="survey_or_search", description="Do players need to do SEARCHES or SURVEYS to complete this task?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Survey", value="Survey"),
                       SlashCommandChoice(name="Search", value="Search")])
@slash_option(name="task_id", description="What should this task be titled? (players will see this)",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="turn_available", description="On which turn can players start to turn this task in?",
              opt_type=OptionType.INTEGER, required=True)
@slash_option(name="difficulty", description="Is this a basic, intermediate, or advanced task?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Basic", value="Basic"),
                       SlashCommandChoice(name="Intermediate", value="Intermediate"),
                       SlashCommandChoice(name="Advanced", value="Advanced")])
@slash_option(name="quantity", description="How many searches or surveys must be done?",
              opt_type=OptionType.INTEGER, required=True)
@slash_option(name="instructions", description="What instructions would you write out for completing the task? "
                                               "(automated if left blank)",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="terrain1", description="Specify a terrain players can search/survey in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="terrain2", description="Specify a terrain players can search/survey in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="terrain3", description="Specify a terrain players can search/survey in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="min_movement_cost", description="Specify a minimum movement cost. Any tile with a movement cost "
                                                    "at or above this minimum is valid",
              opt_type=OptionType.INTEGER, required=False)
@slash_option(name="max_movement_cost", description="Specify a maximum movement cost. Any tile with a movement cost "
                                                    "at or below this maximum is valid",
              opt_type=OptionType.INTEGER, required=False)
@slash_option(name="specific_tile1", description="Specify a tile players can search/survey in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="specific_tile2", description="Specify a tile players can search/survey in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="specific_tile3", description="Specify a tile players can search/survey in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="specific_tile4", description="Specify a tile players can search/survey in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="specific_tile5", description="Specify a tile players can search/survey in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="force_once_on_each_tile", description="Force players to specifically survey/search each tile once",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes, they need to search/survey once on each tile", value="yes"),
                       SlashCommandChoice(name="No, as long as they survey within these tiles the details don't matter", value="no")])
@slash_option(name="generate_flyway", description="The first time this task gets turned in, it will create a flyway",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes, this task generates a flyway", value="yes"),
                       SlashCommandChoice(name="No, this task has nothing to do with flyways", value="no")])
@slash_option(name="generate_ferry", description="The first time this task gets turned in, it will create a ferry route",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes, this task generates a ferry route", value="yes"),
                       SlashCommandChoice(name="No, this task has nothing to do with ferry routes", value="no")])
@check(is_admin())
@command_handler
async def create_survey_search_task(ctx: SlashContext, survey_or_search:str, task_id: str, turn_available: int,
                                    difficulty: str, quantity: int, instructions: str = None,
                                    terrain1: str = '', terrain2: str = '', terrain3: str = '',
                                    min_movement_cost: int = None, max_movement_cost: int = None,
                                    specific_tile1: str = '', specific_tile2: str = '', specific_tile3: str = '',
                                    specific_tile4: str = '', specific_tile5: str = '',
                                    force_once_on_each_tile: str = 'no',
                                    generate_flyway: str = 'no', generate_ferry: str = 'no'):
    await ctx.defer(ephemeral=True)

    if force_once_on_each_tile == "yes":
        force_once_on_each_tile = True
    else:
        force_once_on_each_tile = False

    if generate_flyway == "yes":
        generate_flyway = True
    else:
        generate_flyway = False

    if generate_ferry == "yes":
        generate_ferry = True
    else:
        generate_ferry = False

    return_fields = create_survey_search_task_backend(surveySearch=TaskType(survey_or_search),
                                                      taskId=task_id,
                                                      turn_available=turn_available,
                                                      difficulty=TaskDifficulty(difficulty),
                                                      quantity=quantity,
                                                      instructions=instructions,
                                                      terrain1=terrain1,
                                                      terrain2=terrain2,
                                                      terrain3=terrain3,
                                                      min_move_cost=min_movement_cost,
                                                      max_move_cost=max_movement_cost,
                                                      specific_tile1=specific_tile1,
                                                      specific_tile2=specific_tile2,
                                                      specific_tile3=specific_tile3,
                                                      specific_tile4=specific_tile4,
                                                      specific_tile5=specific_tile5,
                                                      oneAtEach=force_once_on_each_tile,
                                                      generateFlyway=generate_flyway,
                                                      generateFerry=generate_ferry)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""create_catch_task"""


@tasks_admin.subcommand(sub_cmd_name="create_catch_task",
                               sub_cmd_description="Create a task where players need to submit caught Pokemon of "
                                                   "certain types")
@slash_option(name="task_id", description="What should this task be titled? (players will see this)",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="turn_available", description="On which turn can players start to turn this task in?",
              opt_type=OptionType.INTEGER, required=True)
@slash_option(name="difficulty", description="Is this a basic, intermediate, or advanced task?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Basic", value="Basic"),
                       SlashCommandChoice(name="Intermediate", value="Intermediate"),
                       SlashCommandChoice(name="Advanced", value="Advanced")])
@slash_option(name="quantity", description="How many pokemon must be turned in?",
              opt_type=OptionType.INTEGER, required=True)
@slash_option(name="type1", description="Specify a type of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name=str(t.value), value=t.name) for t in EnergyType])
@slash_option(name="instructions", description="What instructions would you write out for completing the task? "
                                               "(automated if left blank)",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="type2", description="Specify a type of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name=str(t.value), value=t.name) for t in EnergyType])
@slash_option(name="type3", description="Specify a type of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name=str(t.value), value=t.name) for t in EnergyType])
@slash_option(name="type4", description="Specify a type of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name=str(t.value), value=t.name) for t in EnergyType])
@slash_option(name="type5", description="Specify a type of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name=str(t.value), value=t.name) for t in EnergyType])
@slash_option(name="force_one_of_each_type", description="Force players to specifically submit one Pokemon "
                                                          "of each of the listed types",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes, they need one Pokemon of each type", value="yes"),
                       SlashCommandChoice(name="No, anything's fine as long as the Pokemon are all of the right types", value="no")])
@check(is_admin())
@command_handler
async def create_catch_task(ctx: SlashContext, task_id: str, turn_available: int, difficulty: str, quantity: int,
                            type1: str, instructions: str = None, force_one_of_each_type: str = "no",
                            type2: str = None, type3: str = None, type4: str = None, type5: str = None):
    await ctx.defer(ephemeral=True)

    if force_one_of_each_type == "yes":
        force_one_of_each_type = True
    else:
        force_one_of_each_type = False

    return_fields = create_catch_task_backend(taskId=task_id,
                                              turn_available=turn_available,
                                              difficulty=TaskDifficulty(difficulty),
                                              quantity=quantity,
                                              instructions=instructions,
                                              type1=EnergyType(type1),
                                              type2=EnergyType(type2) if type2 else None,
                                              type3=EnergyType(type3) if type3 else None,
                                              type4=EnergyType(type4) if type4 else None,
                                              type5=EnergyType(type5) if type5 else None,
                                              oneOfEachType=force_one_of_each_type)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""create_species_catch_task"""


@tasks_admin.subcommand(sub_cmd_name="create_species_catch_task",
                               sub_cmd_description="Create a task where players need to submit specific caught Pokemon")
@slash_option(name="task_id", description="What should this task be titled? (players will see this)",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="turn_available", description="On which turn can players start to turn this task in?",
              opt_type=OptionType.INTEGER, required=True)
@slash_option(name="difficulty", description="Is this a basic, intermediate, or advanced task?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Basic", value="Basic"),
                       SlashCommandChoice(name="Intermediate", value="Intermediate"),
                       SlashCommandChoice(name="Advanced", value="Advanced")])
@slash_option(name="quantity", description="How many pokemon must be turned in?",
              opt_type=OptionType.INTEGER, required=True)
@slash_option(name="species1", description="Specify a species of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="instructions", description="What instructions would you write out for completing the task? "
                                               "(automated if left blank)",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="species2", description="Specify a species of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="species3", description="Specify a species of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="species4", description="Specify a species of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="species5", description="Specify a species of pokemon trainers can turn in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete=True)
@slash_option(name="force_one_of_each_species", description="Force players to specifically submit one Pokemon "
                                                            "of each of the listed species",
              opt_type=OptionType.STRING, required=False,
              choices=[SlashCommandChoice(name="Yes, they need one Pokemon of each species", value="yes"),
                       SlashCommandChoice(name="No, anything's fine as long as the Pokemon are all of the right species", value="no")])
@check(is_admin())
@command_handler
async def create_species_catch_task(ctx: SlashContext, task_id: str, turn_available: int, difficulty: str, quantity: int,
                            species1: str, instructions: str = None, force_one_of_each_species: str = "no",
                            species2: str = None, species3: str = None, species4: str = None, species5: str = None):
    await ctx.defer(ephemeral=True)

    if force_one_of_each_species == "yes":
        force_one_of_each_species = True
    else:
        force_one_of_each_species = False

    return_fields = create_speciesCatch_task_backend(taskId=task_id,
                                                     turn_available=turn_available,
                                                     difficulty=TaskDifficulty(difficulty),
                                                     quantity=quantity,
                                                     instructions=instructions,
                                                     species1=species1,
                                                     species2=species2 if species2 else None,
                                                     species3=species3 if species3 else None,
                                                     species4=species4 if species4 else None,
                                                     species5=species5 if species5 else None,
                                                     oneOfEachType=force_one_of_each_species)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""create_craft_task"""


@tasks_admin.subcommand(sub_cmd_name="create_craft_task",
                               sub_cmd_description="Create a task where players need to submit items")
@slash_option(name="task_id", description="What should this task be titled? (players will see this)",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="turn_available", description="On which turn can players start to turn this task in?",
              opt_type=OptionType.INTEGER, required=True)
@slash_option(name="difficulty", description="Is this a basic, intermediate, or advanced task?",
              opt_type=OptionType.STRING, required=True,
              choices=[SlashCommandChoice(name="Basic", value="Basic"),
                       SlashCommandChoice(name="Intermediate", value="Intermediate"),
                       SlashCommandChoice(name="Advanced", value="Advanced")])
@slash_option(name="item1", description="Specify an item trainers must turn in to complete this quest",
              opt_type=OptionType.STRING, required=True, autocomplete = True)
@slash_option(name="item1_quantity", description="How many of item1 must be turned in?",
              opt_type=OptionType.INTEGER, required=True)
@slash_option(name="instructions", description="What instructions would you write out for completing the task? "
                                               "(automated if left blank)",
              opt_type=OptionType.STRING, required=True)
@slash_option(name="item2", description="Specify an item trainers must turn in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete = True)
@slash_option(name="item2_quantity", description="How many of item2 must be turned in?",
              opt_type=OptionType.INTEGER, required=False)
@slash_option(name="item3", description="Specify an item trainers must turn in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete = True)
@slash_option(name="item3_quantity", description="How many of item3 must be turned in?",
              opt_type=OptionType.INTEGER, required=False)
@slash_option(name="item4", description="Specify an item trainers must turn in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete = True)
@slash_option(name="item4_quantity", description="How many of item4 must be turned in?",
              opt_type=OptionType.INTEGER, required=False)
@slash_option(name="item5", description="Specify an item trainers must turn in to complete this quest",
              opt_type=OptionType.STRING, required=False, autocomplete = True)
@slash_option(name="item5_quantity", description="How many of item5 must be turned in?",
              opt_type=OptionType.INTEGER, required=False)
@check(is_admin())
@command_handler
async def create_craft_task(ctx: SlashContext, task_id: str, turn_available: int, difficulty: str,
                            item1: str, item1_quantity: int, instructions: str = None,
                            item2: str = None, item2_quantity: int = 0, item3: str = None, item3_quantity: int = 0,
                            item4: str = None, item4_quantity: int = 0, item5: str = None, item5_quantity: int = 0):
    await ctx.defer(ephemeral=True)

    return_fields = create_craft_task_backend(taskId=task_id,
                                              turn_available=turn_available,
                                              difficulty=TaskDifficulty(difficulty),
                                              instructions=instructions,
                                              item1=item1,
                                              item1_quantity=item1_quantity,
                                              item2=item2,
                                              item2_quantity=item2_quantity,
                                              item3=item3,
                                              item3_quantity=item3_quantity,
                                              item4=item4,
                                              item4_quantity=item4_quantity,
                                              item5=item5,
                                              item5_quantity=item5_quantity)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""lab_journal"""


@dtd.subcommand(sub_cmd_name="lab_journal",
                sub_cmd_description="Check on the completion status of your lab assistant tasks")
@command_handler
async def lab_journal(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = lab_journal_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""endturn"""


@base_admin_command.subcommand(sub_cmd_name="endturn",
                   sub_cmd_description="Move to the next turn")
@command_handler
@check(is_admin())
async def endturn(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = endturn_backend()

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("endturnconfirmation")
async def endturn_callback(ctx: ComponentContext):
    await ctx.defer(edit_origin=True)

    return_fields = endturn_confirmed()

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""summer"""


@base_admin_command.subcommand(sub_cmd_name="summer",
                               sub_cmd_description="Start the summer off with a kaching")
@command_handler
@check(is_admin())
async def summer(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = summer_backend()

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("summerconfirmation")
async def summer_callback(ctx: ComponentContext):
    await ctx.defer(edit_origin=True)

    return_fields = summer_confirmed()

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""undo"""


@dtd.subcommand(sub_cmd_name="undo",
                sub_cmd_description="Undo the last action you took.")
@command_handler
async def undo_command(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = undo_backend(userid=str(ctx.author_id))

    await process_return_fields(ctx, return_fields)


@confirmation_message_callback("undoconfirmation")
async def undo_callback(ctx: ComponentContext, normalizedId: str):
    await ctx.defer(edit_origin=True)

    actionId = normalizedId.replace("_","-")
    return_fields = undo_confirmed(userid=str(ctx.author_id),
                                   actionId=actionId)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""lock_player"""


@botcmd.subcommand(sub_cmd_name="lock_player",
                sub_cmd_description="Lock a player for editing, so they cannot take any actions.")
@slash_option(name="player", description="Which player should be locked?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@check(is_developer())
@command_handler
async def lock_player(ctx: SlashContext, player: str):
    await ctx.defer(ephemeral=True)

    return_fields = lock_player_backend(userid=player, lockingPlayer=True)

    await process_return_fields(ctx, return_fields)


@botcmd.subcommand(sub_cmd_name="unlock_player",
                sub_cmd_description="Unlock a player so they can take actions again.")
@slash_option(name="player", description="Which player should be unlocked?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@check(is_developer())
@command_handler
async def unlock_player(ctx: SlashContext, player: str):
    await ctx.defer(ephemeral=True)

    return_fields = lock_player_backend(userid=player, lockingPlayer=False)

    await process_return_fields(ctx, return_fields)


@botcmd.subcommand(sub_cmd_name="lock_all_players",
                sub_cmd_description="Lock all player for editing, so they cannot take any actions.")
@check(is_developer())
async def lock_all_players(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = lock_all_players_backend(lockingPlayers=True)

    await process_return_fields(ctx, return_fields)


@botcmd.subcommand(sub_cmd_name="unlock_all_players",
                sub_cmd_description="Unlock all player for editing, so they can take actions again.")
@check(is_developer())
async def unlock_all_players(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = lock_all_players_backend(lockingPlayers=False)

    await process_return_fields(ctx, return_fields)


@botcmd.subcommand(sub_cmd_name="lock_state",
                sub_cmd_description="Lock a state file for editing.")
@slash_option(name="state_file", description="Which file should be locked?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@check(is_developer())
@command_handler
async def lock_state(ctx: SlashContext, state_file: str):
    await ctx.defer(ephemeral=True)

    return_fields = lock_file_backend(filename=state_file, lockingFile=True)

    await process_return_fields(ctx, return_fields)


@botcmd.subcommand(sub_cmd_name="unlock_state",
                sub_cmd_description="Unlock a state file.")
@slash_option(name="state_file", description="Which player should be unlocked?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@check(is_developer())
@command_handler
async def unlock_state(ctx: SlashContext, state_file: str):
    await ctx.defer(ephemeral=True)

    return_fields = lock_file_backend(filename=state_file, lockingFile=False)

    await process_return_fields(ctx, return_fields)


@botcmd.subcommand(sub_cmd_name="lock_all_caches",
                sub_cmd_description="Lock all caches for editing, so nobody can take any actions.")
@check(is_developer())
@command_handler
async def lock_all_caches(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = lock_all_caches_backend(lockingCaches=True)

    await process_return_fields(ctx, return_fields)


@botcmd.subcommand(sub_cmd_name="unlock_all_caches",
                sub_cmd_description="Unlock all caches for editing, so players can take actions again.")
@check(is_developer())
@command_handler
async def unlock_all_caches(ctx: SlashContext):
    await ctx.defer(ephemeral=True)

    return_fields = lock_all_caches_backend(lockingCaches=False)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""download_state_file"""


@botcmd.subcommand(sub_cmd_name="download_state_file",
                   sub_cmd_description="Download a state file.")
@slash_option(name="state_file", description="Which file will you download?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@check(is_developer())
@command_handler
async def download_state_file_command(ctx: SlashContext, state_file: str):
    await ctx.defer(ephemeral=True)

    return_fields = download_state_file_backend(state_file)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""update_player_file"""


@botcmd.subcommand(sub_cmd_name="update_player_file",
                   sub_cmd_description="Upload a file to replace a player's current file.")
@slash_option(name="player", description="Which player will you update? Only locked players are allowed.",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="file", description="The replacement player file.",
              opt_type=OptionType.ATTACHMENT, required=True)
@check(is_developer())
@command_handler
async def update_player_file(ctx: SlashContext, player: str, file: Attachment):
    await ctx.defer(ephemeral=True)

    return_fields = await update_player_file_backend(player, file)

    await process_return_fields(ctx, return_fields)


@botcmd.subcommand(sub_cmd_name="update_state_file",
                   sub_cmd_description="Upload a file to replace a current state file.")
@slash_option(name="state", description="Which state will you update? Only locked files are allowed.",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@slash_option(name="file", description="The replacement state file.",
              opt_type=OptionType.ATTACHMENT, required=True)
@check(is_developer())
@command_handler
async def update_state_file(ctx: SlashContext, state: str, file: Attachment):
    await ctx.defer(ephemeral=True)

    return_fields = await update_state_file_backend(state, file)

    await process_return_fields(ctx, return_fields)


# -------------------------------------------------------------------------------------------------------------------- #
"""pokedex"""


@info.subcommand(sub_cmd_name="pokedex",
                 sub_cmd_description="Get detailed information about a Pokemon.")
@slash_option(name="pokemon", description="Which Pokemon would you like to look up?",
              opt_type=OptionType.STRING, required=True, autocomplete=True)
@command_handler
async def pokedex_command(ctx: SlashContext, pokemon: str=None):
    await ctx.defer(ephemeral=True)

    return_fields = pokedex_backend(species=pokemon)

    await process_return_fields(ctx, return_fields, ephemeral=True)


# -------------------------------------------------------------------------------------------------------------------- #
"""autocompletes"""


@autocomplete_field(lock_player, "player")
@autocomplete_handler()
def autocomplete_all_players(ctx: AutocompleteContext):
    """Fetch a list of all players."""
    playerRegistry = PlayerRegistry.load()
    options = []
    for discordId, registryEntry in playerRegistry:
        name = f"{registryEntry.playerName} ({registryEntry.discordName})"
        value = discordId
        match_words = ([registryEntry.playerName, registryEntry.discordName] +
                       registryEntry.playerName.split(" ") +
                       registryEntry.discordName.split(" "))
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options


@autocomplete_field(unlock_player, "player")
@autocomplete_field(update_player_file, "player")
@autocomplete_handler()
def autocomplete_locked_players(ctx: AutocompleteContext):
    """Fetch a list of all players that are locked."""
    return lockedplayers4autocomplete()


@autocomplete_field(trade_item_command, "recipient")
@autocomplete_field(trade_money_command, "recipient")
@autocomplete_field(trade_card_command, "recipient")
@autocomplete_field(trade_pokemon_command, "recipient")
@autocomplete_handler()
def autocomplete_other_players(ctx: AutocompleteContext):
    """Fetch a list of all players other than the caller."""
    playerRegistry = PlayerRegistry.load()
    options = []
    for discordId, registryEntry in playerRegistry:
        if discordId == str(ctx.author_id):
            continue
        name = f"{registryEntry.playerName} ({registryEntry.discordName})"
        value = discordId
        match_words = ([registryEntry.playerName, registryEntry.discordName] +
                       registryEntry.playerName.split(" ") +
                       registryEntry.discordName.split(" "))
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options


@autocomplete_field(pokedex_command, "pokemon")
@autocomplete_field(create_species_catch_task, "species1")
@autocomplete_field(create_species_catch_task, "species2")
@autocomplete_field(create_species_catch_task, "species3")
@autocomplete_field(create_species_catch_task, "species4")
@autocomplete_field(create_species_catch_task, "species5")
@autocomplete_handler(use_cache=False)
def autocomplete_all_pokemon(ctx: AutocompleteContext):
    """Fetch a list of all Pokemon."""

    pokemon = allpokemon4autocomplete(str(ctx.author_id))

    return pokemon


@autocomplete_field(travel_command, "destination")
@autocomplete_handler(use_cache=False)
def autocomplete_travel_destinations(ctx: AutocompleteContext):
    """Fetch a list of all adjacent tiles to move to."""
    return movedestinations4autocomplete(userid=str(ctx.author_id))


@autocomplete_field(lock_state, "state_file")
@autocomplete_field(download_state_file_command, "state_file")
@autocomplete_handler()
def autocomplete_all_state_files(ctx: AutocompleteContext):
    """Fetch a list of all state files."""
    options = []
    for state_file in ALL_STATE_FILES:
        options.append({
            "name": state_file,
            "value": str(state_file),
            "match_words": state_file.split("_")
        })
    return options


@autocomplete_field(unlock_state, "state_file")
@autocomplete_field(update_state_file, "state")
@autocomplete_handler()
def autocomplete_locked_state_files(ctx: AutocompleteContext):
    """Fetch a list of all state files that are locked."""
    return lockedfiles4autocomplete()


@autocomplete_field(register_fn, "starter")
@autocomplete_field(register_fn, "second_starter")
@autocomplete_handler()
def autocomplete_available_starters(ctx: AutocompleteContext):
    """Fetch a list of available starters based on a player's chosen registration"""

    return starters4autocomplete()


@autocomplete_field(third_badge_reward, "pokemon")
@autocomplete_handler()
def autocomplete_first_stage_pokemon_plus_utility(ctx: AutocompleteContext):
    """Fetch a list of all pokemon extant in DtD that are in their first stage, PLUS badge 3 utility pokemon"""

    return first_stages4autocomplete(addGymUtilityMons=True)


@autocomplete_field(prize_pokemon, "pokemon")
@autocomplete_handler()
def autocomplete_profession2_rewards(ctx: AutocompleteContext):
    """Fetch a list of all the profession level 2 rewards available for the player based on their specializations"""

    return profession2_prizes4autocomplete(str(ctx.author_id))


@autocomplete_field(nickname, "pokemon")
@autocomplete_field(sprite_override, "pokemon")
@autocomplete_handler()
def autocomplete_party(ctx: AutocompleteContext):
    """Fetch a list of all pokemon in the player's party as it was at the start of the turn"""

    party = party4autocomplete(str(ctx.author.id))

    return party

@autocomplete_field(use_tm_command, "pokemon")
@autocomplete_field(daycare, "pokemon")
@autocomplete_handler()
def autocomplete_current_pokemon_plus_pending(ctx: AutocompleteContext):
    """Fetch a list of all Pokemon in the player's party, including Pokemon incoming from the box."""

    party = currentparty4autocomplete(str(ctx.author_id), pendingFromBox=True)

    return party

@autocomplete_field(choose_ace_pokemon, "pokemon")
@autocomplete_handler()
def autocomplete_eligible_ace_pokemon(ctx: AutocompleteContext):
    """Fetch a list of all Pokemon in the player's party that are eligible to be chosen as an Ace Pokemon."""

    eligibleAces = eligible_ace_pokemon_autocomplete(str(ctx.author_id), pendingFromBox=True)

    return eligibleAces

@autocomplete_field(choose_hotshot_pokemon, "pokemon")
@autocomplete_handler()
def autocomplete_eligible_hotshot_pokemon(ctx: AutocompleteContext):
    """Fetch a list of all Pokemon in the player's party that are eligible to be chosen as a Hotshot Pokemon."""

    eligibleHotshots = eligible_hotshot_pokemon_autocomplete(str(ctx.author_id), pendingFromBox=True)

    return eligibleHotshots


@autocomplete_field(heart_scale_command, "pokemon")
@autocomplete_handler()
def autocomplete_current_battle_pokemon(ctx: AutocompleteContext):
    """Fetch a list of all battling Pokemon in the player's party."""

    party = currentparty4autocomplete(str(ctx.author_id), battleOnly=True)

    return party

@autocomplete_field(heart_scale_command, "move")
@autocomplete_handler()
def autocomplete_heart_scale_moves(ctx: AutocompleteContext):
    """Fetch a list of all Heart Scale moves a Pokemon can learn."""

    if len(ctx.args) < 1:
        return [{
            "name": ("You must select which Pokemon you're teaching first. "
                     "Please delete the command and try again."),
            "value": "",
            "match_words": ""
        }]

    moves = heartscalemoves4autocomplete(userid=str(ctx.author_id), pkmnId=ctx.args[0])

    return moves

@autocomplete_field(complete_gym_challenge, "plushie1")
@autocomplete_field(complete_gym_challenge, "plushie2")
@autocomplete_field(complete_gym_challenge, "plushie3")
@autocomplete_handler()
def autocomplete_gym_plushies(ctx: AutocompleteContext):
    """Fetch a list of all plushies given by the gym specified in argument 0"""

    if len(ctx.args) < 1 or ctx.args[0] not in [b.value for b in Badge]:
        return [{
            "name": "You must select which badge you're giving out first. "
                    "Please delete the command and try again.",
            "value": "",
            "match_words": []
        }]

    options = plushies4autocomplete(badge=ctx.args[0])

    return options

@autocomplete_handler()
def autocomplete_currentparty(ctx: AutocompleteContext):
    """Fetch a list of all pokemon in the player's current party"""

    party = currentparty4autocomplete(str(ctx.author.id))

    return party

@autocomplete_field(evolve_command, "pokemon")
@autocomplete_field(release_command, "pokemon")
@autocomplete_field(turn_in_starter, "pokemon")
@autocomplete_handler()
def autocomplete_currentpokemon(ctx: AutocompleteContext):
    """Fetch a list of all Pokemon the player currently has."""

    pokemon = currentpokemon4autocomplete(str(ctx.author_id))

    return pokemon

@autocomplete_field(unrated, "opponent")
@autocomplete_field(unrated_multi, "opponent")
@autocomplete_field(unrated_multi, "ally")
@autocomplete_field(unrated_multi, "opponent_two")
@autocomplete_field(duel, "opponent")
@autocomplete_field(skit, "opponent")
@autocomplete_field(third_badge_reward, "trainer")
@autocomplete_field(peek, "player")
@autocomplete_handler()
def autocomplete_trainers(ctx: AutocompleteContext):
    """Fetch a list of all trainers playing Destined to Defend"""

    options = trainers4autocomplete()

    return options

@autocomplete_field(cancel, "battle")
@autocomplete_field(report_result, "battle")
@autocomplete_handler()
def autocomplete_my_battles(ctx: AutocompleteContext):
    """Fetch a list of all battles in active_battles that the user is involved in"""

    options = mybattles4autocomplete(str(ctx.author.id), only_unconfirmed=False)

    return options

@autocomplete_field(respond, "challenge")
@autocomplete_handler()
def autocomplete_my_unconfirmed_battles(ctx: AutocompleteContext):
    """Fetch a list of only the battles that the user has yet to RSVP for"""

    options = mybattles4autocomplete(str(ctx.author.id), only_unconfirmed=True)

    return options

@autocomplete_field(complete_gym_challenge, "trainer")
@autocomplete_handler()
def autocomplete_gym_challengers(ctx: AutocompleteContext):
    """Fetch a list of all the trainers who have pending challenges and which gym they're challenging"""

    options = gymchallengers4autocomplete()

    return options

@autocomplete_field(fishing_command, "tile")
@autocomplete_handler()
def autocomplete_fishing_tiles(ctx: AutocompleteContext):
    """Fetch a list of tiles to fish on."""

    tiles = fishingtiles4autocomplete(str(ctx.author_id))

    return tiles

@autocomplete_field(haul_command, "tile")
@autocomplete_handler()
def autocomplete_fishing_tiles(ctx: AutocompleteContext):
    """Fetch a list of tiles to fish on."""

    tiles = fishingtiles4autocomplete(str(ctx.author_id), contest=True)

    return tiles

@autocomplete_field(catch_command, "pokemon")
@autocomplete_handler()
def autocomplete_catchable_pokemon(ctx: AutocompleteContext):
    """Fetch a list of Pokemon to be caught on this tile."""

    pokemon = catchablepokemon4autocomplete(str(ctx.author_id))

    return pokemon

@autocomplete_field(bug_catch_command, "pokemon")
@autocomplete_handler()
def autocomplete_catchable_bug_pokemon(ctx: AutocompleteContext):
    """Fetch a list of Bug Pokemon to be caught on this tile."""

    pokemon = catchablepokemon4autocomplete(str(ctx.author_id),
                                            contest=True,
                                            types=[EnergyType.Bug])

    return pokemon

@autocomplete_field(catch_command, "ball")
@autocomplete_handler()
def autocomplete_usable_balls(ctx: AutocompleteContext):
    """Fetch a list of Poke Balls usable on this tile."""

    species = ""
    if len(ctx.args) == 2:
        species = ctx.args[0]
    balls = pokeballs4autocomplete(str(ctx.author_id), species)

    return balls

@autocomplete_field(turn_in_task, "task")
@autocomplete_handler()
def autocomplete_available_tasks(ctx: AutocompleteContext):
    """Fetch a list of all the tasks a player can try to turn in."""

    tasks = availableTasks4autocomplete(str(ctx.author_id))

    return tasks

@autocomplete_field(turn_in_task, "pokemon1")
@autocomplete_field(turn_in_task, "pokemon2")
@autocomplete_field(turn_in_task, "pokemon3")
@autocomplete_field(turn_in_task, "pokemon4")
@autocomplete_field(turn_in_task, "pokemon5")
@autocomplete_field(turn_in_task, "pokemon6")
@autocomplete_field(turn_in_task, "pokemon7")
@autocomplete_handler()
def autocomplete_all_owned_pokemon(ctx: AutocompleteContext):
    """Fetch a list of all the pokemon a trainer owns."""

    pokemon = allOwnedPokemon4autocomplete(str(ctx.author_id))

    return pokemon

@autocomplete_field(create_craft_task, "item1")
@autocomplete_field(create_craft_task, "item2")
@autocomplete_field(create_craft_task, "item3")
@autocomplete_field(create_craft_task, "item4")
@autocomplete_field(create_craft_task, "item5")
@autocomplete_handler()
def autocomplete_all_items(ctx: AutocompleteContext):
    """Fetch a list of all the items in the entire catalog."""

    items = allItems4autocomplete()

    return items

@autocomplete_field(create_survey_search_task, "specific_tile1")
@autocomplete_field(create_survey_search_task, "specific_tile2")
@autocomplete_field(create_survey_search_task, "specific_tile3")
@autocomplete_field(create_survey_search_task, "specific_tile4")
@autocomplete_field(create_survey_search_task, "specific_tile5")
@autocomplete_field(move_ultra_beasts, "new_coordinates")
@autocomplete_handler()
def autocomplete_all_tiles(ctx: AutocompleteContext):
    """Fetch a list of all the tiles in the entire world map."""

    tiles = allTiles4autocomplete()

    return tiles

@autocomplete_field(create_survey_search_task, "terrain1")
@autocomplete_field(create_survey_search_task, "terrain2")
@autocomplete_field(create_survey_search_task, "terrain3")
@autocomplete_handler()
def autocomplete_all_terrains(ctx: AutocompleteContext):
    """Fetch a list of all the terrains in the game."""

    terrains = allTerrains4autocomplete()

    return terrains

@autocomplete_field(surveylist_command, "biome")
@autocomplete_handler()
def autocomplete_found_terrains(ctx: AutocompleteContext):
    """Fetch a list of all found terrains in the game."""

    terrains = foundTerrains4autocomplete()

    return terrains

@autocomplete_field(study, "opponent")
@autocomplete_handler()
def autocomplete_opponents_this_turn(ctx: AutocompleteContext):
    """Fetch a list of the names of all the trainers the player has faced this turn."""

    opponents = opponents_this_turn4autocomplete(str(ctx.author_id))

    return opponents

@autocomplete_field(transit, "destination")
@autocomplete_handler()
def autocomplete_transit_destinations(ctx: AutocompleteContext):
    """Fetch a list of the places a player could get to via transit from their current tile."""

    destinations = transit_destinations4autocomplete(str(ctx.author_id))

    return destinations

@autocomplete_field(store_command, "pokemon")
@autocomplete_handler()
def autocomplete_unboxed_pokemon(ctx: AutocompleteContext):
    """Fetch a list of all the player's Pokemon not in the box."""

    pokemon = unboxedpokemon4autocomplete(str(ctx.author_id))

    return pokemon

@autocomplete_field(retrieve_command, "pokemon")
@autocomplete_handler()
def autocomplete_boxed_pokemon(ctx: AutocompleteContext):
    """Fetch a list of all the player's Pokemon in the box."""

    pokemon = boxedpokemon4autocomplete(str(ctx.author_id))

    return pokemon

@autocomplete_field(trade_item_command, "item")
@autocomplete_handler()
def autocomplete_tradeable_items(ctx: AutocompleteContext):
    """Fetch a list of all items the player can trade."""

    items = tradeableitems4autocomplete(str(ctx.author_id))

    return items

@autocomplete_field(craft, "item1")
@autocomplete_field(craft, "item2")
@autocomplete_field(craft, "item3")
@autocomplete_field(craft, "item4")
@autocomplete_handler()
def autocomplete_available_crafts(ctx: AutocompleteContext):
    """Fetch a list of all the crafts a player can make and their resource costs."""

    pokemon = available_crafts4autocomplete(str(ctx.author_id), ctx.args)

    return pokemon

@autocomplete_field(craft, "refunded_resource")
@autocomplete_handler()
def autocomplete_mats_listed_for_use(ctx: AutocompleteContext):
    """Fetch a list of all the materials used in this craft command that can be refunded."""

    pokemon = mats_in_this_craft4autocomplete(str(ctx.author_id), ctx.args)

    return pokemon


@autocomplete_field(trade_card_command, "card")
@autocomplete_handler()
def autocomplete_tradeable_cards(ctx: AutocompleteContext):
    """Fetch a list of all cards the player can trade."""

    cards = tradeablecards4autocomplete(str(ctx.author_id))

    return cards

@autocomplete_field(view_card, "card")
@autocomplete_field(sell_card, "card")
@autocomplete_handler()
def autocomplete_owned_cards(ctx: AutocompleteContext):
    """Fetch a list of all cards the player owns."""

    cards = ownedCards4autocomplete(str(ctx.author_id))

    return cards

@autocomplete_field(refund_gimmick_cards, "card1")
@autocomplete_field(refund_gimmick_cards, "card2")
@autocomplete_field(refund_gimmick_cards, "card3")
@autocomplete_field(refund_gimmick_cards, "card4")
@autocomplete_handler()
def autocomplete_owned_gimmick_cards(ctx: AutocompleteContext):
    """Fetch a list of all cards the player owns."""

    cards = ownedCards4autocomplete(str(ctx.author_id), gimmicksOnly=True)

    return cards

@autocomplete_field(trade_pokemon_command, "pokemon")
@autocomplete_handler()
def autocomplete_tradeable_pkmn(ctx: AutocompleteContext):
    """Fetch a list of all Pokemon you can trade."""

    pokemon = tradeablepkmn4autocomplete(str(ctx.author_id))

    return pokemon

@autocomplete_field(receive_pokemon_command, "pokemon")
@autocomplete_handler()
def autocomplete_received_pkmn_trades(ctx: AutocompleteContext):
    """Fetch a list of all received trade offers for Pokemon."""

    tradeactions = receivedtrades4autocomplete(str(ctx.author_id))

    return tradeactions

@autocomplete_field(item_market, "item")
@autocomplete_handler()
def autocomplete_item_market_inventory(ctx: AutocompleteContext):
    """Fetch a list of all the things one can buy from the Item Market."""

    items = shopInventory4autocomplete(shop=Shop.Item, userid=str(ctx.author_id))

    return items

@autocomplete_field(wilds_shop, "item")
@autocomplete_handler()
def autocomplete_wilds_shop_inventory(ctx: AutocompleteContext):
    """Fetch a list of all the things one can buy from the Wilds Shop."""

    items = shopInventory4autocomplete(shop=Shop.Wilds, userid=str(ctx.author_id))

    return items

@autocomplete_field(card_market, "card")
@autocomplete_handler()
def autocomplete_card_market_inventory(ctx: AutocompleteContext):
    """Fetch a list of all the cards one can buy from the Card Market."""

    items = shopInventory4autocomplete(shop=Shop.Card, userid=str(ctx.author_id))

    return items

@autocomplete_field(angler_store, "item")
@autocomplete_handler()
def autocomplete_angler_store_inventory(ctx: AutocompleteContext):
    """Fetch a list of all the items one can buy from the Angler Store."""

    items = shopInventory4autocomplete(shop=Shop.Fishing, userid=str(ctx.author_id))

    return items

@autocomplete_field(bugcatcher_emporium, "item")
@autocomplete_handler()
def autocomplete_bugcatcher_emporium_inventory(ctx: AutocompleteContext):
    """Fetch a list of all the items one can buy from the Bug Catcher Emporium."""

    items = shopInventory4autocomplete(shop=Shop.Bug, userid=str(ctx.author_id))

    return items

@autocomplete_field(archaeologist_exchange, "item")
@autocomplete_handler()
def autocomplete_archaeologist_exchange_inventory(ctx: AutocompleteContext):
    """Fetch a list of all the items one can buy from the Archaeologist Exchange."""

    items = shopInventory4autocomplete(shop=Shop.Fossil, userid=str(ctx.author_id))

    return items

@autocomplete_field(ace_battleware, "item")
@autocomplete_handler()
def autocomplete_ace_battleware_inventory(ctx: AutocompleteContext):
    """Fetch a list of all the items one can buy from the Ace Battleware."""

    items = shopInventory4autocomplete(shop=Shop.Ace, userid=str(ctx.author_id))

    return items

@autocomplete_field(use_tm_command, "tm")
@autocomplete_handler()
def autocomplete_tms(ctx: AutocompleteContext):
    """Fetch a list of all the player's TMs."""

    tms = tms4autocomplete(str(ctx.author_id))

    return tms

@autocomplete_field(use_consumable_command, "item")
@autocomplete_handler()
def autocomplete_consumables(ctx: AutocompleteContext):
    """Fetch a list of all the player's consumable items."""

    consumables = consumables4autocomplete(str(ctx.author_id))

    return consumables

@autocomplete_field(voucher, "voucher")
@autocomplete_handler()
def autocomplete_vouchers(ctx: AutocompleteContext):
    """Fetch a list of all the vouchers the player has in their inventory."""
    vouchers = vouchers4autocomplete(str(ctx.author_id))

    return vouchers

@autocomplete_field(voucher, "reward")
@autocomplete_handler()
def autocomplete_voucher_rewards(ctx: AutocompleteContext):
    """Fetch a list of all the possible rewards for a voucher"""
    rewards = voucher_rewards4autocomplete(ctx.args[0])

    return rewards

@autocomplete_field(complete_promotion_duel, "challenge")
@autocomplete_handler()
def autocomplete_promotion_duel_challenges(ctx: AutocompleteContext):
    """Fetch a list of all the challenges that have come in for promotion duels so far this turn."""
    challenges = breakchallengers4autocomplete()

    return challenges

@autocomplete_field(complete_ultra_expedition, "expedition")
@autocomplete_handler()
def autocomplete_promotion_duel_challenges(ctx: AutocompleteContext):
    """Fetch a list of all the ultra expeditions that have been started so far this turn."""
    challenges = ultraExpeditions4autocomplete()

    return challenges

@autocomplete_field(finish_wild_battle_command, "player")
@autocomplete_handler()
def autocomplete_gyarados_battles(ctx: AutocompleteContext):
    """Fetch a list of all players battling a Gyarados."""
    battles = gyarados4autocomplete()

    return battles

@autocomplete_field(excavate_redeem_command, "item")
@autocomplete_handler()
def autocomplete_excavate_items(ctx: AutocompleteContext):
    """Fetch a list of all items the player can trade in for credit."""
    items = fossileventitems4autocomplete(str(ctx.author_id))

    return items

@autocomplete_field(restore_command, "item")
@autocomplete_handler()
def autocomplete_restore_ancient_items(ctx: AutocompleteContext):
    """Fetch a list of all ancient items that can be restored."""
    items = restoreItems4autocomplete(str(ctx.author_id))

    return items

@autocomplete_field(move_ultra_beasts, "old_coordinates")
@autocomplete_handler()
def autocomplete_restore_ancient_items(ctx: AutocompleteContext):
    """Fetch a list of the tiles where ultra wormholes can be found."""
    items = ubLocations4autocomplete()

    return items
# -------------------------------------------------------------------------------------------------------------------- #
"""hooks"""


@component_callback(hookCallbackRegex)
async def hook_button_callback(ctx: ComponentContext):
    await ctx.defer(edit_origin=True)
    
    await handleHookButtonCallback(ctx)


# -------------------------------------------------------------------------------------------------------------------- #



# Load anything we need from /gamedata.
loadWorldData()
populateShops()

# Initialize the player and state caches.
initialize_caches()

# Register hooks.
registerHooks()

# Any special cleanup.
startup_cleanup()

# Start!

if __name__ == "__main__":
    bot.start(private_bot_token)
