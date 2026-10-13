from interactions import Embed

from coreclasses.Action import RewardPokemonAction
from coreclasses.Player import BasePlayer, CurrentPlayer, PlayerNotFoundException
from enums.hooks import HookPosition
from enums.messages import CardType, ReturnField
from utils.hooks import Hook

class ProfessionPrizeHook(Hook):
    """The hook that gives the player a message if they are
    eligible for their prize Pokemon for reaching level 2 on any
    profession.
    """
    @property
    def positions(self) -> list[HookPosition]:
        return [HookPosition.PostCommand]
    
    def check(self, userid) -> bool:
        try:
            basePlayer = BasePlayer.load(userid)
        except PlayerNotFoundException:
            self.dismiss(userid)
            return False
        # If the player already chose their prize this turn,
        # immediately dismiss.
        for action in basePlayer.queuedActions:
            if isinstance(action, RewardPokemonAction):
                self.dismiss(userid)
                return False
        # Otherwise, check to see if they are at profession level 2
        # for any profession.
        currentPlayer = CurrentPlayer.load(userid)
        if currentPlayer.labAssistantLevel >= 2:
            return True
        if currentPlayer.gymTrainerLevel >= 2:
            return True
        if currentPlayer.aceTrainerLevel >= 2:
            return True
        if currentPlayer.explorerLevel >= 2:
            return True
        if currentPlayer.teamBreakLevel >= 2:
            return True
        return False

    def respond(self, userid) -> dict | None:
        currentPlayer = CurrentPlayer.load(userid)
        professionString = "(BOT ERROR: UNKNOWN PROFESSION)"
        if currentPlayer.labAssistantLevel >= 2:
            professionString = "Lab Assistant"
        elif currentPlayer.gymTrainerLevel >= 2:
            professionString = "Gym Trainer"
        elif currentPlayer.aceTrainerLevel >= 2:
            professionString = "Ace Trainer"
        elif currentPlayer.explorerLevel >= 2:
            professionString = "Explorer"
        elif currentPlayer.teamBreakLevel >= 2:
            professionString = "Team Break"
        embedDesc = (f"For reaching level 2 in the {professionString} profession, "
                     "you have been awarded a free Pokemon! You may choose any of "
                     "the Pokemon from the Profession 2 reward list that matches "
                     "one of your type specializations. Use the command `/dtd "
                     "prize_pokemon` to choose your Pokemon.\n\n"
                     "If you have already received your reward Pokemon, please "
                     "disregard this message.")
        embed = Embed(title="Congratulations!",
                      description=embedDesc,
                      color=CardType.Profession)
        embed.set_thumbnail("https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSStNAj18V_O_fedkImvwNVlESfTpRBtEzqWCiQD6SofA&s=10")
        self.dismiss(userid)
        return {ReturnField.Embeds: [embed]}

    def callback(self, userid, *args) -> dict | None:
        return None
