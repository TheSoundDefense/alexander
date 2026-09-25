from pathlib import Path

from interactions import Button, ButtonStyle, spread_to_rows, Embed

from commands.team_break import itemizeCards
from coreclasses.Player import BasePlayer
from coreclasses.Pokemon import Species, SpeciesMap, Pokemon
from coreclasses.Tile import Tile
from enums.messages import CardType, ReturnField
from enums.player import Start, Currency
from enums.pokemon import EnergyType, StarterType, PkmnRegStatus
from info.world import Cities
from utils.registry import PlayerRegistry, RegistryEntry
from utils.message_utils import error_embed, clean_and_split

class PendingRegistration:
    def __init__(self,
                 user_id: str,
                 user_name: str,
                 player_name: str,
                 start: Start,
                 start_coords: str,
                 first_type: EnergyType,
                 starter: Species,
                 second_type: EnergyType|None,
                 second_starter: Species|None):
        self.user_id = user_id
        self.user_name = user_name
        self.player_name = player_name
        self.start = start
        self.start_coords = start_coords
        self.first_type = first_type
        self.starter = starter
        self.second_type = second_type
        self.second_starter = second_starter


# This dictionary maps user IDs to their pending registrations.
RegistrationDict: dict[str, PendingRegistration] = {}


def register_backend(user_id: str,
                     user_name: str,
                     player_name: str,
                     start: Start,
                     start_coords: str,
                     first_type: EnergyType,
                     starter: str,
                     second_type: EnergyType,
                     second_starter: str) -> dict:
    """Adds a new user who is registering for Destined to Defend to the registered users log json."""


    registry = PlayerRegistry.load()

    # Make a note if the user already has an entry in the registry
    is_registered = False
    if user_id in registry:
        is_registered = True

    # # For use after registration period is over:
    # # New registrations only. Active players are not allowed to register.
    # if is_registered:
    #     return error_embed(f"You already have a character! Would you really have {registry[user_id].playerName} "
    #                        f"just... disappear?")

    # Make sure that another player hasn't created a player with this name already.
    # If it was the same player, we'll allow an overwrite.
    for reg_user_id, reg_user_info in registry:
        if reg_user_info.playerName == player_name and reg_user_id != user_id:
            msg = "There is already a player with this name! Please choose another."
            return {ReturnField.Message: msg}

    # Make sure this is an actual city they're starting in.
    if start_coords not in Cities:
        return error_embed("Your starting location is not a valid city.")

    # Make sure there's a second starter/type IFF player is a gym trainer
    if start != start.GymTrainer and (second_starter or second_type):
        return error_embed("Declaring a second starter or a second type are only for "
                           "players with the Gym Trainer start.")
    if start == start.GymTrainer and not second_starter:
        return error_embed("Gym trainers must select two starters before they set off on their journey.")

    # Get the starter(s)
    if starter not in SpeciesMap:
        return error_embed(f"{starter} is not a recognizable pokemon. Please make sure to pick one "
                           f"of the options provided in the dropdown menu.")
    if second_starter and not second_starter in SpeciesMap:
        return error_embed(f"{second_starter} is not a recognizable pokemon. Please make sure to pick one "
                           f"of the options provided in the dropdown menu.")
    starter = SpeciesMap[starter]
    if second_starter:
        second_starter = SpeciesMap[second_starter]

    # Make sure the starter matches the trainer's type
    if start == Start.Rookie and not StarterType.Rookie in starter.starterTypes:
        return error_embed(f"You signed up as a rookie, but {starter.displayName} is not a valid starter for rookies.")
    if start == Start.Inexperienced and not StarterType.Inexperienced in starter.starterTypes:
        return error_embed(f"You signed up as an inexperienced trainer, but {starter.displayName} is not a valid "
                           f"starter for inexperienced trainers.")
    if start == Start.GymTrainer and not StarterType.GymTrainer in starter.starterTypes:
        return error_embed(f"You signed up as a Gym trainer, but {starter.displayName} is not a valid starter "
                           f"for Gym trainers.")
    if start == Start.GymTrainer and not StarterType.GymTrainer in second_starter.starterTypes:
        return error_embed(f"You signed up as a Gym trainer, but {second_starter.displayName} is not a valid starter "
                           f"for Gym trainers.")

    # Make sure the first and second types are not the same
    if first_type == second_type:
        return error_embed("You selected the same type for both your first and second type specializations!")

    # Make sure the first and second starters are not the same unless it's a starter with a branching evolution path
    if starter == second_starter:
        branches = False
        if hasattr(starter, "evolutions"):
            if len(starter.evolutions) > 1:
                branches = True
            else:
                evolution = starter.evolutions[0]
                if hasattr(evolution, "evolutions"):
                    if len(evolution.evolutions) > 1:
                        branches = True
        if not branches:
            return error_embed(f"I'm sure you really love {starter.displayName} but "
                               f"sadly you can't have two of the same starter unless it has branching evolutions.")

    # Make sure the starter(s) match the typing(s) selected
    specializations = [first_type]
    if second_type:
        specializations.append(second_type)
    if start != Start.GymTrainer:
        if first_type not in starter.getFinalEvoTypes():
            return error_embed(f"A {first_type.name} specialist with a {starter.displayName} for a starter?\n"
                               f"You gotta be kiddin' me -- those types don't match at all!")
    else:
        if set(starter.getFinalEvoTypes()).isdisjoint(specializations):
            return error_embed(f"A {' and '.join([spec.name for spec in specializations])} specialist with a "
                               f"{starter.displayName} for a starter?\n"
                               f"You gotta be kiddin' me -- those types don't match at all!")
        if set(second_starter.getFinalEvoTypes()).isdisjoint(specializations):
            return error_embed(f"A {' and '.join([spec.name for spec in specializations])} specialist with a "
                               f"{second_starter.displayName} for a starter?\n"
                               f"You gotta be kiddin' me -- those types don't match at all!")

    # Make sure a second type is not being unnecessarily declared
    if start == Start.GymTrainer and second_type:
        for t in specializations:
            if t in starter.getAllTypes() and t in second_starter.getAllTypes():
                return error_embed(f"You don't need to declare both of your type specializations just yet -- you can "
                                   f"take both {starter.displayName} and {second_starter.displayName} as "
                                   f"starters with your {t.name} specialization alone.")

    # Create a PendingRegistration.
    new_registration = PendingRegistration(user_id=user_id,
                                           user_name=user_name,
                                           player_name=player_name,
                                           start=start,
                                           start_coords=start_coords,
                                           first_type=first_type,
                                           starter=starter,
                                           second_type=second_type,
                                           second_starter=second_starter)
    RegistrationDict[user_id] = new_registration

    # Create the "yes" and "no" buttons to be used in the confirmation message.
    buttons = spread_to_rows(
        Button(
            style=ButtonStyle.BLUE,
            label="Yes, register",
            custom_id="registration_confirm"
        ),
        Button(
            style=ButtonStyle.BLUE,
            label="No, cancel",
            custom_id="registration_cancel"
        ))

    warning_message = ""
    if is_registered:
        warning_message = ("**WARNING: you have already registered a character for this game. "
                           "Continuing will overwrite your existing character.**\n\n")
    if second_starter:
        starter_str = f"Starters: {starter.displayName} & {second_starter.displayName}"
    else:
        starter_str = f"Starter: {starter.displayName}"
    start_tile = Tile.fromCoords(start_coords)
    city_str = start_tile.getDisplayString()
    message = (f"{warning_message}"
               f"Your character information:\n\n"
               f"Name: {player_name}\n"
               f"Start: {start.name}\n"
               f"Starting city: {city_str}\n"
               f"{starter_str}\n\n"
               "Is this correct?")
    return {
        ReturnField.Message: message,
        ReturnField.Components: buttons
    }


