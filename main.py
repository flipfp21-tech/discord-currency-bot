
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

    embed.set_footer(text="Currency Store")

    await channel.send(embed=embed)

    await interaction.response.send_message(
        f"✅ Pending order sent to {channel.mention}!",
        ephemeral=True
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

    embed.set_footer(text="Currency Store")

    await channel.send(embed=embed)

    await interaction.response.send_message(
        f"✅ Completed order sent to {channel.mention}!",
        ephemeral=True
    )
