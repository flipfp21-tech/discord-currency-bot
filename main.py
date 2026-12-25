
import os
import re
import sqlite3

import discord
from discord import app_commands
from discord.ext import commands

# ---------------- CONFIG ----------------

TOKEN = os.getenv("DISCORD_TOKEN")

PENDING_CHANNEL_ID = 1585835352780705914
COMPLETED_CHANNEL_ID = 1585835381126078464

try:
    SUPPORT_ROLE_ID = int(os.getenv("SUPPORT_ROLE_ID", "0") or 0)
except ValueError:
    SUPPORT_ROLE_ID = 0

if not TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN in Railway Variables.")

# ---------------- DATABASE ----------------

DB = sqlite3.connect("bot_settings.db")
DB.execute("""
CREATE TABLE IF NOT EXISTS settings (
    guild_id INTEGER NOT NULL,
    setting TEXT NOT NULL,
    value TEXT,
    PRIMARY KEY (guild_id, setting)
)
""")
DB.commit()


def get_setting(guild_id, setting):
    row = DB.execute(
        "SELECT value FROM settings WHERE guild_id=? AND setting=?",
        (guild_id, setting)
    ).fetchone()
    return row[0] if row else None


def set_setting(guild_id, setting, value):
    DB.execute(
        "INSERT OR REPLACE INTO settings VALUES (?, ?, ?)",
        (guild_id, setting, value)
    )
    DB.commit()


# ---------------- BOT ----------------

intents = discord.Intents.default()
intents.members = True
intents.message_content = False


class StoreBot(commands.Bot):
    async def setup_hook(self):
        self.add_view(TicketPanel())
        self.add_view(TicketControls())

        try:
            synced = await self.tree.sync()
            print(f"Synced {len(synced)} slash commands.")
        except discord.HTTPException as error:
            print(f"Command sync error: {error}")


bot = StoreBot(command_prefix="!", intents=intents)


# ---------------- HELPERS ----------------

def is_support_staff(member):
    return (
        member.guild_permissions.manage_channels
        or (
            SUPPORT_ROLE_ID != 0
            and any(role.id == SUPPORT_ROLE_ID for role in member.roles)
        )
    )


async def get_text_channel(guild, channel_id):
    channel = guild.get_channel(channel_id)

    if isinstance(channel, discord.TextChannel):
        return channel

    try:
        channel = await guild.fetch_channel(channel_id)
        if isinstance(channel, discord.TextChannel):
            return channel
    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
        pass

    return None


# ---------------- MODERATION ----------------

@bot.tree.command(name="lock", description="Lock this channel.")
@app_commands.checks.has_permissions(manage_channels=True)
async def lock(interaction: discord.Interaction):
    if not isinstance(interaction.channel, discord.TextChannel):
        return await interaction.response.send_message(
            "Use this in a text channel.", ephemeral=True
        )

    overwrite = interaction.channel.overwrites_for(
        interaction.guild.default_role
    )
    overwrite.send_messages = False

    await interaction.channel.set_permissions(
        interaction.guild.default_role, overwrite=overwrite
    )
    await interaction.response.send_message("🔒 Channel locked.")


@bot.tree.command(name="unlock", description="Unlock this channel.")
@app_commands.checks.has_permissions(manage_channels=True)
async def unlock(interaction: discord.Interaction):
    if not isinstance(interaction.channel, discord.TextChannel):
        return await interaction.response.send_message(
            "Use this in a text channel.", ephemeral=True
        )

    overwrite = interaction.channel.overwrites_for(
        interaction.guild.default_role
    )
    overwrite.send_messages = None

    await interaction.channel.set_permissions(
        interaction.guild.default_role, overwrite=overwrite
    )
    await interaction.response.send_message("🔓 Channel unlocked.")


@bot.tree.command(name="hide", description="Hide this channel.")
@app_commands.checks.has_permissions(manage_channels=True)
async def hide(interaction: discord.Interaction):
    if not isinstance(interaction.channel, discord.TextChannel):
        return await interaction.response.send_message(
            "Use this in a text channel.", ephemeral=True
        )

    overwrite = interaction.channel.overwrites_for(
        interaction.guild.default_role
    )
    overwrite.view_channel = False

    await interaction.channel.set_permissions(
        interaction.guild.default_role, overwrite=overwrite
    )
    await interaction.response.send_message("🙈 Channel hidden.")


@bot.tree.command(name="unhide", description="Unhide this channel.")
@app_commands.checks.has_permissions(manage_channels=True)
async def unhide(interaction: discord.Interaction):
    if not isinstance(interaction.channel, discord.TextChannel):
        return await interaction.response.send_message(
            "Use this in a text channel.", ephemeral=True
        )

    overwrite = interaction.channel.overwrites_for(
        interaction.guild.default_role
    )
    overwrite.view_channel = None

    await interaction.channel.set_permissions(
        interaction.guild.default_role, overwrite=overwrite
    )
    await interaction.response.send_message("👀 Channel unhidden.")


