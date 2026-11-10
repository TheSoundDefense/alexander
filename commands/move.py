from interactions import Embed

from coreclasses.Action import MoveAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Tile import Tile, WorldMap
from enums.messages import CardType, ReturnField
from enums.world import Direction, Terrain
from info.gyms import cities_to_badges
from utils.action_guards import ActionGuard, execute_single_player_checks
from utils.message_utils import error_embed

def getMovementCost(player: CurrentPlayer, destTile: Tile) -> tuple[int, int]:
    currentTile = player.currentTile
    movementCost = destTile.entryCost
    routeMovementCost = 0
    isRoute = currentTile.isRoute or destTile.isRoute
    isOceanRoute = currentTile.isOceanRoute or destTile.isOceanRoute
    acroBike = not not player.getItem("acro-bike")

    # If the player is moving to or from a hidden counterpart tile,
    # the movement may be free.
    if currentTile.row == destTile.row and currentTile.column == destTile.column:
        # If the destination is a hidden tile, and this player discovered
        # it, the movement cost is zero.
        discoverer = ""
        if destTile.isHidden:
            discoverer = GameState.load().getHiddenBiomeDiscoverer(destTile.getCoordsString())
        # If the current tile is a hidden tile, and this player discovered
        # it, the movement cost is zero.
        elif currentTile.isHidden:
            discoverer = GameState.load().getHiddenBiomeDiscoverer(currentTile.getCoordsString())
        if discoverer == player.discordId:
            return (0, 0)

    if player.routeMovement > 0:
        if isRoute or (isOceanRoute and player.surf):
            routeMovementCost = 1

    if acroBike:
        movementCost = max(1, movementCost - 1)
    if player.explorerLevel >= 6:
        movementCost = min(3, movementCost)

    return (movementCost, routeMovementCost)

