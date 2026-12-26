
import discord
from discord import app_commands
from discord.ext import commands
import os
import sqlite3

# =====================================
# CONFIGURATION
# =====================================

TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN environment variable!")

PENDING_CHANNEL_ID = 1585835352780705914
COMPLETED_CHANNEL_ID = 1585835381126078464

SUPPORT_ROLE_ID = 0  # Put your support role ID here


# =====================================
# DATABASE
# =====================================

db = sqlite3.connect("bot_settings.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")
db.commit()


def get_setting(key, default=None):
    cursor.execute(
        "SELECT value FROM settings WHERE key = ?",
        (key,)
    )
    result = cursor.fetchone()
    return result[0] if result else default


def set_setting(key, value):
    cursor.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        (key, str(value))
    )
    db.commit()


# =====================================
# BOT SETUP
# =====================================

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


def admin_only():
    return app_commands.checks.has_permissions(
        manage_channels=True
    )


async def get_text_channel(guild, channel_id):
    channel = guild.get_channel(channel_id)

    if channel is None:
        try:
            channel = await guild.fetch_channel(channel_id)
        except (
            discord.NotFound,
            discord.Forbidden,
            discord.HTTPException
        ):
            return None

    if isinstance(channel, discord.TextChannel):
        return channel

    return None


# =====================================
# BOT READY
# =====================================

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Bot online: {bot.user}")


# =====================================
# LOCK CHANNEL
# =====================================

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


# =====================================
# UNLOCK CHANNEL
# =====================================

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


# =====================================
# HIDE CHANNEL
# =====================================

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


# =====================================
# UNHIDE CHANNEL
# =====================================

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


# =====================================
# SLOWMODE
# =====================================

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


# =====================================
# CLEAR MESSAGES
# =====================================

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


# =====================================
# PENDING ORDER
# Sends to PENDING_CHANNEL_ID
# =====================================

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
    channel = await get_text_channel(
        interaction.guild,
        PENDING_CHANNEL_ID
    )

    if channel is None:
        return await interaction.response.send_message(
            "❌ Pending orders channel not found. Check the channel ID and bot permissions.",
            ephemeral=True
        )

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

    await channel.send(embed=embed)

    await interaction.response.send_message(
        f"✅ Pending order sent to {channel.mention}!",
        ephemeral=True
    )


# =====================================
# COMPLETED ORDER
# Sends to COMPLETED_CHANNEL_ID
# =====================================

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
    channel = await get_text_channel(
        interaction.guild,
        COMPLETED_CHANNEL_ID
    )

    if channel is None:
        return await interaction.response.send_message(
            "❌ Completed orders channel not found. Check the channel ID and bot permissions.",
            ephemeral=True
        )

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

    await channel.send(embed=embed)

    await interaction.response.send_message(
        f"✅ Completed order sent to {channel.mention}!",
        ephemeral=True
    )


# =====================================
# AUTOROLE
# =====================================

@bot.tree.command(name="autorole", description="Set the automatic join role")
@admin_only()
@app_commands.describe(
    role="Role new members will receive"
)
async def autorole(
    interaction: discord.Interaction,
    role: discord.Role
):
    if role.is_default():
        return await interaction.response.send_message(
            "❌ You cannot set @everyone as the autorole.",
            ephemeral=True
        )

    set_setting(
        f"autorole_{interaction.guild.id}",
        role.id
    )

    await interaction.response.send_message(
        f"✅ Autorole set to {role.mention}."
    )


@bot.event
async def on_member_join(member):
    role_id = get_setting(
        f"autorole_{member.guild.id}"
    )

    if not role_id:
        return

    role = member.guild.get_role(int(role_id))

    if role:
        try:
            await member.add_roles(
                role,
                reason="Automatic join role"
            )
        except discord.Forbidden:
            print("Could not assign autorole. Check bot role hierarchy.")


# =====================================
# TICKET MODAL
# =====================================