@bot.tree.command(name="slowmode", description="Set channel slowmode.")
@app_commands.describe(seconds="Slowmode from 0 to 21600 seconds")
@app_commands.checks.has_permissions(manage_channels=True)
async def slowmode(
    interaction: discord.Interaction,
    seconds: app_commands.Range[int, 0, 21600]
):
    if not isinstance(interaction.channel, discord.TextChannel):
        return await interaction.response.send_message(
            "Use this in a text channel.", ephemeral=True
        )

    await interaction.channel.edit(slowmode_delay=seconds)
    await interaction.response.send_message(
        f"🐢 Slowmode set to {seconds} seconds."
    )


@bot.tree.command(name="clear", description="Delete recent messages.")
@app_commands.describe(amount="Number of messages to delete (1-100)")
@app_commands.checks.has_permissions(manage_messages=True)
async def clear(
    interaction: discord.Interaction,
    amount: app_commands.Range[int, 1, 100]
):
    if not isinstance(interaction.channel, discord.TextChannel):
        return await interaction.response.send_message(
            "Use this in a text channel.", ephemeral=True
        )

    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=amount)

    await interaction.followup.send(
        f"🧹 Deleted {len(deleted)} messages.", ephemeral=True
    )


# ---------------- ORDERS ----------------

@bot.tree.command(name="pending", description="Post a pending order.")
async def pending(interaction: discord.Interaction, order: str):
    channel = await get_text_channel(
        interaction.guild, PENDING_CHANNEL_ID
    )

    if channel is None:
        return await interaction.response.send_message(
            "Pending channel not found. Check its ID and bot permissions.",
            ephemeral=True
        )

    embed = discord.Embed(
        title="🕒 Pending Order",
        description=order,
        color=discord.Color.orange()
    )
    embed.set_footer(text=f"Posted by {interaction.user}")

    await channel.send(embed=embed)
    await interaction.response.send_message(
        f"Posted in {channel.mention}.", ephemeral=True
    )


@bot.tree.command(name="completed", description="Post a completed order.")
async def completed(interaction: discord.Interaction, order: str):
    channel = await get_text_channel(
        interaction.guild, COMPLETED_CHANNEL_ID
    )

    if channel is None:
        return await interaction.response.send_message(
            "Completed channel not found. Check its ID and bot permissions.",
            ephemeral=True
        )

    embed = discord.Embed(
        title="✅ Completed Order",
        description=order,
        color=discord.Color.green()
    )
    embed.set_footer(text=f"Posted by {interaction.user}")

    await channel.send(embed=embed)
    await interaction.response.send_message(
        f"Posted in {channel.mention}.", ephemeral=True
    )


# ---------------- AUTOROLE ----------------

@bot.tree.command(name="autorole", description="Set the new-member role.")
@app_commands.checks.has_permissions(manage_roles=True)
async def autorole(
    interaction: discord.Interaction,
    role: discord.Role
):
    bot_member = interaction.guild.me

    if bot_member is None or role >= bot_member.top_role:
        return await interaction.response.send_message(
            "Move my bot role above the role you want me to assign.",
            ephemeral=True
        )

    set_setting(interaction.guild_id, "autorole", str(role.id))

    await interaction.response.send_message(
        f"✅ Autorole set to {role.mention}.", ephemeral=True
    )


@bot.event
async def on_member_join(member: discord.Member):
    role_id = get_setting(member.guild.id, "autorole")

    if not role_id:
        return

    role = member.guild.get_role(int(role_id))

    if role is None:
        return

    try:
        await member.add_roles(role, reason="Configured autorole")
    except discord.HTTPException as error:
        print(f"Autorole error: {error}")


# ---------------- TICKETS ----------------

