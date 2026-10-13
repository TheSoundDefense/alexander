from interactions import Embed

from coreclasses.Action import DeleteMoveAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer, PlayerNotFoundException
from enums.messages import CardType, ReturnField
from info.pokemon import MoveNameMap
from utils.hooks import Hook

class ShinxRookieMoveHook(Hook):
    """The hook that prompts players to choose one move or another for
    their Rookie starter Shinx.
    """
    def check(self, userid) -> bool:
        try:
            basePlayer = BasePlayer.load(userid)
        except PlayerNotFoundException:
            self.dismiss(userid)
            return False
        # If this player did not have anything in the Rookie Shinx line
        # at the start of the turn, dismiss. They'll never have to worry
        # about this.
        shinxLine = ["shinx-rookie", "luxio-rookie", "luxray-rookie"]
        hasShinx = any([p for p in basePlayer.team + basePlayer.box
                        if p.species in shinxLine])
        if not hasShinx:
            self.dismiss(userid)
            return False

        # If they have already decided on both choices for Shinx,
        # dismiss.
        try:
            shinx = [p for p in basePlayer.team + basePlayer.box
                     if p.species in shinxLine][0]
        except IndexError:
            return False
        firstChoice = (("spark" in shinx.moves and "thunder-fang" not in shinx.moves) or
                       ("thunder-fang" in shinx.moves and "spark" not in shinx.moves))
        secondChoice = (("crunch" in shinx.moves and "wild-charge" not in shinx.moves) or
                        ("wild-charge" in shinx.moves and "crunch" not in shinx.moves))
        if firstChoice and secondChoice:
            self.dismiss(userid)
            return False

        # Look at the current state of their Shinx.
        currentPlayer = CurrentPlayer.load(userid)
        shinx = None
        for pkmn in currentPlayer.team + currentPlayer.box + currentPlayer.pendingFromBox:
            if pkmn.species in shinxLine:
                shinx = pkmn
                break
        if not shinx:
            return False

        # First choice?
        if "spark" in shinx.moves and "thunder-fang" in shinx.moves:
            return True
        # Second choice?
        if "crunch" in shinx.moves and "wild-charge" in shinx.moves:
            return True
        return False

    def respond(self, userid):
        # Obtain the Shinx.
        currentPlayer = CurrentPlayer.load(userid)
        shinxLine = ["shinx-rookie", "luxio-rookie", "luxray-rookie"]
        shinx = None
        for pkmn in currentPlayer.team + currentPlayer.box + currentPlayer.pendingFromBox:
            if pkmn.species in shinxLine:
                shinx = pkmn
                break
        if not shinx:
            return

        # Obtain the moves the player needs to choose from.
        moves = []
        if "spark" in shinx.moves and "thunder-fang" in shinx.moves:
            moves = ["spark", "thunder-fang"]
        elif "crunch" in shinx.moves and "wild-charge" in shinx.moves:
            moves = ["crunch", "wild-charge"]
        if not moves:
            return

        normalizedId = pkmn.id.replace("-","_")
        buttons = []
        for move in moves:
            normalizedMove = move.replace("-","_")
            buttons.append(self.createHookButton(MoveNameMap[move],
                                                 normalizedId,
                                                 normalizedMove))
        message = ("You must choose between one of the two moves below "
                   f"for {pkmn.displayName}. Which move will they learn?")
        return {
            ReturnField.Message: message,
            ReturnField.Components: buttons
        }

    def callback(self, userid, *args):
        pkmnId = args[0].replace("_","-")
        move = args[1].replace("_","-")

        firstChoiceMoves = ["spark", "thunder-fang"]
        secondChoiceMoves = ["crunch", "wild-charge"]
        if move in firstChoiceMoves:
            moves = firstChoiceMoves
        else:
            moves = secondChoiceMoves
        moveDeleted = [m for m in moves if m != move][0]

        basePlayer = BasePlayer.load(userid)
        currentPlayer = CurrentPlayer.load(userid)
        pkmn = currentPlayer.getPokemon(pkmnId)
        # Look for an existing DeleteMoveAction with one of the
        # relevant moves, and remove it.
        existingAction = None
        for action in basePlayer.queuedActions:
            if isinstance(action, DeleteMoveAction) and action.moveKept in moves:
                existingAction = action
                break
        if existingAction:
            basePlayer.queuedActions = [a for a in basePlayer.queuedActions
                                        if a.actionId != existingAction.actionId]

        action = DeleteMoveAction(turn=GameState.load().turn,
                                  pkmnId=pkmnId,
                                  pkmnName=pkmn.displayName,
                                  moveKept=move,
                                  moveDeleted=moveDeleted)
        basePlayer.queueAction(action)
        basePlayer.save()

        embed = Embed(title="One, two, and... ta-da!",
                      description=(f"{pkmn.displayName} learned {MoveNameMap[move]} "
                                   f"and not {MoveNameMap[moveDeleted]}."),
                      color=CardType.Trainer)
        embed.set_thumbnail(pkmn.spriteImageUrl)
        return {ReturnField.Embeds: [embed]}
