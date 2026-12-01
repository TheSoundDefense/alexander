from coreclasses.Player import CurrentPlayer
from enums import player
from utils.message_utils import error_embed
from enums.player import Currency
from enums.messages import ReturnField, CardType
from utils.action_guards import ActionGuard, execute_single_player_checks
from interactions import Embed

# Command: /wallet
#For a player to see their current amount of currency, of every category they have.
#1. Check to see if the player has a character registered.

def wallet_display(userid):
    #1. Check to see if the player has a character registered.
    # ok, err = execute_single_player_checks(userid, checks=[])
    # if not ok:
    #     return error_embed(err)
    
    #2. Get the player's data, and store the currency amount in a variable.
    player = CurrentPlayer.load(userid)
    leaguePoints = player.currency[Currency.LeaguePoints]
    wildsPoints = player.currency[Currency.WildsPoints]
    anglerCoins = player.currency[Currency.AnglerCoins]
    bugCatcherPoints = player.currency[Currency.BugCatcherPoints]
    archaeologicalCredit = player.currency[Currency.ArchaeologicalCredit]

    #3. Format the currency amounts into a string to be displayed in the embed.
    currencyString = (f"League Points: {leaguePoints:,}\n"
                      f"Wilds Points: {wildsPoints:,}\n"
                      f"Angler Coins: {anglerCoins:,}\n"
                      f"Bug Catcher Points: {bugCatcherPoints:,}\n"
                      f"Archaeological Credit: {archaeologicalCredit:,}")

    #4. Create an embed message to display the player's currency amounts.
    walletEmbed = Embed(
        title=f"Wallet", 
        description=f"The amount of currency you  have!",
        color = CardType.Trainer)

    walletEmbed.set_thumbnail(url="https://archives.bulbagarden.net/media/upload/7/77/Bag_Kofu%27s_Wallet_SV_Sprite.png")
    walletEmbed.add_field(name="Currency", value=currencyString, inline=True)
    embedsList = [walletEmbed]

    returnField = {
            ReturnField.Embeds: embedsList
        }

    return returnField    