class TicketModal(discord.ui.Modal, title="Create a Support Ticket"):
    subject = discord.ui.TextInput(
        label="What do you need help with?",
        placeholder="Describe your question or order issue...",
        max_length=300,
        style=discord.TextStyle.paragraph
    )

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild

        if guild is None:
            return await interaction.response.send_message(
                "This can only be used in a server.", ephemeral=True
            )

        existing = discord.utils.find(
            lambda channel: (
                isinstance(channel, discord.TextChannel)
                and not channel.name.startswith("closed-")
                and channel.topic == f"ticket-owner:{interaction.user.id}"
            ),
            guild.text_channels
        )

        if existing:
            return await interaction.response.send_message(
                f"You already have a ticket: {existing.mention}",
                ephemeral=True
            )

        bot_member = guild.me

        if bot_member is None:
            return await interaction.response.send_message(
                "Couldn't verify bot permissions.", ephemeral=True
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
            bot_member: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                read_message_history=True
            )
        }

        support_role = (
            guild.get_role(SUPPORT_ROLE_ID)
            if SUPPORT_ROLE_ID else None
        )

        if support_role:
            overwrites[support_role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True
            )

        safe_name = re.sub(
            r"[^a-z0-9-]", "-", interaction.user.name.lower()
        )
        safe_name = re.sub(r"-+", "-", safe_name).strip("-")[:20]
        channel_name = f"ticket-{safe_name or 'member'}"

        try:
            ticket_channel = await guild.create_text_channel(
                name=channel_name,
                topic=f"ticket-owner:{interaction.user.id}",
                overwrites=overwrites,
                reason=f"Ticket opened by {interaction.user}"
            )
        except discord.Forbidden:
            return await interaction.response.send_message(
                "I need Manage Channels permission to create tickets.",
                ephemeral=True
            )
        except discord.HTTPException as error:
            return await interaction.response.send_message(
                f"Ticket creation failed: {error}", ephemeral=True
            )

        embed = discord.Embed(
            title="🎫 Support Ticket",
            description=(
                f"Hello {interaction.user.mention}!\n"
                "Staff will be with you soon.\n\n"
                f"**Request:**\n{self.subject.value}"
            ),
            color=discord.Color.blurple()
        )

        mentions = interaction.user.mention
        if support_role:
            mentions += f" {support_role.mention}"

        try:
            await ticket_channel.send(
                content=mentions,
                embed=embed,
                view=TicketControls()
            )
        except discord.HTTPException:
            try:
                await ticket_channel.delete()
            except discord.HTTPException:
                pass

            return await interaction.response.send_message(
                "Ticket was created, but I couldn't post its opening message.",
                ephemeral=True
            )

        await interaction.response.send_message(
            f"Your ticket has been created: {ticket_channel.mention}",
            ephemeral=True
        )


class TicketPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Create Ticket",
        emoji="🎫",
        style=discord.ButtonStyle.primary,
        custom_id="storebot:ticket:create"
    )
    async def create_ticket(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_modal(TicketModal())


class TicketControls(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Close Ticket",
        emoji="🔒",
        style=discord.ButtonStyle.danger,
        custom_id="storebot:ticket:close"
    )
    async def close_ticket(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        channel = interaction.channel

        if not isinstance(channel, discord.TextChannel) or not channel.topic:
            return await interaction.response.send_message(
                "This is not a ticket channel.", ephemeral=True
            )

        match = re.fullmatch(
            r"ticket-owner:(\d+)", channel.topic
        )

        if not match:
            return await interaction.response.send_message(
                "Couldn't identify the ticket owner.", ephemeral=True
            )

        owner_id = int(match.group(1))
        is_owner = interaction.user.id == owner_id

        staff = (
            isinstance(interaction.user, discord.Member)
            and is_support_staff(interaction.user)
        )

        if not (is_owner or staff):
            return await interaction.response.send_message(
                "Only the ticket owner or support staff can close this ticket.",
                ephemeral=True
            )

        await interaction.response.defer(ephemeral=True)

        try:
            everyone = channel.overwrites_for(
                channel.guild.default_role
            )
            everyone.view_channel = False

            await channel.set_permissions(
                channel.guild.default_role,
                overwrite=everyone
            )

            owner = channel.guild.get_member(owner_id)

            if owner:
                owner_permissions = channel.overwrites_for(owner)
                owner_permissions.view_channel = False
                owner_permissions.send_messages = False

                await channel.set_permissions(
                    owner, overwrite=owner_permissions
                )

            if not channel.name.startswith("closed-"):
                await channel.edit(
                    name=f"closed-{channel.name}"[:100],
                    reason=f"Ticket closed by {interaction.user}"
                )

            button.disabled = True
            await interaction.message.edit(view=self)

            await interaction.followup.send(
                "🔒 Ticket closed. Staff access is retained.",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.followup.send(
                "I need Manage Channels permission to close tickets.",
                ephemeral=True
            )
        except discord.HTTPException as error:
            await interaction.followup.send(
                f"Ticket closing failed: {error}", ephemeral=True
            )


@bot.tree.command(
    name="ticket-setup",
    description="Post the support ticket panel."
)
@app_commands.checks.has_permissions(manage_guild=True)
async def ticket_setup(interaction: discord.Interaction):
    if not isinstance(interaction.channel, discord.TextChannel):
        return await interaction.response.send_message(
            "Use this command in a text channel.", ephemeral=True
        )

    embed = discord.Embed(
        title="🎫 Need Help?",
        description="Press the button below to open a private support ticket.",
        color=discord.Color.blurple()
    )

    await interaction.channel.send(
        embed=embed,
        view=TicketPanel()
    )

    await interaction.response.send_message(
        "✅ Ticket panel posted.", ephemeral=True
    )


# ---------------- ERROR HANDLING ----------------

@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.MissingPermissions):
        message = "❌ You don't have permission to use that command."
    elif isinstance(error, app_commands.BotMissingPermissions):
        message = "❌ I'm missing a required permission."
    else:
        print(f"Application command error: {repr(error)}")
        message = "❌ Something went wrong."

    try:
        if interaction.response.is_done():
            await interaction.followup.send(
                message, ephemeral=True
            )
        else:
            await interaction.response.send_message(
                message, ephemeral=True
            )
    except discord.HTTPException:
        pass


# ---------------- START BOT ----------------

print("Starting StoreBot...")
bot.run(TOKEN)
