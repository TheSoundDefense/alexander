from random import random

from interactions import Embed

from coreclasses.Action import RestoreAction
from coreclasses.GameState import GameState
from coreclasses.Item import Item, ItemCatalog
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import Pokemon, SpeciesMap
from enums.actions import ActionType
from enums.messages import CardType, ReturnField
from enums.player import Currency
from enums.pokemon import EnergyType, PkmnRegStatus
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.easy_button import build_easy_button
from utils.message_utils import clean_and_split, error_embed, unreachable_code_embed

plateMap: dict[str, str] = {
    "inc-blank-plate": "blank-plate",
    "inc-fist-plate": "fist-plate",
    "inc-sky-plate": "sky-plate",
    "inc-toxic-plate": "toxic-plate",
    "inc-earth-plate": "earth-plate",
    "inc-stone-plate": "stone-plate",
    "inc-insect-plate": "insect-plate",
    "inc-spooky-plate": "spooky-plate",
    "inc-iron-plate": "iron-plate",
    "inc-flame-plate": "flame-plate",
    "inc-splash-plate": "splash-plate",
    "inc-meadow-plate": "meadow-plate",
    "inc-zap-plate": "zap-plate",
    "inc-mind-plate": "mind-plate",
    "inc-icicle-plate": "icicle-plate",
    "inc-draco-plate": "draco-plate",
    "inc-dread-plate": "dread-plate",
    "inc-pixie-plate": "pixie-plate"
}

fossilMap: dict[str, str] = {
    "helix-fossil": "omanyte",
    "dome-fossil": "kabuto",
    "old-amber": "aerodactyl",
    "root-fossil": "lileep",
    "claw-fossil": "anorith",
    "skull-fossil": "cranidos",
    "armor-fossil": "shieldon",
    "cover-fossil": "tirtouga",
    "plume-fossil": "archen",
    "fossilized-bird": "dracozolt",
    "fossilized-fish": "arctovish",
    "fossilized-drake": "dracovish",
    "fossilized-dino": "arctozolt"
}

def getLastRestoreAction(basePlayer: BasePlayer) -> RestoreAction | None:
    for action in reversed(basePlayer.queuedActions):
        if isinstance(action, RestoreAction) and not action.resolved:
            return action
    return None

def restore_checks(userid: str, itemName: str):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(exceptFor=ActionType.Restore)])
    if not ok:
        return False, err

    if itemName not in plateMap and itemName not in fossilMap:
        return False, "That's not a restorable object! What are you trying to do?"

    currentPlayer = CurrentPlayer.load(userid)
    if itemName in plateMap:
        currentCredit = currentPlayer.currency[Currency.ArchaeologicalCredit]
        if currentCredit < 9:
            return False, ("You need at least 9 Archaeological Credit to restore "
                           f"an incomplete plate, but you only have {currentCredit} "
                           "Archaeological Credit.")
    else:
        if currentPlayer.currentTile.getCoordsString() != "33,14":
            return False, ("You can only restore fossilized Pokemon if you are in Breenth. "
                           "Better get moving!")

    return True, ''

