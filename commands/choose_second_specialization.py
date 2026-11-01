from coreclasses.Action import AddSpecializationAction
from coreclasses.Player import CurrentPlayer, BasePlayer
from coreclasses.GameState import GameState

from utils.message_utils import error_embed
from enums.actions import ActionType
from enums.messages import CardType, ReturnField
from enums.pokemon import EnergyType
from utils.action_guards import ActionGuard, execute_single_player_checks
from commands.user_updates import game_end_check
from interactions import Embed

def choose_second_specialization(userid, second_type):
    checks = [
        ActionGuard.MidAction(exceptFor=ActionType.TradeReceive),
        ActionGuard.AppliesAction
    ]
    ok, err = execute_single_player_checks(userid, checks)  
    if not ok: 
        return error_embed(err)
    ok, err = game_end_check()
    if not ok:
        return error_embed(err)

    # Make initial checks. 
        
    currentPlayer = CurrentPlayer.load(userid)
    secondType = EnergyType(second_type)

    if len(currentPlayer.types) > 1: # See the player's type list. If it is above 1, trigger error. Else, continue.
        errEmbed = Embed(title="You've already chosen a second type!",
                         description="Twin energies already dwell inside of you, no more can bloom.",
                         color=CardType.Trainer)
        return {ReturnField.Embeds: [errEmbed]}
    
    if currentPlayer.types[0] == secondType:
        errEmbed = Embed(title="You already have this type!",
                        description="Intensifying the energy will cause you harm. Choose another to bloom inside of you.",
                        color=CardType.Trainer)
        return {ReturnField.Embeds: [errEmbed]}
    
    # Create the AddSpecializationAction
    basePlayer = BasePlayer.load(userid)
    
    gameState = GameState.load() 
    currentTurn = gameState.getTurn()
    addSpecializationAction = AddSpecializationAction(currentTurn, secondType) # Instance object. Something missing?
    basePlayer.queueAction(addSpecializationAction) # Add it to the queue
    basePlayer.save()

    energyThumbnailMap = {
        EnergyType.Normal: "https://archives.bulbagarden.net/media/upload/9/95/Normal_icon_SwSh.png",
        EnergyType.Fighting: "https://archives.bulbagarden.net/media/upload/3/3b/Fighting_icon_SwSh.png",
        EnergyType.Flying: "https://archives.bulbagarden.net/media/upload/b/b5/Flying_icon_SwSh.png",
        EnergyType.Poison: "https://archives.bulbagarden.net/media/upload/8/8d/Poison_icon_SwSh.png",
        EnergyType.Ground: "https://archives.bulbagarden.net/media/upload/2/27/Ground_icon_SwSh.png",
        EnergyType.Rock: "https://archives.bulbagarden.net/media/upload/1/11/Rock_icon_SwSh.png",
        EnergyType.Bug: "https://archives.bulbagarden.net/media/upload/9/9c/Bug_icon_SwSh.png",
        EnergyType.Ghost: "https://archives.bulbagarden.net/media/upload/0/01/Ghost_icon_SwSh.png",
        EnergyType.Steel: "https://archives.bulbagarden.net/media/upload/0/09/Steel_icon_SwSh.png",
        EnergyType.Fire: "https://archives.bulbagarden.net/media/upload/a/ab/Fire_icon_SwSh.png",
        EnergyType.Water: "https://archives.bulbagarden.net/media/upload/8/80/Water_icon_SwSh.png",
        EnergyType.Grass: "https://archives.bulbagarden.net/media/upload/a/a8/Grass_icon_SwSh.png",
        EnergyType.Electric: "https://archives.bulbagarden.net/media/upload/7/7b/Electric_icon_SwSh.png",
        EnergyType.Psychic: "https://archives.bulbagarden.net/media/upload/7/73/Psychic_icon_SwSh.png",
        EnergyType.Ice: "https://archives.bulbagarden.net/media/upload/1/15/Ice_icon_SwSh.png",
        EnergyType.Dragon: "https://archives.bulbagarden.net/media/upload/7/70/Dragon_icon_SwSh.png",
        EnergyType.Dark: "https://archives.bulbagarden.net/media/upload/d/d5/Dark_icon_SwSh.png",
        EnergyType.Fairy: "https://archives.bulbagarden.net/media/upload/c/c6/Fairy_icon_SwSh.png"
    }

    # Create the feedback embed. Add a little flair
    feedback_embed = Embed(title="Second Type Chosen!", # "A new Type has shown its colours to you"
                             description=f"A new energy blooms inside of you, the energy of {secondType.name}!", 
                             color=CardType.Trainer)
    feedback_embed.set_thumbnail(url=energyThumbnailMap[secondType]) # Something Tera related?

    return_fields = {ReturnField.Embeds: [feedback_embed]}
    return return_fields