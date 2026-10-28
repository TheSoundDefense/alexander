from interactions import Embed
from random import choice

from coreclasses.Action import RewardPokemonAction
from coreclasses.GameState import GameState
from coreclasses.Player import BasePlayer, CurrentPlayer
from coreclasses.Pokemon import SpeciesMap, Pokemon, PkmnRegStatus
from coreclasses.Tile import WorldMap, Tile
from enums.actions import ActionType
from enums.items import Badge
from info.gyms import badge_info
from info.rewards import badge3_reward_pkmn, profession_lv2_reward_pkmn, badge3_utility_pkmn
from info.world import CatchRates, hiddenBiomeOnly, HiddenBiomes
from utils.message_utils import error_embed, ReturnField, CardType, PlayerMessage, format_list_with_and, clean_and_split


def thirdBadge_reward_backend(badge: Badge, trainerId: str, pokemon:str, wantsInfo: bool = False):
    player = BasePlayer.load(trainerId)
    currentPlayer = CurrentPlayer.load(trainerId)
    gamestate = GameState.load()
    pokemonName = SpeciesMap[pokemon].displayName
    location = ''

    # Narrow down which types this gym leader can give out or give out information on
    eligibleTypes = badge_info[badge]['types'].copy()
    eligibleTypes.append(badge_info[badge]['minorType'])

    # Make sure it's a real pokemon
    if not pokemon in SpeciesMap:
        return error_embed(f"{pokemon} is not a real Pokemon. Please select from the dropdown.")

    # Make sure they earned their third badge this turn
    if not len(currentPlayer.badges) == 3:
        return error_embed(f"{player.playerName} does not have exactly 3 badges, so they are ineligible for "
                           f"this prize.")
    if not len(player.badges) == 2:
        return error_embed(f"{player.playerName} did start this turn with 2 badges, so they are ineligible for "
                           f"this prize.")

    # If the user wants a pokemon, it must be from the 3rd badge prize pool and match one of the gym's types
    # OR it can be that gym's utility mon
    if not wantsInfo:
        possible_prizes = [badge3_reward_pkmn[t] for t in eligibleTypes]
        for prize_type in possible_prizes:
            if 'oricorio' in prize_type:
                prize_type.remove('oricorio')
                prize_type += ['oricorio-baile', 'oricorio-pom-pom', 'oricorio-pau', 'oricorio-sensu']
        possible_prizes = [pkmn for t in possible_prizes for pkmn in t]  # flatten list of lists
        possible_prizes.append(badge3_utility_pkmn[badge])
        if pokemon not in possible_prizes:
            return error_embed(f"{pokemonName} is not an eligible prize. Please select a Pokemon from the "
                               f"badge 3 rewards list that matches one of your gym's types: "
                               f"{format_list_with_and(eligibleTypes)}. OR you can also offer your gym's transport "
                               f"pokemon, {SpeciesMap[badge3_utility_pkmn[badge]].displayName}, as a utility pokemon.")

        # The pokemon must also match one of the trainer's types, unless it's the gym utility mon
        if (not any(pkmnType for pkmnType in SpeciesMap[pokemon].getFinalEvoTypes() if pkmnType in currentPlayer.types)
                and not pokemon == badge3_utility_pkmn[badge]):
            return error_embed(f"{pokemonName} is not an eligible prize. Please ask the player to select a Pokemon from "
                               f"the badge 3 rewards list that matches one of their type specializations: "
                               f"{format_list_with_and(currentPlayer.types)}.")

    # If the user wants info, it must match one of the gym's specializations
    if wantsInfo:
        if set(SpeciesMap[pokemon].getFinalEvoTypes()).isdisjoint(set(eligibleTypes)):
            return error_embed(f"As Gym Leader of {badge_info[badge]['city']}, {badge_info[badge]['leader']} has "
                               f"information on Pokemon of just three types: "
                               f"{format_list_with_and([t.value for t in eligibleTypes])}. {pokemonName}'s "
                               f"final evolution does not have any of these types, so you cannot help "
                               f"{player.playerName} with finding it.")

    # If the user wants info, figure that info out (what tile is that pokemon found on?)
    if wantsInfo:
        if SpeciesMap[pokemon].evolvesFrom:
            return error_embed("You can only give out info about unevolved pokemon!")
        hiddenBiomes = {coords: tile.name for coords, tile in WorldMap.items() if tile.isHidden}
        if pokemon in ['zygarde-10', 'brute-bonnet', 'sandy-shocks', 'slither-wing', 'nihilego']:
            return error_embed("That pokemon is a secret! Shhhhhhhhhhhhhh. Ask them to try again.")
        if pokemon in hiddenBiomeOnly:
            location = hiddenBiomeOnly[pokemon]
        else:
            biomes = [biome for biome in CatchRates
                      if any([pkmn == pokemon for pkmn in CatchRates[biome]])
                      and biome.name not in hiddenBiomes.values()]
            if not biomes:
                return error_embed("Couldn't find any spots where this pokemon can be caught. "
                                   "Please ask the player to try a different pokemon.")
            biomes = [biome for biome in biomes
                      if not (pokemon in gamestate.pokedex and biome.name in gamestate.pokedex[pokemon])
                      and not (pokemon in gamestate.queuedPokedex and biome.name in gamestate.queuedPokedex[pokemon])]
            if not biomes:
                return error_embed("Players have already found this pokemon in all the biomes it can be found in! "
                                   "Please ask the player to try a different pokemon.")
            findableTiles = [coords for coords in WorldMap if WorldMap[coords].terrain in biomes]
            location = choice(findableTiles)

    # Create the prize pokemon
    pokemonObj = None
    if not wantsInfo:
        pokemonObj = Pokemon.createNewCatch(
            species=pokemon,
            level=currentPlayer.level,
            trainerName=player.playerName,
            registration=PkmnRegStatus.Battle if pokemon not in badge3_utility_pkmn.values() else PkmnRegStatus.Utility
        )
        if pokemon == 'snom':
            pokemonObj.ball = 'luxury-ball'

    # Create the action. If the player already got this prize this turn, edit the action instead
    oldAction = [a for a in player.queuedActions if a.actionType == ActionType.RewardPokemon and a.professionPrize == False]
    if oldAction:
        if not oldAction[0].pokemon:
            return error_embed("You already gave them the information they asked for...\n\n"
                               "Knowledge can't be undone.")
        if not oldAction[0] == player.queuedActions[-1]:
            return error_embed("The player's gone too far forward in time! If you want to change their prize, "
                               "they'll need to undo all the actions they've taken since you gave them their "
                               "prize pokemon.")
        oldAction[0].pokemon = pokemonObj if not wantsInfo else None
    else:
        newAction = RewardPokemonAction(turn=gamestate.turn,
                                        pokemon=pokemonObj,
                                        professionPrize=False)
        player.queuedActions.append(newAction)
    player.save()

    # Make a confirmation message for the gym leader
    if location and location in HiddenBiomes:
        location = HiddenBiomes[location]
    if wantsInfo:
        ldrmsg = (f"You offered {player.playerName} a partner as congratulations for getting your third badge, "
                  f"but they asked for "
                  f"information instead. They asked you where to find {pokemonName}, and "
                  f"you told them they could be found at {Tile.fromCoords(location).getDisplayString(spoilerProof=True)}.")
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
                   f"They said you could find it at {Tile.fromCoords(location).getDisplayString(spoilerProof=True)}.")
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