class TicketModal(discord.ui.Modal, title="Create a Support Ticket"):

    reason = discord.ui.TextInput(
        label="What do you need help with?",
        placeholder="Explain your issue...",
        style=discord.TextStyle.paragraph,
        max_length=1000
    )

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild

        existing = discord.utils.get(
            guild.text_channels,
            topic=f"ticket-owner:{interaction.user.id}"
        )

        if existing:
            return await interaction.response.send_message(
                f"❌ You already have an open ticket: {existing.mention}",
                ephemeral=True
            )

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=False
            ),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                manage_channels=True
            )
        }

        if SUPPORT_ROLE_ID:
            support_role = guild.get_role(SUPPORT_ROLE_ID)

            if support_role:
                overwrites[support_role] = discord.PermissionOverwrite(
                    view_channel=True,
                    send_messages=True,
                    read_message_history=True
                )

        category = discord.utils.get(
            guild.categories,
            name="Tickets"
        )

        if category is None:
            category = await guild.create_category("Tickets")

        channel = await guild.create_text_channel(
            name=f"ticket-{interaction.user.name}".lower().replace(" ", "-"),
            category=category,
            overwrites=overwrites,
            topic=f"ticket-owner:{interaction.user.id}"
        )

        embed = discord.Embed(
            title="🎫 Support Ticket",
            description=(
                f"Hello {interaction.user.mention}!\n\n"
                f"**Reason:**\n{self.reason.value}"
            ),
            color=discord.Color.blurple()
        )

        await channel.send(
            content=interaction.user.mention,
            embed=embed,
            view=TicketControls()
        )

        await interaction.response.send_message(
            f"✅ Your ticket has been created: {channel.mention}",
            ephemeral=True
        )


# =====================================
# TICKET PANEL
# =====================================

class TicketPanel(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Create Ticket",
        emoji="🎫",
        style=discord.ButtonStyle.green,
        custom_id="create_ticket"
    )
    async def create_ticket(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_modal(
            TicketModal()
        )


# =====================================
# TICKET CONTROLS
# =====================================

class TicketControls(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Close Ticket",
        emoji="🔒",
        style=discord.ButtonStyle.danger,
        custom_id="close_ticket"
    )
    async def close_ticket(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        channel = interaction.channel
        guild = interaction.guild

        if not channel.topic or not channel.topic.startswith("ticket-owner:"):
            return await interaction.response.send_message(
                "❌ This is not a valid ticket channel.",
                ephemeral=True
            )

        owner_id = int(channel.topic.split(":", 1)[1])

        is_owner = interaction.user.id == owner_id

        is_staff = (
            interaction.user.guild_permissions.manage_channels
            or (
                SUPPORT_ROLE_ID != 0
                and any(
                    role.id == SUPPORT_ROLE_ID
                    for role in interaction.user.roles
                )
            )
        )

        if not is_owner and not is_staff:
            return await interaction.response.send_message(
                "❌ You cannot close this ticket.",
                ephemeral=True
            )

        await interaction.response.defer()

        owner = guild.get_member(owner_id)

        if owner:
            await channel.set_permissions(
                owner,
                view_channel=False,
                send_messages=False
            )

        await channel.set_permissions(
            guild.default_role,
            view_channel=False
        )

        await channel.edit(
            name=f"closed-{channel.name}"[:100]
        )

        button.disabled = True

        await interaction.followup.send(
            "🔒 This ticket has been closed.",
            view=self
        )


# =====================================
# TICKET SETUP
# =====================================

@bot.tree.command(
    name="ticket-setup",
    description="Create the support ticket panel"
)
@admin_only()
async def ticket_setup(interaction: discord.Interaction):

    embed = discord.Embed(
        title="🎫 Support Tickets",
        description=(
            "Need help? Click the button below to open a support ticket.\n"
            "Our team will assist you as soon as possible."
        ),
        color=discord.Color.blurple()
    )

    await interaction.channel.send(
        embed=embed,
        view=TicketPanel()
    )

    await interaction.response.send_message(
        "✅ Ticket panel created!",
        ephemeral=True
    )


# =====================================
# PERSISTENT VIEWS
# =====================================

@bot.event
async def setup_hook():
    bot.add_view(TicketPanel())
    bot.add_view(TicketControls())


# =====================================
# ERROR HANDLING
# =====================================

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


# =====================================
# START BOT
# =====================================

bot.run(TOKEN)
