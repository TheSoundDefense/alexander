from interactions import Embed

from coreclasses.Action import TransitAction
from coreclasses.GameState import GameState
from coreclasses.Player import CurrentPlayer, BasePlayer
from coreclasses.Tile import Tile
from enums.messages import CardType, ReturnField
from enums.player import Currency
from enums.world import TransportationType
from info.world import Flyways, Ferries, TaxiRoutes
from utils.action_guards import execute_single_player_checks, ActionGuard
from utils.compare import updateDictofLists
from utils.message_utils import clean_and_split, error_embed, unreachable_code_embed


def transit_backend(userid: str, destination: str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()
    destination, transport = destination.split('|', 1)
    destinationName = Tile.fromCoords(destination).getDisplayString()
    transport = TransportationType(transport)

    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    # Get info on the transportation system and cost
    if transport == TransportationType.DodrioTaxi:
        network = TaxiRoutes
        price = currentPlayer.taxiPrice
    elif transport == TransportationType.Flyway:
        network = Flyways
        updateDictofLists(network, gamestate.newFlyways)
        price = 0
    elif transport == TransportationType.Ferry:
        network = Ferries
        updateDictofLists(network, gamestate.newFerries)
        price = 400
    else:
        return unreachable_code_embed()

    # Make sure the player is authorized for public transportation
    if currentPlayer.explorerLevel < 1:
        return error_embed(f"As a feeble Backyarder, you can't be trusted to properly use public transportation. "
                           f"Go do some exploration and prove your worth.")

    # Make sure the route is feasible
    if not currentPlayer.currentTile.getCoordsString() in network:
        return error_embed(f"{currentPlayer.currentTile.getDisplayString()} is not in the {transport.value} network.")
    if destination not in network[currentPlayer.currentTile.getCoordsString()]:
        return error_embed(f"{destinationName} is not a valid {transport.value} "
                           f"destination from {currentPlayer.currentTile.getDisplayString()}.")

    # For flyways, make sure the player can fly
    if transport == TransportationType.Flyway and not currentPlayer.fly:
        return error_embed("You can only use flyways if you have a Pokemon that can fly!")

    # Make sure the player has enough money
    if currentPlayer.currency[Currency.LeaguePoints] < price:
        return error_embed(f"You can't pay the {transport.value} fare :(\n"
                           f"This route costs {price} LP, and you only have "
                           f"{currentPlayer.currency[Currency.LeaguePoints]} LP.")

    # Make sure the player has enough movement
    if currentPlayer.movement < 1 and currentPlayer.routeMovement < 1 and not currentPlayer.rideBonusAvailable:
        return error_embed("You don't have any movement left! Maybe you should rest for the turn...")

    # Create and queue the action
    action = TransitAction(destination=destination,
                           transportation=transport, # Older version had taxi attribute = False only for ferries
                           turn=gamestate.turn)
    player.queueAction(action)
    player.save()

    # Create an embed to send back to the player
    resembed = Embed(title="What is travel, anyways?",
                     description=f"No, I mean, think about it for a sec. You're going from one place to another, "
                                 f"but what even is a place? We're talking about coordinates on a big three-di-- "
                                 f"no, four-dimensional grid. Why are we so picky about which coordinates we're at? "
                                 f"I mean, ok, maybe I don't want to get too far away from the Earth's crust, "
                                 f"fine. Or under it.\n"
                                 f"...So maybe some coordinates are inherently preferable to others.\n"
                                 f"But still, travel? I mean, if you think about it, everything is relative, isn't "
                                 f"it? Something to do with Poke-Newton's... Fourth Law of Moving, or something. Are "
                                 f"you moving to {destinationName}, or is the Earth under you being rotated to "
                                 f"bring {destinationName} closer to you? How would you know one way or the other? "
                                 f"Didn't Poke-Galileo have some thought experiment about this or something?\n"
                                 f"...Are we there yet?\n\n"
                                 f"Welcome to {destinationName}!\n"
                                 f"Your journey took 1 movement.\n"
                                 f"You paid {price} LP.",
                     color=CardType.Trainer)
    resembed.set_thumbnail('https://media.discordapp.net/attachments/1457436938456928431/1554521807816753283/'
                           'image.psd34.png?backend=b2&ex=6abd30c0&is=6abbdf40&hm=ea11466d82326bc105c32a5006f'
                           '1161e24032fe88751e3c10286cd7546b72b0e&=&format=webp&quality=lossless')

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields


def transit_destinations4autocomplete(userid):
    player = CurrentPlayer.load(userid)
    gamestate = GameState.load()
    options = []
    currentCoords = player.currentTile.getCoordsString()

    # Add Dodrio taxi routes
    if currentCoords in TaxiRoutes:
        for coords in TaxiRoutes[currentCoords]:
            price = player.taxiPrice
            tile_title = Tile.fromCoords(coords).getDisplayString()
            option = {'name': f"{tile_title} - {price} LP by Dodrio taxi",
                      'value': f"{coords}|{TransportationType.DodrioTaxi.value}",
                      'match_words': clean_and_split(tile_title)}
            options.append(option)

    # Add flyway routes
    flywayRoutes = Flyways
    updateDictofLists(flywayRoutes, gamestate.newFlyways)
    if currentCoords in flywayRoutes:
        for coords in flywayRoutes[currentCoords]:
            tile_title = Tile.fromCoords(coords).getDisplayString()
            option = {'name': f"{tile_title} - 0 LP by flyway",
                      'value': f"{coords}|{TransportationType.Flyway.value}",
                      'match_words': clean_and_split(tile_title)}
            options.append(option)

    # Add ferry routes
    ferryRoutes = Ferries
    updateDictofLists(ferryRoutes, gamestate.newFerries)
    if currentCoords in ferryRoutes:
        for coords in ferryRoutes[currentCoords]:
            tile_title = Tile.fromCoords(coords).getDisplayString()
            option = {'name': f"{tile_title} - 400 LP by ferry",
                      'value': f"{coords}|{TransportationType.Ferry.value}",
                      'match_words': clean_and_split(tile_title)}
            options.append(option)

    return options
