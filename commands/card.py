from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.GameState import GameState
from enums.messages import CardType, ReturnField
from enums.pokemon import PkmnRegStatus
from utils.message_utils import error_embed, unreachable_code_embed

def trainer_card_backend(userid, card_type: CardType) -> dict:
    # Load player file
    if card_type == CardType.Trainer or card_type == CardType.Profession:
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
        return unreachable_code_embed()

    # Set the title, which announces the turn
    state = GameState.load()
    message = f"**Destined to Defend:** Turn {state.turn}"
    if state.turn > 20:
        message = "**Destined to Defend:** Final Card"

    # Create the trainer embed
    if card_type == CardType.Trainer:
        trainer_embed = player.generateTrainerCard()
    elif card_type == CardType.Profession:
        trainer_embed = player.generateProfessionCard()
    elif card_type == CardType.Battle:
        trainer_embed = player.generateBattleCard()
    else:
        return unreachable_code_embed()

    # Create embeds_list, which will eventually be returned
    embeds_list = [trainer_embed]

    if card_type == CardType.Trainer or card_type == CardType.Battle:
        # Add the user's battle Pokemon
        for pkmn in player.team:
            if pkmn.registration == PkmnRegStatus.Battle:
                embeds_list.append(pkmn.toEmbed(embedColor=card_type,
                                                trainerLevel=player.level,
                                                bondLevel=player.pokemonLevel))

        if card_type == CardType.Trainer:
            # If this isn't the battle card, also add non-battle party pokemon
            for pkmn in player.team:
                if pkmn.registration == PkmnRegStatus.Utility:
                    embeds_list.append(pkmn.toEmbed(embedColor=CardType.Explorer,
                                                    trainerLevel=player.level,
                                                    bondLevel=player.pokemonLevel))
                if pkmn.registration == PkmnRegStatus.Trade:
                    embeds_list.append(pkmn.toEmbed(embedColor=CardType.Error,
                                                    trainerLevel=player.level,
                                                    bondLevel=player.pokemonLevel))

            # If this isn't the battle card, also add any Pokemon that are coming from the box
            for pkmn in player.pendingFromBox:
                embeds_list.append(pkmn.toEmbed(embedColor=CardType.Pending,
                                                trainerLevel=player.level,
                                                bondLevel=player.pokemonLevel))

            # If this isn't the battle card, also add boxed Pokemon
            for pkmn in player.box:
                embeds_list.append(pkmn.toEmbed(embedColor=CardType.Box,
                                                trainerLevel=player.level,
                                                bondLevel=player.pokemonLevel))

    return_fields = {
        ReturnField.Message: message,
        ReturnField.Embeds: embeds_list
    }

    return return_fields


def summary_backend(userid, card_type: CardType) -> dict:
    # Use CardType.Box as a stand-in for the full summary.

    # Load player file
    try:
        player = CurrentPlayer.load(userid)
    except ValueError:
        return error_embed("You don't have a character -- please register before using any other commands.")

    # Create the trainer embed
    if card_type == CardType.Trainer or card_type == CardType.Box:
        trainer_embed = player.generateTrainerSummary()
    elif card_type == CardType.Battle:
        trainer_embed = player.generateTournamentCard()

    # Create embeds_list, which will eventually be returned
    embeds_list = [trainer_embed]

    # Include Pokemon for Battle Card and Summary:
    if card_type == CardType.Box or card_type == CardType.Battle:
        # Add the user's battle Pokemon
        for pkmn in (player.team + player.pendingFromBox + player.box):
            if pkmn.registration == PkmnRegStatus.Battle:
                thisEmbed = pkmn.toEmbed(embedColor=CardType.Trainer,
                                         trainerLevel=player.level,
                                         bondLevel=player.pokemonLevel)
                if card_type == CardType.Battle:
                    thisEmbed.description = ''
                    thisEmbed.color = CardType.Battle
                embeds_list.append(thisEmbed)
        if card_type == CardType.Box:
            # Add non-battle party pokemon
            for pkmn in player.team:
                if pkmn.registration == PkmnRegStatus.Utility:
                    embeds_list.append(pkmn.toEmbed(embedColor=CardType.Explorer,
                                                    trainerLevel=player.level,
                                                    bondLevel=player.pokemonLevel))

    return_fields = {
        ReturnField.Embeds: embeds_list
    }

    return return_fields
