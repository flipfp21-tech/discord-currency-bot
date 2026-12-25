import os
import re
import sqlite3
import discord
from discord import app_commands
from discord.ext import commands

# -------------------- CONFIG --------------------

TOKEN = os.getenv("DISCORD_TOKEN")

PENDING_CHANNEL_ID = 1585835352780705914
COMPLETED_CHANNEL_ID = 1585835381126078464

# Optional: set this environment variable to your support/staff role ID.
SUPPORT_ROLE_ID = int(os.getenv("SUPPORT_ROLE_ID", "0") or 0)

if not TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN environment variable.")

# -------------------- DATABASE --------------------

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


# -------------------- BOT --------------------

intents = discord.Intents.default()
intents.members = True
intents.message_content = False

