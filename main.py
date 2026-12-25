
import discord
from discord import app_commands
from discord.ext import commands
import os

intents = discord.Intents.default()

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Bot online: {bot.user}")


def admin_only():
    return app_commands.checks.has_permissions(
        manage_channels=True
    )


# LOCK CHANNEL
@bot.tree.command(name="lock", description="Lock this channel")
@admin_only()
async def lock(interaction: discord.Interaction):
    await interaction.channel.set_permissions(
        interaction.guild.default_role,
        send_messages=False
    )
    await interaction.response.send_message(
        "🔒 Channel locked!"
    )


# UNLOCK CHANNEL
@bot.tree.command(name="unlock", description="Unlock this channel")
@admin_only()
async def unlock(interaction: discord.Interaction):
    await interaction.channel.set_permissions(
        interaction.guild.default_role,
        send_messages=None
    )
    await interaction.response.send_message(
        "🔓 Channel unlocked!"
    )


# HIDE CHANNEL
@bot.tree.command(name="hide", description="Hide this channel")
@admin_only()
async def hide(interaction: discord.Interaction):
    await interaction.channel.set_permissions(
        interaction.guild.default_role,
        view_channel=False
    )
    await interaction.response.send_message(
        "🙈 Channel hidden!",
        ephemeral=True
    )


# UNHIDE CHANNEL
@bot.tree.command(name="unhide", description="Show this channel")
@admin_only()
async def unhide(interaction: discord.Interaction):
    await interaction.channel.set_permissions(
        interaction.guild.default_role,
        view_channel=None
    )
    await interaction.response.send_message(
        "👀 Channel visible!"
    )


# SLOWMODE
@bot.tree.command(name="slowmode", description="Set channel slowmode")
@admin_only()
@app_commands.describe(
    seconds="Slowmode duration (0-21600)"
)
async def slowmode(
    interaction: discord.Interaction,
    seconds: app_commands.Range[int, 0, 21600]
):
    await interaction.channel.edit(
        slowmode_delay=seconds
    )
    await interaction.response.send_message(
        f"⏱️ Slowmode set to {seconds} seconds!"
    )


# CLEAR MESSAGES
@bot.tree.command(name="clear", description="Delete recent messages")
@admin_only()
@app_commands.describe(
    amount="Number of messages (1-100)"
)
async def clear(
    interaction: discord.Interaction,
    amount: app_commands.Range[int, 1, 100]
):
    await interaction.response.defer(ephemeral=True)

    deleted = await interaction.channel.purge(
        limit=amount
    )

    await interaction.followup.send(
        f"🧹 Deleted {len(deleted)} messages.",
        ephemeral=True
    )


# PENDING ORDER
@bot.tree.command(name="pending", description="Create a pending order")
@admin_only()
@app_commands.describe(
    currency="Amount of currency",
    price="Price paid in USD"
)
async def pending(
    interaction: discord.Interaction,
    currency: str,
    price: str
):
    embed = discord.Embed(
        title="📥 PENDING ORDER",
        color=discord.Color.gold()
    )

    embed.add_field(
        name="👤 Username",
        value="**Anonymous**",
        inline=False
    )

    embed.add_field(
        name="🪙 Currency",
        value=currency
    )

    embed.add_field(
        name="💵 Paid",
        value=f"${price}"
    )

    embed.add_field(
        name="⏳ Status",
        value="Waiting for delivery",
        inline=False
    )

    embed.set_footer(
        text="Currency Store"
    )

    await interaction.response.send_message(
        embed=embed
    )


# COMPLETED ORDER
@bot.tree.command(name="completed", description="Create a completed order")
@admin_only()
@app_commands.describe(
    currency="Amount of currency",
    price="Price paid in USD"
)
async def completed(
    interaction: discord.Interaction,
    currency: str,
    price: str
):
    embed = discord.Embed(
        title="✅ COMPLETED ORDER",
        color=discord.Color.green()
    )

    embed.add_field(
        name="👤 Username",
        value="**Anonymous**",
        inline=False
    )

    embed.add_field(
        name="🪙 Currency",
        value=currency
    )

    embed.add_field(
        name="💵 Paid",
        value=f"${price}"
    )

    embed.add_field(
        name="✅ Status",
        value="Successfully delivered",
        inline=False
    )

    embed.set_footer(
        text="Currency Store"
    )

    await interaction.response.send_message(
        embed=embed
    )


# ERROR HANDLING
@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.MissingPermissions):
        message = "❌ You don't have permission to use this command."
    else:
        message = "❌ Something went wrong."
        print(error)

    if interaction.response.is_done():
        await interaction.followup.send(
            message,
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            message,
            ephemeral=True
        )


# START BOT
TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN environment variable!")

bot.run(TOKEN)