def restore_backend(userid: str, itemName: str):
    basePlayer = BasePlayer.load(userid)
    lastRestoreAction = getLastRestoreAction(basePlayer)
    if lastRestoreAction:
        # Does the player still need to select a function for the
        # Pokemon?
        if not lastRestoreAction.restoredPokemon:
            return restore_prompt_for_slot(userid=userid,
                                           action=lastRestoreAction)
        # Does the player still need to choose a second
        # specialization?
        else:
            return restore_prompt_for_specialization(action=lastRestoreAction)

    ok, err = restore_checks(userid, itemName)
    if not ok:
        return error_embed(err)

    usedItem = Item(name=itemName, quantity=1)
    if itemName in plateMap:
        restoredItem = Item(name=plateMap[itemName], quantity=1)
        action = RestoreAction(turn=GameState.load().turn,
                               usedItem=usedItem,
                               restoredItem=restoredItem)
        basePlayer = BasePlayer.load(userid)
        basePlayer.queueAction(action)
        basePlayer.save()

        currentPlayer = CurrentPlayer.load(userid)
        currentCredit = currentPlayer.currency[Currency.ArchaeologicalCredit]
        usedItemName = ItemCatalog[itemName].displayName
        restoredItemName = restoredItem.displayName
        article = "an" if restoredItemName.lower()[0] in "aeiou" else "a"
        embed = Embed(title="Science is so amazing!",
                      description=(f"You have restored your {usedItemName} and "
                                   f"turned it into {article} {restoredItemName}! "
                                   "You can feel its mysterious power in your hands "
                                   "as you hold it...\n\n"
                                   f"You have {currentCredit} Archaeological Credit left."))
        embed.set_thumbnail("https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRcK2oVRZunbrEHHVm7OWIb12Zl8x8if-hG1hgx4bC_YA&s=10")
        return {ReturnField.Embeds: [embed]}
    # A Pokemon is being restored.
    restoredSpecies = fossilMap[itemName]
    action = RestoreAction(turn=GameState.load().turn,
                           usedItem=usedItem,
                           restoredSpecies=restoredSpecies,
                           resolved=False)
    basePlayer = BasePlayer.load(userid)
    basePlayer.queueAction(action)
    basePlayer.save()

    return restore_prompt_for_slot(userid, action)

def restore_prompt_for_slot(userid: str, action: RestoreAction):
    currentPlayer = CurrentPlayer.load(userid)
    pokemon = action.restoredSpecies

    # If the player already has two specializations, then this Pokemon
    # can only be a Battle Pokemon if one of its types matches one of
    # the player's specializations.
    canBattle = True
    if len(currentPlayer.types) == 2:
        allTypes = SpeciesMap[pokemon].getAllTypes()
        if set(currentPlayer.types).isdisjoint(allTypes):
            canBattle = False

    # Prompt the player for which kind of Pokemon this is: battle,
    # utility or trade.
    battleButton = build_easy_button("restoreregistration",
                                     "Battle",
                                     PkmnRegStatus.Battle.value)
    utilityButton = build_easy_button("restoreregistration",
                                      "Utility",
                                      PkmnRegStatus.Utility.value)
    tradeButton = build_easy_button("restoreregistration",
                                    "Trade",
                                    PkmnRegStatus.Trade.value)
    buttons = ([battleButton, utilityButton, tradeButton]
               if canBattle
               else [utilityButton, tradeButton])
    fossilName = action.usedItem.displayName
    pokemonName = SpeciesMap[pokemon].displayName
    regMessage = "" if canBattle else ("Because this Pokemon's types are not "
                                        "in your specializations, you cannot "
                                        "battle with this Pokemon.\n\n")
    typesMessage = ("battle, utility, or trade" if canBattle else "utility or trade")
    message = (f"You restored your {fossilName} into a {pokemonName}!\n\n"
                f"{regMessage}"
                f"Do you want this to be a {typesMessage} Pokemon?")
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def restore_slot_selected(userid: str, regStatus: str):
    basePlayer = BasePlayer.load(userid)
    lastRestoreAction = getLastRestoreAction(basePlayer)
    if not lastRestoreAction:
        return error_embed("Unresolved restore action not found.")
    pokemon = lastRestoreAction.restoredSpecies
    ball = "poke-ball"

    currentPlayer = CurrentPlayer.load(userid)

    regStatus = PkmnRegStatus(regStatus)
    level = CurrentPlayer.load(userid).level + 1
    shiny = random() >= 0.95
    # Create a Pokemon and add it to the action.
    newPokemon = Pokemon.createNewCatch(species=pokemon,
                                        level=level,
                                        trainerName=basePlayer.playerName,
                                        registration=regStatus,
                                        ball=ball,
                                        shiny=shiny)
    lastRestoreAction.restoredPokemon = newPokemon
    basePlayer.save()

    # If this is a trade or utility Pokemon, move on.
    if regStatus in [PkmnRegStatus.Utility, PkmnRegStatus.Trade]:
        lastRestoreAction.resolved = True
        basePlayer.save()
        return restore_finalize(lastRestoreAction)

    # If the new Pokemon is for battle, the type needs to match
    # the player's specializations.
    allTypes = SpeciesMap[pokemon].getAllTypes()
    if not set(currentPlayer.types).isdisjoint(allTypes):
        lastRestoreAction.resolved = True
        basePlayer.save()
        return restore_finalize(lastRestoreAction)

    # The player should not have two types at this point.
    if len(currentPlayer.types) == 2:
        return unreachable_code_embed()

    return restore_prompt_for_specialization(lastRestoreAction)