def move_backend(userid: str, directionInt: int, forceNormal: bool, forceRoute: bool):
    ok, err = execute_single_player_checks(userid, [ActionGuard.MidAction(),
                                                    ActionGuard.AppliesAction])
    if not ok:
        return error_embed(err)

    if forceNormal and forceRoute:
        return error_embed("You can't force both normal movement and route "
                           "movement! Make up your mind!")

    currentPlayer = CurrentPlayer.load(userid)
    currentTile = currentPlayer.currentTile
    # If directionInt is 100 or greater, we're moving to a hidden tile.
    isHidden = directionInt >= 100
    if isHidden:
        directionInt -= 100
    if directionInt == 25:
        # The player is not moving in any direction and is moving to a
        # counterpart tile.
        destTile = currentTile.getCounterpart()
    else:
        direction = Direction(directionInt)
        destTile = (currentTile.getHiddenNeighbor(direction)
                    if isHidden
                    else currentTile.getNeighbor(direction))
    movementCost, routeMovementCost = getMovementCost(currentPlayer, destTile)

    if not routeMovementCost and currentPlayer.totalMovement < movementCost:
        errEmbed = Embed(title="Not enough movement!",
                         description=(f"Moving to this tile requires {movementCost} movement, "
                                      f"but you only have {currentPlayer.totalMovement} movement."),
                         color=CardType.Trainer)
        return {ReturnField.Embeds: [errEmbed]}

    # Determine how the movement will be paid for.
    movementUsed = 0
    rideBonusUsed = False
    routeMovementUsed = 0
    # If this is a route movement, all that gets used is the one
    # route movement.
    if not forceNormal and 0 < routeMovementCost < movementCost:
        routeMovementUsed = 1
    else:
        if not forceRoute:
            # Regular movement gets used first, then the ride bonus, then
            # route movement.
            if currentPlayer.movement >= movementCost:
                movementUsed = movementCost
            else:
                movementUsed = currentPlayer.movement
                movementCost -= movementUsed
                # Check for a Ride Pokemon bonus.
                if currentPlayer.rideBonusAvailable:
                    rideBonusUsed = True
                    movementCost -= 1
                # If there's any more cost left, use route movement.
                if movementCost > 0:
                    routeMovementUsed = movementCost
        else:
            # Route movement gets used first, then route movement, then
            # the ride bonus.
            if currentPlayer.routeMovement >= movementCost:
                routeMovementUsed = movementCost
            else:
                routeMovementUsed = currentPlayer.routeMovement
                movementCost -= routeMovementUsed
                if currentPlayer.movement >= movementCost:
                    movementUsed = movementCost
                else:
                    movementUsed = currentPlayer.movement
                    movementCost -= movementUsed
                    # At this point, we will have to use the ride bonus.
                    rideBonusUsed = True
                    movementCost -= 1

    # Create the MoveAction.
    basePlayer = BasePlayer.load(userid)
    moveAction = MoveAction(destTile=destTile,
                            turn=GameState.load().turn,
                            movementUsed=movementUsed,
                            rideBonusUsed=rideBonusUsed,
                            routeMovementUsed=routeMovementUsed)
    basePlayer.queueAction(moveAction)
    basePlayer.save()

    # Create the response embed.
    if rideBonusUsed:
        currentPlayer.rideBonusUsed = True
    remainingMovement = currentPlayer.movement - movementUsed + (1 if currentPlayer.rideBonusAvailable else 0)
    remainingRouteMovement = currentPlayer.routeMovement - routeMovementUsed
    totalMovementUsed = movementUsed + routeMovementUsed
    trekMessage = ""
    if totalMovementUsed <= 1:
        trekMessage = "After a leisurely stroll"
    elif totalMovementUsed == 2:
        trekMessage = "After a short walk"
    elif totalMovementUsed == 3:
        trekMessage = "After a vigorous hike"
    elif totalMovementUsed == 4:
        trekMessage = "After a difficult trek"
    elif totalMovementUsed == 5:
        trekMessage = "After an arduous journey"
    else:
        trekMessage = "After an exhausting slog"
    wildsPoint_str = ''
    if GameState.load().turn >= 5:
        wildsPoint_str = '\nYou got 1 Wilds Point!'
    gymMovementStr = ""
    if not currentPlayer.bonusGymMovementReceived:
        if len(currentPlayer.badges) >= 3:
            if destTile.getCoordsString() in cities_to_badges:
                if cities_to_badges[destTile.getCoordsString()] not in currentPlayer.badges:
                    gymMovementStr = ("\n\nSetting foot into a city with a new gym... "
                                    "it fills you with determination. You get "
                                    "+1 movement!")
                    remainingMovement += 1
    description = (f"{trekMessage}, you have arrived at {destTile.getDisplayString()}!\n\n"
                   f"You have {remainingMovement} movement and "
                   f"{remainingRouteMovement} route movement remaining."
                   f"{wildsPoint_str}"
                   f"{gymMovementStr}")
    embed = Embed(title="You made it!",
                  description=description,
                  color=CardType.Trainer)
    embed.set_thumbnail("https://static.vecteezy.com/system/resources/previews/035/157/354/non_2x/"
                        "cute-cartoon-map-illustration-2d-or-flat-design-style-with-ornament-on-the-map-children-style-use-for-icon-game-game-design-children-book-story-book-vector.jpg")
    return {ReturnField.Embeds: [embed]}

def movedestinations4autocomplete(userid: str):
    currentPlayer = CurrentPlayer.load(userid)
    currentTile = currentPlayer.currentTile
    neighbors = currentTile.getAllNeighbors()
    options = []
    # If the player is standing on (or in) a hidden biome, let them
    # move to the counterpart tile.
    counterpart = currentTile.getCounterpart()
    if counterpart:
        movementCost, routeMovementCost = getMovementCost(currentPlayer, counterpart)
        costString = f"{movementCost} movement"
        if 0 < routeMovementCost < movementCost:
            costString += f" / {routeMovementCost} route movement"
        name = f"{counterpart.getDisplayString()} ({costString})"
        # Some arbitrary value.
        value = 25
        if counterpart.isHidden:
            # We'll add 100, arbitrarily chosen.
            value += 100
        options.append({
            "name": name,
            "value": value,
            "match_words": name.split(" ")
        })
    for direction, neighbor in neighbors:
        movementCost, routeMovementCost = getMovementCost(currentPlayer, neighbor)
        costString = f"{movementCost} movement"
        if 0 < routeMovementCost < movementCost:
            costString += f" / {routeMovementCost} route movement"
        name = f"{direction.name}: {neighbor.getDisplayString()} ({costString})"
        value = direction.value
        if neighbor.isHidden:
            # We'll add 100, arbitrarily chosen.
            value += 100
        options.append({
            "name": name,
            "value": value,
            "match_words": name.split(" ")
        })
    return options
