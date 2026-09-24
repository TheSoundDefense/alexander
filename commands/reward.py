from interactions import Embed
from random import choice

from coreclasses.Action import RewardPokemonAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import SpeciesMap, Pokemon, PkmnRegStatus
from coreclasses.Tile import WorldMap
from enums.actions import ActionType
from enums.items import Badge
from info.gyms import badge_info
from info.rewards import badge3_reward_pkmn
from info.world import CatchRates, hiddenBiomeOnly
from utils.message_utils import error_embed, ReturnField, CardType, PlayerMessage, format_list_with_and


def thirdBadge_reward_backend(badge: Badge, trainerId: str, pokemon:str, wantsInfo: bool = False):
    player = BasePlayer.load(trainerId)
    currentPlayer = CurrentPlayer.load(trainerId)
    gamestate = GameState.load()
    pokemonName = SpeciesMap[pokemon].displayName

    # Make sure they earned their third badge this turn
    if not len(currentPlayer.badges) == 3:
        return error_embed(f"{player.playerName} does not have exactly 3 badges, so they are ineligible for "
                           f"this prize.")
    if not len(player.badges) == 2:
        return error_embed(f"{player.playerName} did start this turn with 2 badges, so they are ineligible for "
                           f"this prize.")

    # If the user wants a pokemon, it must be from the 3rd badge prize pool and match one of their specializations
    if not wantsInfo:
        possible_prizes = [badge3_reward_pkmn[t] for t in currentPlayer.types]
        possible_prizes = [pkmn for t in possible_prizes for pkmn in t]  # flatten list of lists
        if pokemon not in possible_prizes:
            return error_embed(f"{pokemonName} is not an eligible prize. Please select a pokemon from the "
                               f"badge 3 rewards list that matches one of the player's type specializations.")

    # If the user wants info, it must match one of the gym's specializations
    if wantsInfo:
        eligibleTypes = badge_info[badge]['types'].copy()
        eligibleTypes.append(badge_info[badge]['minorType'])
        if set(SpeciesMap[pokemon].getFinalEvoTypes()).isdisjoint(set(eligibleTypes)):
            return error_embed(f"As gym leader of {badge_info[badge]['city']}, {badge_info[badge]['leader']} has "
                               f"information on pokemon of just three types: "
                               f"{format_list_with_and([t.value for t in eligibleTypes])}. {pokemonName}'s "
                               f"final evolution does not have any of these types, so you cannot help "
                               f"{player.playerName} with finding it.")

    # If the user wants info, figure that info out (what tile is that pokemon found on?)
    hiddenBiomes = {coords: tile.name for coords, tile in WorldMap.items() if tile.isHidden}
    if pokemon in hiddenBiomeOnly:
        location = hiddenBiomeOnly[pokemon]
    else:
        biomes = [biome for biome in CatchRates
                  if any([pkmn['pokemon'] == pokemon for pkmn in CatchRates[biome]])
                  and biome not in hiddenBiomes.values()]
        findableTiles = [coords for coords in WorldMap if WorldMap[coords].terrain in biomes]
        location = choice(findableTiles)

    # Create the prize pokemon
    pokemonObj = None
    if pokemon:
        pokemonObj = Pokemon.createNewCatch(species=pokemon,
                                            level=currentPlayer.pokemonLevel,
                                            trainerName=player.playerName,
                                            registration=PkmnRegStatus.Battle)

    # Create the action. If the player already got this a prize this turn, edit the action instead
    oldAction = [a for a in player.queuedActions if a.actionType == ActionType.RewardPokemon and a.professionPrize == False]
    if oldAction:
        if oldAction[0].wantsInfo == True:
            return error_embed("You already gave them the information they asked for...\n\n"
                               "Knowledge can't be undone.")
        oldAction[0].pokemon = pokemonObj if not wantsInfo else ''
    else:
        newAction = RewardPokemonAction(turn=gamestate.turn,
                                        pokemon=pokemonObj,
                                        professionPrize=False)
        player.queuedActions.append(newAction)
    player.save()

    # Make a confirmation message for the gym leader
    if wantsInfo:
        ldrmsg = (f"You offered {player.playerName} a partner as congratulations for getting your third badge, "
                  f"but they asked for "
                  f"information instead. They asked you where to find {pokemonName}, and "
                  f"you told them they could be found in {location}.")
    else:
        ldrmsg = (f"As congratulations for getting their third badge, you granted {player.playerName} a new pokemon: "
                  f"their very own {pokemonName}.")
    leader_embed = Embed(title="Reward granted!",
                         description=ldrmsg,
                         color=CardType.Trainer)
    leader_embed.set_thumbnail(SpeciesMap[pokemon].defaultSprite)

    # Make a DM for the player getting the reward
    if wantsInfo:
        message = (f"{badge_info[badge]['leader']} offered you a partner as congratulations for getting your third "
                   f"badge, but you asked for information instead. And so they told you, as you asked, where to find "
                   f"{pokemonName}...\n\n"
                   f"They said you could find it in {location}.")
    else:
        message = (f"As congratulations for getting your third badge, {badge_info[badge]['leader']} has granted you "
                   f"a new pokemon: your very own {pokemonName}!\n "
                   f"Take good care of {pokemonName}, now!")
    challenger_embed = Embed(title="You got a reward!",
                             description=message,
                             color=CardType.Trainer)
    challenger_embed.set_thumbnail(SpeciesMap[pokemon].defaultSprite)
    challenger_message = PlayerMessage(playerId=player.discordId, playerEmbeds=[challenger_embed])

    return_fields = {ReturnField.Embeds: leader_embed,
                     ReturnField.OtherPlayerMessages: [challenger_message]}

    return return_fields