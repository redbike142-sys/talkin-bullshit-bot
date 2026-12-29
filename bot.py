import discord
from discord.ext import commands
from discord.ui import View, Button
import os
import asyncio
import random

# ====================== CONFIG ======================
TOKEN = os.getenv("TOKEN")

VERIFIED_ROLE_NAME = "Verified"          # Exact name of the role
VERIFY_CHANNEL_NAME = "verify"           # Optional - just for reference

# Paste the direct image link here (upload the Jack Daniel's image to Discord → right click → Copy Link)
IMAGE_URL = "https://cdn.discordapp.com/attachments/1520791403645370530/1587606165385117816/ChatGPT_Image_Jun_28_2026_10_25_59_AM.png?ex=6b358cf6&is=6b343b76&hm=4bfe1bed29600b6e13632fec9a54612f19657ac5b47cc89a5d23b0ca8bae00e4&"

# Purple theme
EMBED_COLOR = 0x9B59B6                  # Nice purple

# Simple questions the bot will ask in DM (add more if you want)
QUESTIONS = [
       
    },
    {
        "question": "What is 9 + 6?",
        "answers": ["15"]
    },
    {
        "question": "Type the word **verified** to prove you're human.",
        "answers": ["verified"]
    }
]

# ====================================================

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.dm_messages = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Keep track of people currently verifying so they can't spam
pending_verifications = {}


class VerifyView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Verify Me",
        style=discord.ButtonStyle.primary,          # Purple-ish blue, looks clean
        emoji="✅",
        custom_id="talkn_verify_button"
    )
    async def verify_button(self, interaction: discord.Interaction, button: Button):
        user = interaction.user
        guild = interaction.guild

        # Already verified?
        role = discord.utils.get(guild.roles, name=VERIFIED_ROLE_NAME)
        if role and role in user.roles:
            await interaction.response.send_message(
                "You're already verified, legend.", ephemeral=True
            )
            return

        # Already in the middle of verifying?
        if user.id in pending_verifications:
            await interaction.response.send_message(
                "I already sent you a DM. Check your messages.", ephemeral=True
            )
            return

        # Try to open DM
        try:
            dm = await user.create_dm()
        except discord.Forbidden:
            await interaction.response.send_message(
                "I can't DM you. Please enable **Direct Messages** from server members and try again.",
                ephemeral=True
            )
            return

        await interaction.response.send_message(
            "I sent you a DM. Answer the question there to get verified.",
            ephemeral=True
        )

        # Pick a random question
        q = random.choice(QUESTIONS)
        pending_verifications[user.id] = {
            "guild_id": guild.id,
            "answers": [a.lower() for a in q["answers"]],
            "attempts": 0
        }

        embed = discord.Embed(
            title="Talk'n Bullshit • Verification",
            description=(
                f"Hey **{user.display_name}**,\n\n"
                f"To prove you're not a bot, answer this:\n\n"
                f"**{q['question']}**\n\n"
                "You have **2 minutes** and **3 attempts**."
            ),
            color=EMBED_COLOR
        )
        embed.set_image(url=IMAGE_URL)
        embed.set_footer(text="Talk'n Bullshit Verification System")

        try:
            await dm.send(embed=embed)
        except Exception:
            pending_verifications.pop(user.id, None)
            return

        # Wait for their answer
        def check(m):
            return m.author.id == user.id and isinstance(m.channel, discord.DMChannel)

        try:
            for _ in range(3):  # 3 attempts
                msg = await bot.wait_for("message", check=check, timeout=120)

                if msg.content.lower().strip() in pending_verifications[user.id]["answers"]:
                    # Correct!
                    pending_verifications.pop(user.id, None)

                    role = discord.utils.get(guild.roles, name=VERIFIED_ROLE_NAME)
                    if not role:
                        await dm.send("❌ The **Verified** role doesn't exist. Contact a staff member.")
                        return

                    try:
                        member = guild.get_member(user.id) or await guild.fetch_member(user.id)
                        await member.add_roles(role, reason="Passed Talk'n Bullshit verification")
                    except discord.Forbidden:
                        await dm.send("❌ I don't have permission to give you the role. Staff need to move my role higher.")
                        return
                    except Exception as e:
                        await dm.send(f"❌ Something went wrong: `{e}`")
                        return

                    success = discord.Embed(
                        title="✅ You're Verified!",
                        description=(
                            f"Welcome to the server, **{user.display_name}**.\n\n"
                            "You now have full access. Don't be a dick."
                        ),
                        color=0x2ECC71
                    )
                    success.set_image(url=IMAGE_URL)
                    await dm.send(embed=success)

                    # Optional: log it in a channel (uncomment + change ID if you want)
                    # log_channel = guild.get_channel(1234567890)
                    # if log_channel:
                    #     await log_channel.send(f"✅ {user.mention} just verified.")

                    return

                else:
                    pending_verifications[user.id]["attempts"] += 1
                    left = 3 - pending_verifications[user.id]["attempts"]
                    if left > 0:
                        await dm.send(f"❌ Wrong answer. You have **{left}** attempt(s) left.")
                    else:
                        await dm.send("❌ Too many wrong answers. Click the Verify button again if you want to retry.")
                        pending_verifications.pop(user.id, None)
                        return

        except asyncio.TimeoutError:
            pending_verifications.pop(user.id, None)
            try:
                await dm.send("⏰ You took too long. Click the Verify button again when you're ready.")
            except:
                pass


@bot.event
async def on_ready():
    print(f"✅ Bot is online as {bot.user}")
    print(f"   Loaded in {len(bot.guilds)} server(s)")
    bot.add_view(VerifyView())  # Persistent button


@bot.command(name="setup")
@commands.has_permissions(administrator=True)
async def setup(ctx: commands.Context):
    """Posts the verification message. Admin only."""
    embed = discord.Embed(
        title="Talk'n Bullshit",
        description=(
            "This server is protected.\n\n"
            "Click the button below and answer a quick question in your DMs "
            "to prove you're human and unlock the rest of the server.\n\n"
            "→ Enable DMs from server members if you have them closed."
        ),
        color=EMBED_COLOR
    )
    embed.set_image(url=IMAGE_URL)
    embed.set_footer(text="Talk'n Bullshit Verification • Stay classy")

    await ctx.send(embed=embed, view=VerifyView())

    try:
        await ctx.message.delete()
    except:
        pass


@setup.error
async def setup_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("Only administrators can use this command.", delete_after=8)
    else:
        await ctx.send(f"Error: `{error}`", delete_after=10)


bot.run(TOKEN)
