import discord
from discord.ext import commands
from discord.ui import View, Button
import os

TOKEN = os.getenv("TOKEN")          # We will put the token in Railway, not here
VERIFIED_ROLE_NAME = "Verified"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

class VerifyButton(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="✅ Verify", style=discord.ButtonStyle.green, custom_id="verify_btn")
    async def verify(self, interaction: discord.Interaction, button: Button):
        role = discord.utils.get(interaction.guild.roles, name=VERIFIED_ROLE_NAME)
        if not role:
            await interaction.response.send_message("Verified role not found!", ephemeral=True)
            return
        if role in interaction.user.roles:
            await interaction.response.send_message("You are already verified!", ephemeral=True)
            return
        try:
            await interaction.user.add_roles(role)
            await interaction.response.send_message("✅ You are now verified!", ephemeral=True)
        except:
            await interaction.response.send_message("I don't have permission. Move my role higher.", ephemeral=True)

@bot.event
async def on_ready():
    print(f"Bot is online as {bot.user}")
    bot.add_view(VerifyButton())

@bot.command()
@commands.has_permissions(administrator=True)
async def setup(ctx):
    embed = discord.Embed(
        title="Talkin Bullshit Verification",
        description="Click the button below to get verified and unlock the server.",
        color=discord.Color.green()
    )
    await ctx.send(embed=embed, view=VerifyButton())
    await ctx.message.delete()

bot.run(TOKEN)