def finalize_registration(user_id: str, user_name: str):
    try:
        user_registration = RegistrationDict[user_id]
    except KeyError:
        return "We seem to have misplaced your application. Sorry! Please try again."
    user_name = user_registration.user_name
    player_name = user_registration.player_name
    start = user_registration.start
    start_coords = user_registration.start_coords
    first_type = user_registration.first_type
    starter = user_registration.starter
    second_type = user_registration.second_type
    second_starter = user_registration.second_starter

    player_registry = PlayerRegistry.load()

    # Add the new player to the users list under the appropriate user's DiscordID
    new_player = RegistryEntry(playerName=player_name,
                               discordName=user_name)
    player_registry[user_id] = new_player

    # Save the user's registry with the new data
    player_registry.save()

    # Create a "players" directory if it doesn't exist yet
    directory = Path("players")
    directory.mkdir(exist_ok=True)

    # Create a new subdirectory within "players" for the new character
    new_character_dir = Path("players") / user_id
    new_character_dir.mkdir(parents=True, exist_ok=True)

    # Prepare for player creation
    specializations = [first_type]
    if second_type:
        specializations.append(second_type)

    # Create the BasePlayer object that will be stored.
    new_player = BasePlayer(discordId=user_id,
                            discordName=user_name,
                            playerName=player_name,
                            types=specializations,
                            start=start,
                            currentTile=Tile.fromCoords(start_coords))

    # Manage the player's starting LP
    if start == Start.Inexperienced:
        new_player.currency[Currency.LeaguePoints] = 0
    else:
        new_player.currency[Currency.LeaguePoints] = 500

    # Give the player their starter(s)
    starterObj = Pokemon.createNewCatch(species=starter.name,
                                        level=5,
                                        trainerName=player_name,
                                        registration=PkmnRegStatus.Battle,
                                        starter=True)
    new_player.team.append(starterObj)
    if second_starter:
        second_starterObj = Pokemon.createNewCatch(species=second_starter.name,
                                            level=5,
                                            trainerName=player_name,
                                            registration=PkmnRegStatus.Battle,
                                            starter=True)
        new_player.team.append(second_starterObj)

    # Give the player their TCG starter deck
    starterDeck = ("2 Staraptor xy8-127\n"
                   "3 Staravia sv1-149\n"
                   "4 Starly sv1-148\n"
                   "2 Noctowl sv5-127\n"
                   "2 Hoothoot sv5-126\n"
                   "2 Gumshoos sv3-177\n"
                   "3 Yungoos me1-109\n"
                   "2 Delcatty swsh8-211\n"
                   "2 Skitty sv5-130\n"
                   "4 Professor's Research zsv10pt5-85\n"
                   "2 Iono sv4pt5-80\n"
                   "3 Boss's Orders me2pt5-183\n"
                   "1 Team Skull Grunt sm1-133\n"
                   "4 Poké Ball me3-80\n"
                   "2 Earthen Vessel sv8pt5-106\n"
                   "2 Night Stretcher me2pt5-196\n"
                   "2 Leftovers sv3pt5-163\n"
                   "1 Counter Catcher sv4-160\n"
                   "1 Technical Machine: Evolution sv4-178")
    starterCards = itemizeCards(starterDeck)
    for card in starterCards:
        new_player.addItem(card)


    new_player.save()

    # Compose a confirmation embed to send back to the user.
    second_starter_str = ''
    if second_starter:
        second_starter_str = f" and {second_starter.displayName}"
    startName = 'ERROR'
    if start == Start.GymTrainer:
        startName = "a Gym trainer"
    elif start == Start.Inexperienced:
        startName = "an inexperienced trainer"
    elif start == Start.Rookie:
        startName = "a rookie trainer"
    start_tile = Tile.fromCoords(start_coords)
    city_str = start_tile.getDisplayString()
    embed = Embed(title="Welcome to the world of Pokemon!",
                  description=(f"You have registered your character {player_name} "
                               f"as {startName} in the Laurum Region. They will be setting off "
                               f"with their faithful {starter.displayName}{second_starter_str} "
                               f"from {city_str}.\n\n"
                               f"Get ready for a new Pokemon adventure!"),
                  color=CardType.Trainer)
    embed.set_thumbnail("https://media.discordapp.net/attachments/1457436938456928431/1542393339733872710/"
                        "image.psd26.png?ex=6a91113c&is=6a8fbfbc&hm=e0cdab5a0648cb2b590a325832b2b56045e13a"
                        "1e8432258bf6a4ecf090fae176&=&format=webp&quality=lossless")
    return {ReturnField.Embeds: [embed]}


def cancel_registration(user_id: str):
    RegistrationDict.pop(user_id, None)
    return {ReturnField.Message: "Your registration has been canceled."}


def starters4autocomplete() -> list[dict]:
    options = []
    for pokemon in SpeciesMap:
        pokemonSpecies = SpeciesMap[pokemon]
        starter_types = [t.replace("-"," ").title() for t in pokemonSpecies.starterTypes]
        if not starter_types:
            continue
        if StarterType.Rookie in pokemonSpecies.starterTypes:
            starterTypes_str = ''
        else:
            starterTypes_str =f" ({' | '.join(starter_types)})"
        pokemonName = pokemonSpecies.displayName
        option = {
            "name": pokemonName + starterTypes_str,
            "value": pokemon,
            "match_words": starter_types + clean_and_split(pokemonName)}
        options.append(option)
    return options
