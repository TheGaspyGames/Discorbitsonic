"""Logging helpers for embeds used across commands."""
from __future__ import annotations

import datetime as dt
from typing import Optional

import discord

from .config import config_manager


def _make_embed(title: str, description: str, color: discord.Color = discord.Color.blue()) -> discord.Embed:
    embed = discord.Embed(title=title, description=description, color=color, timestamp=dt.datetime.utcnow())
    return embed


async def send_log_message(client: discord.Client, title: str, message: str, color: discord.Color = discord.Color.blue()) -> None:
    channel_id = config_manager.get("LOG_CHANNEL_ID")
    if not channel_id:
        return
    channel = client.get_channel(int(channel_id))
    if not isinstance(channel, discord.TextChannel):
        return
    embed = _make_embed(title, message, color)
    try:
        await channel.send(embed=embed)
    except discord.HTTPException:
        pass


async def send_error_report(
    client: discord.Client,
    error_message: str,
    command_name: Optional[str] = None,
    user_id: Optional[int | str] = None,
) -> None:
    description = f"**Error:** {error_message}"
    if command_name:
        description += f"\n**Command:** {command_name}"
    if user_id:
        description += f"\n**User ID:** {user_id}"
    await send_log_message(client, "🚨 Error", description, discord.Color.red())


async def send_command_log(
    client: discord.Client,
    command_name: str,
    user: discord.User | discord.Member,
    additional_info: Optional[str] = None,
) -> None:
    if not config_manager.get("COMMAND_LOGGING_ENABLED", True):
        return
    description = f"👤 {user} ({user.id})\n🔧 /{command_name}"
    if additional_info:
        description += f"\n📝 {additional_info}"
    await send_log_message(client, "⚡ Comando Usado", description)
