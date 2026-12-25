
import os
import re
import sqlite3
import discord
from discord import app_commands
from discord.ext import commands

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────

TOKEN = os.getenv("DISCORD_TOKEN")

PENDING_CHANNEL_ID = 1585835352780705914
COMPLETED_CHANNEL_ID = 1585835381126078464

DB = sqlite3.connect("bot_settings.db")
DB.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        guild_id INTEGER,
        setting TEXT,
        value TEXT,
        PRIMARY KEY (guild_id, setting)
    )
""")
DB.commit()


def get_setting(guild_id: int, setting: str):
    row = DB.execute(
        "SELECT value FROM settings WHERE guild_id = ? AND setting = ?",
        (guild_id, setting)
    ).fetchone()
    return row[0] if row else None


def set_setting(guild_id: int, setting: str, value: str):
    DB.execute(
        "INSERT OR REPLACE INTO settings (guild_id, setting, value) VALUES (?, ?, ?)",
        (guild_id, setting, value)
    )
    DB.commit()


# ─────────────────────────────────────────────
# BOT
# ─────────────────────────────────────────────

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

class StoreBot(commands.Bot):
    async def setup_hook(self):
        self.add_view(TicketPanel())
        self.add_view(TicketControls())
        await self.tree.sync()

bot = StoreBot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"Bot online: {bot.user}")


# ─────────────────────────────────────────────
# PERMISSION CHECK
# ─────────────────────────────────────────────

def is_admin():
    async def predicate(interaction: discord.Interaction):
        return interaction.user.guild_permissions.manage_channels
    return app_commands.check(predicate)


# ─────────────────────────────────────────────
# MODERATION COMMANDS
# ─────────────────────────────────────────────

@bot.tree.command(name="lock", description="Lock this channel")
@is_admin()
async def lock(interaction: discord.Interaction):
    await interaction.channel.set_permissions(
        interaction.guild.default_role, send_messages=False
    )
    await interaction.response.send_message("🔒 Channel locked.", ephemeral=True)


@bot.tree.command(name="unlock", description="Unlock this channel")
@is_admin()
async def unlock(interaction: discord.Interaction):
    await interaction.channel.set_permissions(
        interaction.guild.default_role, send_messages=None
    )
    await interaction.response.send_message("🔓 Channel unlocked.", ephemeral=True)


@bot.tree.command(name="hide", description="Hide this channel from @everyone")
@is_admin()
async def hide(interaction: discord.Interaction):
    await interaction.channel.set_permissions(
        interaction.guild.default_role, view_channel=False
    )
    await interaction.response.send_message("👁️ Channel hidden.", ephemeral=True)


@bot.tree.command(name="unhide", description="Make this channel visible again")
@is_admin()
async def unhide(interaction: discord.Interaction):
    await interaction.channel.set_permissions(
        interaction.guild.default_role, view_channel=None
    )
    await interaction.response.send_message("👁️ Channel visible.", ephemeral=True)


@bot.tree.command(name="slowmode", description="Set channel slowmode")
@app_commands.describe(seconds="Slowmode in seconds (0–21600)")
@is_admin()
async def slowmode(interaction: discord.Interaction, seconds: app_commands.Range[int, 0, 21600]):
    await interaction.channel.edit(slowmode_delay=seconds)
    await interaction.response.send_message(
        f"⏱️ Slowmode set to **{seconds} seconds**.", ephemeral=True
    )


@bot.tree.command(name="clear", description="Delete recent messages")
@app_commands.describe(amount="Number of messages to delete (1–100)")
@is_admin()
async def clear(interaction: discord.Interaction, amount: app_commands.Range[int, 1, 100]):
    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=amount)
    await interaction.followup.send(
        f"🧹 Deleted **{len(deleted)} messages**.", ephemeral=True
    )


# ─────────────────────────────────────────────
# ORDER COMMANDS — FIXED CHANNELS
# ─────────────────────────────────────────────

async def send_order(interaction, channel_id: int, title: str, status: str,
                     currency: str, price: str, color: discord.Color):
    await interaction.response.defer(ephemeral=True)

    channel = interaction.guild.get_channel(channel_id)
    if channel is None:
        try:
            channel = await interaction.guild.fetch_channel(channel_id)
        except discord.NotFound:
            await interaction.followup.send(
                "❌ The configured order channel could not be found.",
                ephemeral=True
            )
            return

    embed = discord.Embed(
        title=title,
        color=color,
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Username", value="Anonymous", inline=True)
    embed.add_field(name="Currency", value=currency, inline=True)
    embed.add_field(name="Paid", value=price, inline=True)
    embed.add_field(name="Status", value=status, inline=False)
    embed.set_footer(text="Order Management")

    await channel.send(embed=embed)
    await interaction.followup.send(
        f"✅ Order posted in {channel.mention}.", ephemeral=True
    )


@bot.tree.command(name="pending", description="Post a pending order")
@app_commands.describe(currency="Amount of currency", price="Amount paid")
@is_admin()
async def pending(interaction: discord.Interaction, currency: str, price: str):
    await send_order(
        interaction,
        PENDING_CHANNEL_ID,
        "📥 PENDING ORDER",
        "Waiting for delivery",
        currency,
        price,
        discord.Color.orange()
    )


@bot.tree.command(name="completed", description="Post a completed order")
@app_commands.describe(currency="Amount of currency", price="Amount paid")
@is_admin()
async def completed(interaction: discord.Interaction, currency: str, price: str):
    await send_order(
        interaction,
        COMPLETED_CHANNEL_ID,
        "✅ COMPLETED ORDER",
        "Successfully delivered",
        currency,
        price,
        discord.Color.green()
    )


# ─────────────────────────────────────────────
# AUTOROLE
# ─────────────────────────────────────────────

@bot.tree.command(name="autorole", description="Set the role given to new members")
@app_commands.describe(role="Role to automatically give new members")
@is_admin()
async def autorole(interaction: discord.Interaction, role: discord.Role):
    if role.is_default() or role >= interaction.guild.me.top_role:
        await interaction.response.send_message(
            "❌ I can't assign that role. Move my bot role above it.",
            ephemeral=True
        )
        return

    set_setting(interaction.guild.id, "autorole", str(role.id))
    await interaction.response.send_message(
        f"✅ New members will automatically receive {role.mention}.",
        ephemeral=True
    )


@bot.event
async def on_member_join(member: discord.Member):
    role_id = get_setting(member.guild.id, "autorole")
    if not role_id:
        return

    role = member.guild.get_role(int(role_id))
    if role:
        try:
            await member.add_roles(role, reason="Automatic member role")
        except discord.Forbidden:
            print(f"Could not assign autorole in {member.guild.name}")


# ─────────────────────────────────────────────
# TICKET SYSTEM
# ─────────────────────────────────────────────

class TicketModal(discord.ui.Modal, title="Open a Support Ticket"):
    reason = discord.ui.TextInput(
        label="How can we help you?",
        placeholder="Explain what you need help with...",
        style=discord.TextStyle.paragraph,
        max_length=1000
    )

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        category_id = get_setting(guild.id, "ticket_category")
        support_id = get_setting(guild.id, "ticket_support")

        category = guild.get_channel(int(category_id)) if category_id else None
        if category is None:
            await interaction.response.send_message(
                "❌ Tickets aren't configured yet. Ask an administrator to run /ticket-setup.",
                ephemeral=True
            )
            return

        # Prevent users opening multiple active tickets
        existing = discord.utils.get(
            guild.text_channels,
            topic=f"ticket-owner:{interaction.user.id}"
        )
        if existing:
            await interaction.response.send_message(
                f"⚠️ You already have an open ticket: {existing.mention}",
                ephemeral=True
            )
            return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                attach_files=True,
                embed_links=True
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                manage_channels=True
            )
        }

        support_role = guild.get_role(int(support_id)) if support_id else None
        if support_role:
            overwrites[support_role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True
            )

        safe_name = re.sub(r"[^a-z0-9-]", "-", interaction.user.name.lower())
        channel = await guild.create_text_channel(
            name=f"ticket-{safe_name}"[:90],
            category=category,
            overwrites=overwrites,
            topic=f"ticket-owner:{interaction.user.id}"
        )

        embed = discord.Embed(
            title="🎫 Support Ticket",
            description=(
                f"Welcome {interaction.user.mention}!\n\n"
                "Your ticket has been created. A team member will assist you soon.\n\n"
                f"**Reason:**\n{self.reason.value}"
            ),
            color=discord.Color.blurple()
        )
        embed.set_footer(text="Please do not share passwords or sensitive information.")

        await channel.send(
            content=support_role.mention if support_role else None,
            embed=embed,
            view=TicketControls()
        )
        await interaction.response.send_message(
            f"✅ Your ticket is ready: {channel.mention}",
            ephemeral=True
        )


class TicketPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Create a Ticket",
        emoji="🎫",
        style=discord.ButtonStyle.primary,
        custom_id="store:create_ticket"
    )
    async def create_ticket(self, interaction: discord.Interaction,
                            button: discord.ui.Button):
        await interaction.response.send_modal(TicketModal())


class TicketControls(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Close Ticket",
        emoji="🔒",
        style=discord.ButtonStyle.danger,
        custom_id="store:close_ticket"
    )
    async def close_ticket(self, interaction: discord.Interaction,
                           button: discord.ui.Button):
        channel = interaction.channel
        owner_id = None

        if channel.topic and channel.topic.startswith("ticket-owner:"):
            try:
                owner_id = int(channel.topic.split(":")[1])
            except ValueError:
                pass

        is_owner = owner_id == interaction.user.id
        is_staff = interaction.user.guild_permissions.manage_channels

        if not (is_owner or is_staff):
            await interaction.response.send_message(
                "❌ Only the ticket owner or an administrator can close this ticket.",
                ephemeral=True
            )
            return

        await interaction.response.defer()
        await channel.set_permissions(
            interaction.guild.default_role,
            view_channel=False
        )

        if owner_id:
            owner = interaction.guild.get_member(owner_id)
            if owner:
                await channel.set_permissions(
                    owner,
                    view_channel=False,
                    send_messages=False
                )

        await channel.edit(name=f"closed-{channel.name}"[:100])
        await interaction.followup.send(
            f"🔒 Ticket closed by {interaction.user.mention}."
        )


@bot.tree.command(name="ticket-setup", description="Set up the ticket panel")
@app_commands.describe(
    panel_channel="Channel where the ticket panel will be posted",
    category="Category where private tickets will be created",
    support_role="Optional role that can view and answer tickets"
)
@is_admin()
async def ticket_setup(
    interaction: discord.Interaction,
    panel_channel: discord.TextChannel,
    category: discord.CategoryChannel,
    support_role: discord.Role = None
):
    set_setting(interaction.guild.id, "ticket_category", str(category.id))
    set_setting(
        interaction.guild.id,
        "ticket_support",
        str(support_role.id) if support_role else ""
    )

    embed = discord.Embed(
        title="🎫 Customer Support",
        description=(
            "Need help with an order or have a question?\n\n"
            "Click the button below to open a private support ticket.\n"
            "Please explain your issue clearly so we can help you faster."
        ),
        color=discord.Color.blurple()
    )
    embed.set_footer(text="Support Center • We are here to help")

    await panel_channel.send(embed=embed, view=TicketPanel())
    await interaction.response.send_message(
        f"✅ Ticket panel posted in {panel_channel.mention}.\n"
        f"Tickets will be created in **{category.name}**.",
        ephemeral=True
    )


# ─────────────────────────────────────────────
# ERROR HANDLING
# ─────────────────────────────────────────────

@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.CheckFailure):
        message = "❌ You don't have permission to use this command."
    else:
        print(f"Command error: {error}")
        message = "❌ Something went wrong while running that command."

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


# ─────────────────────────────────────────────
# START
# ─────────────────────────────────────────────

if not TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN environment variable.")

bot.run(TOKEN)