def restore_prompt_for_specialization(action: RestoreAction):
    # Create a button for every type this Pokemon has, and also
    # a cancel button if they change their minds.
    buttons = []
    allTypes = action.restoredPokemon.getAllTypes()
    for energyType in allTypes:
        label = f"Specialize in {energyType.value}"
        newButton = build_easy_button("restorespecialization",
                                      label,
                                      energyType.value)
        buttons.append(newButton)
    buttons.append(build_easy_button("restorespecialization",
                                     "Cancel",
                                     "cancel"))

    message = ("You do not share any specializations with this Pokemon. "
               "In order to battle with it, you must add one of its "
               "types to your specializations.\n\n"
               "Which type will you choose? If you don't want to pick "
               "these types, hit Cancel to specify another use for "
               "this Pokemon.")
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }

def restore_specialization_selected(userid: str, selection: str):
    basePlayer = BasePlayer.load(userid)
    lastRestoreAction = getLastRestoreAction(basePlayer)
    if not lastRestoreAction:
        return error_embed("Unresolved restore action not found.")

    if selection == "cancel":
        # Remove this Pokemon and go back to the registration
        # selection stage.
        lastRestoreAction.restoredPokemon = None
        basePlayer.save()
        return restore_prompt_for_slot(userid, lastRestoreAction)

    energyType = EnergyType(selection)
    lastRestoreAction.secondSpecialization = energyType
    lastRestoreAction.resolved = True
    basePlayer.save()

    return restore_finalize(lastRestoreAction)

def restore_finalize(action: RestoreAction):
    usedItem = action.usedItem.displayName
    restoredPokemon = action.restoredPokemon

    embed = Embed(title="Science is so amazing!",
                  description=(f"Through the power of raw science, your {usedItem} "
                               f"has been restored into a {restoredPokemon.displayName}!\n\n"
                               "Take good care of it - there aren't that many of "
                               "them around anymore!"),
                  color=CardType.Explorer)
    embed.set_thumbnail(restoredPokemon.speciesImageUrl)
    return {ReturnField.Embeds: [embed]}

def restoreItems4autocomplete(userid: str):
    # If the player is mid-restore, only show the item they are
    # restoring.
    basePlayer = BasePlayer.load(userid)
    lastRestoreAction = getLastRestoreAction(basePlayer)
    if lastRestoreAction:
        usedItem = lastRestoreAction.usedItem
        restoredPokemon = SpeciesMap[lastRestoreAction.restoredSpecies].displayName
        name = f"{usedItem.displayName} (restored to {restoredPokemon})"
        value = usedItem.name
        match_words = clean_and_split(usedItem.displayName)
        return [{
            "name": name,
            "value": value,
            "match_words": match_words
        }]

    options = []
    currentPlayer = CurrentPlayer.load(userid)
    for item in currentPlayer.inventory:
        if item.name not in plateMap and item.name not in fossilMap:
            continue
        if item.name in plateMap:
            restoredItemName = ItemCatalog[plateMap[item.name]].displayName
            name = f"{item.displayName} (restored to {restoredItemName})"
        else:
            restoredPokemon = SpeciesMap[fossilMap[item.name]].displayName
            name = f"{item.displayName} (restored to {restoredPokemon})"
        value = item.name
        match_words = clean_and_split(item.displayName)
        options.append({
            "name": name,
            "value": value,
            "match_words": match_words
        })
    return options
