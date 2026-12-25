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
# Your current bot uses slash commands and does not read ordinary message text.
intents.message_content = False


class StoreBot(commands.Bot):
