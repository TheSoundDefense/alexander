from coreclasses.Action import AddSpecializationAction
from coreclasses.Player import CurrentPlayer, BasePlayer
from coreclasses.GameState import GameState

from utils.message_utils import error_embed
from enums.messages import CardType, ReturnField
from enums.pokemon import EnergyType
from utils.action_guards import ActionGuard, execute_single_player_checks
from commands.user_updates import game_end_check
from interactions import Embed

def choose_second_specialization(userid, second_type):
    ok, err = execute_single_player_checks(userid, checks=[ActionGuard.MidAction()])  
    if not ok: 
        return error_embed(err)
    ok, err = game_end_check()
    if not ok:
        return error_embed(err)

    # Make initial checks. 
        
    currentPlayer = CurrentPlayer.load(userid)

    if len(currentPlayer.types) > 1: # See the player's type list. If it is above 1, trigger error. Else, continue.
        errEmbed = Embed(title="You've already chosen a second type!",
                         description="Twin energies already dwell inside of you, no more can bloom.",
                         color=CardType.Trainer)
        return {ReturnField.Embeds: [errEmbed]}
    
    # Create the AddSpecializationAction
    basePlayer = BasePlayer.load(userid)
    secondType = EnergyType(second_type)
    gameState = GameState.load() 
    currentTurn = gameState.getTurn()
    secondType.name

    addSpecializationAction = AddSpecializationAction(currentTurn, secondType) # Instance object. Something missing?
    basePlayer.queueAction(addSpecializationAction) # Add it to the queue
    basePlayer.save()

    # Create the feedback embed. Add a little flair
    feedback_embed = Embed(title="Second Type Chosen!", # "A new Type has shown its colours to you"
                             description=f"A new energy blooms inside of you, the energy of {secondType.name}!", 
                             color=CardType.Trainer)
    feedback_embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/1132731232036339722/1553803174517669959/lo2wx3db2ska1.png?ex=6aba9379&is=6ab941f9&hm=98459e9aef4397f8beb91c5d12b305a9669c210a0fe5bb15ae54450e9ff1b21a&") # Something Tera related?

    return_fields = {ReturnField.Embeds: [feedback_embed]}
    return return_fields