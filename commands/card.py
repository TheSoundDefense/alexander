from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.GameState import GameState
from enums.messages import CardType, ReturnField
from enums.pokemon import PkmnRegStatus
from utils.message_utils import error_embed

def trainer_card_backend(userid, card_type: CardType) -> dict:
    if card_type == CardType.Trainer:
        try:
            player = CurrentPlayer.load(userid)
        except ValueError:
            return error_embed("You don't have a character -- please register before using any other commands.")
    elif card_type == CardType.Battle:
        try:
            player = BasePlayer.load(userid)
        except ValueError:
            return error_embed("You don't have a character -- please register before using any other commands.")
    else:
        return error_embed("This is awkward. You're not supposed to see this message. Please contact the bot team "
                           "and let them know how you got here.")

    # Set the title, which announces the turn
    state = GameState.load()
    message = f"**Destined to Defend:** Turn {state.turn}"
    # if state.turn > 13:
    #     message = "**Destined to Defend:** Final Card"

    # Create the trainer embed
    trainer_embed = player.generateTrainerCard()

    # Create embeds_list, which will eventually be returned
    embeds_list = [trainer_embed]

    # Add the user's battle Pokemon
    for pkmn in player.team:
        if pkmn.registration == PkmnRegStatus.Battle:
            embeds_list.append(pkmn.toEmbed(embedColor=card_type,
                                            trainerLevel=player.level))

    if card_type == CardType.Trainer:
        # If this isn't the battle card, also add non-battle party pokemon
        for pkmn in player.team:
            if pkmn.registration == PkmnRegStatus.Utility:
                embeds_list.append(pkmn.toEmbed(embedColor=CardType.Explorer,
                                        trainerLevel=player.level))
            if pkmn.registration == PkmnRegStatus.Trade:
                embeds_list.append(pkmn.toEmbed(embedColor=CardType.Error,
                                        trainerLevel=player.level))

        # If this isn't the battle card, also add any Pokemon that are coming from the box
        for pkmn in player.pendingFromBox:
            embeds_list.append(pkmn.toEmbed(embedColor=CardType.Pending,
                                            trainerLevel=player.level))

        # If this isn't the battle card, also add boxed Pokemon
        for pkmn in player.box:
            embeds_list.append(pkmn.toEmbed(embedColor=CardType.Box,
                                            trainerLevel=player.level))

    return_fields = {
        ReturnField.Message: message,
        ReturnField.Embeds: embeds_list
    }

    return return_fields