def professionLv2_reward_backend(userid: str, pokemon:str):
    player = BasePlayer.load(userid)
    currentPlayer = CurrentPlayer.load(userid)
    gamestate = GameState.load()

    # Make sure they haven't gotten this reward already
    if player.profession2RewardReceived:
        return error_embed("You already got this reward!")

    # Make sure it's a real pokemon
    if not pokemon in SpeciesMap:
        return error_embed(f"{pokemon} is not a real Pokemon. Please select from the dropdown.")

    # Get the pokemon's name
    pokemonName = SpeciesMap[pokemon].displayName

    # Make sure they earned their first ever level 2 profession this turn
    if not any([level >= 2 for level in [currentPlayer.labAssistantLevel, currentPlayer.gymTrainerLevel,
                                         currentPlayer.aceTrainerLevel, currentPlayer.explorerLevel,
                                         currentPlayer.teamBreakLevel]]):
        return error_embed(f"You do not qualify for this prize yet; please use this command when you reach level 2 "
                           f"in a profession for the first time.")
    if currentPlayer.profession2RewardReceived:
        if not all([level < 2 for level in [player.labAssistantLevel, player.gymTrainerLevel,
                                            player.aceTrainerLevel, player.explorerLevel,
                                            player.teamBreakLevel]]):  # If they redeemed it this turn, this action can still be used to edit their choice
            return error_embed(f"You have already redeemed this prize.")

    # If the user wants a pokemon, it must match their specializations
    possible_prizes = [pkmn for t in profession_lv2_reward_pkmn.values() for pkmn in t]  # flatten list of lists
    possible_prizes = [pkmn for pkmn in possible_prizes
                       if not set(SpeciesMap[pkmn].getFinalEvoTypes()).isdisjoint(currentPlayer.types)]
    if pokemon not in possible_prizes:
        return error_embed(f"{pokemonName} is not an eligible prize. Please select a pokemon from the "
                           f"profession level 2 rewards list that matches one of your type specializations.")

    # Create the prize pokemon
    pokemonObj = Pokemon.createNewCatch(species=pokemon,
                                        level=currentPlayer.level,
                                        trainerName=player.playerName,
                                        registration=PkmnRegStatus.Battle)

    # Create the action. If the player already got this prize this turn, edit the action instead
    oldAction = [a for a in player.queuedActions if a.actionType == ActionType.RewardPokemon and a.professionPrize == True]
    if oldAction:
        if not oldAction[0] == player.queuedActions[-1]:
            return error_embed("You've gone too far forward in time! If you want to change your prize, please undo "
                               "all the actions you've taken since you got your prize pokemon.")
        oldAction[0].pokemon = pokemonObj
    else:
        newAction = RewardPokemonAction(turn=gamestate.turn,
                                        pokemon=pokemonObj,
                                        professionPrize=True)
        player.queuedActions.append(newAction)
    player.save()

    # Make a confirmation message for the player getting the reward
    message = (f"As congratulations for advancing your profession, Laurum's Pokemon League has awarded you "
               f"a new pokemon: your very own {pokemonName}!\n "
               f"Take good care of {pokemonName}, now!")
    resembed = Embed(title="You got a reward!",
                             description=message,
                             color=CardType.Trainer)
    resembed.set_thumbnail(SpeciesMap[pokemon].defaultSprite)

    return_fields = {ReturnField.Embeds: resembed}

    return return_fields


def first_stages4autocomplete(addGymUtilityMons: bool = False) -> list[dict]:
    options = []
    for pokemon in SpeciesMap:
        pokemonSpecies = SpeciesMap[pokemon]
        if pokemonSpecies.evolvesFrom and not (addGymUtilityMons and pokemon in badge3_utility_pkmn.values()):
            continue
        pokemonName = pokemonSpecies.displayName
        option = {
            "name": pokemonName,
            "value": pokemon,
            "match_words": clean_and_split(pokemonName)}
        options.append(option)
    return options

def profession2_prizes4autocomplete(userid) -> list[dict]:
    currentPlayer = CurrentPlayer.load(userid)
    possible_prizes = [pkmn for t in profession_lv2_reward_pkmn.values() for pkmn in t]  # flatten list of lists
    possible_prizes = [pkmn for pkmn in possible_prizes
                       if any(pkmnType for pkmnType in SpeciesMap[pkmn].getFinalEvoTypes()
                              if pkmnType in currentPlayer.types)]
    options = [{"name": SpeciesMap[pokemon].displayName,
                "value": pokemon,
                "match_words": clean_and_split(SpeciesMap[pokemon].displayName)}
               for pokemon in possible_prizes]
    return options
