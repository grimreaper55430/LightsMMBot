import discord
from discord.ext import commands
from discord.ui import Button, View
import asyncio

# ----------------------------
# BOT SETUP
# ----------------------------
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ----------------------------
# SETTINGS
# ----------------------------
TICKET_CATEGORY = "Tickets"
LOG_CHANNEL_NAME = "ticket-logs"
INACTIVITY_TIME = 45 * 60  # 45 minutes

STAFF_ROLES = ["Staff", "Moderator", "Management", "Founder"]

MM_TIERS = [
    "Middleman 0-150m",
    "Middleman 0-300m",
    "Middleman 0-500m",
    "Middleman 0-1b"
]

# ----------------------------
# CLOSE BUTTON (STAFF ONLY)
# ----------------------------
class CloseTicket(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.red)
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):

        # Staff only
        if not any(role.name in STAFF_ROLES for role in interaction.user.roles):
            return await interaction.response.send_message(
                "❌ Only Staff can close tickets.",
                ephemeral=True
            )

        await interaction.response.send_message(
            "🔒 Closing ticket now...",
            ephemeral=True
        )

        await interaction.channel.delete()

# ----------------------------
# AUTO CLOSE AFTER INACTIVITY
# ----------------------------
async def inactivity_timer(channel):
    last_message_time = asyncio.get_event_loop().time()

    while True:
        await asyncio.sleep(60)

        # If inactive too long
        if asyncio.get_event_loop().time() - last_message_time > INACTIVITY_TIME:
            await channel.send("⏳ Ticket closed due to 45 minutes of inactivity.")
            await channel.delete()
            break

        # Wait for a message
        try:
            msg = await bot.wait_for("message", timeout=60)
            if msg.channel == channel:
                last_message_time = asyncio.get_event_loop().time()
        except:
            pass

# ----------------------------
# OPEN TRADE TICKET
# ----------------------------
async def open_trade_ticket(interaction, selected_tier):

    guild = interaction.guild
    user = interaction.user

    category = discord.utils.get(guild.categories, name=TICKET_CATEGORY)
    if category is None:
        category = await guild.create_category(TICKET_CATEGORY)

    channel_name = f"trade-{user.name}".lower()

    ticket_channel = await guild.create_text_channel(
        channel_name,
        category=category
    )

    # Permissions
    await ticket_channel.set_permissions(guild.default_role, view_channel=False)
    await ticket_channel.set_permissions(user, view_channel=True, send_messages=True)

    # Staff Access
    for r in STAFF_ROLES:
        role = discord.utils.get(guild.roles, name=r)
        if role:
            await ticket_channel.set_permissions(role, view_channel=True)

    # Tier + Above Ping
    tier_index = MM_TIERS.index(selected_tier)
    ping_roles = MM_TIERS[tier_index:]

    ping_text = ""
    for role_name in ping_roles:
        role = discord.utils.get(guild.roles, name=role_name)
        if role:
            ping_text += role.mention + " "

    await interaction.response.send_message(
        f"✅ Trade ticket created: {ticket_channel.mention}",
        ephemeral=True
    )

    await ticket_channel.send(
        f"💎 **Trade Ticket Opened**\n"
        f"User: {user.mention}\n"
        f"Tier Needed: **{selected_tier}**\n\n"
        f"📢 Pinging Middlemen:\n{ping_text}\n\n"
        "**Please provide:**\n"
        "• Roblox usernames\n"
        "• Trade details\n"
        "• Proof of items/currency\n\n"
        "⚠️ Stay inside this ticket.",
        view=CloseTicket()
    )

    bot.loop.create_task(inactivity_timer(ticket_channel))

# ----------------------------
# OPEN SUPPORT TICKET
# ----------------------------
async def open_support_ticket(interaction):

    guild = interaction.guild
    user = interaction.user

    category = discord.utils.get(guild.categories, name=TICKET_CATEGORY)
    if category is None:
        category = await guild.create_category(TICKET_CATEGORY)

    channel_name = f"support-{user.name}".lower()

    ticket_channel = await guild.create_text_channel(
        channel_name,
        category=category
    )

    # Permissions
    await ticket_channel.set_permissions(guild.default_role, view_channel=False)
    await ticket_channel.set_permissions(user, view_channel=True, send_messages=True)

    # Staff Access
    for r in STAFF_ROLES:
        role = discord.utils.get(guild.roles, name=r)
        if role:
            await ticket_channel.set_permissions(role, view_channel=True)

    await interaction.response.send_message(
        f"✅ Support ticket created: {ticket_channel.mention}",
        ephemeral=True
    )

    await ticket_channel.send(
        f"🛠️ **Support / Scam Report Ticket Opened**\n"
        f"Hello {user.mention}!\n\n"
        "**Please provide:**\n"
        "• Issue details\n"
        "• Proof/screenshots\n"
        "• Roblox username(s)\n\n"
        "A staff member will respond soon.",
        view=CloseTicket()
    )

    bot.loop.create_task(inactivity_timer(ticket_channel))

# ----------------------------
# TICKET PANEL COMMAND
# ----------------------------
@bot.command()
async def ticketpanel(ctx):

    trade_button = Button(label="💎 Open Trade Ticket", style=discord.ButtonStyle.green)
    support_button = Button(label="🛠️ Support / Scam Report", style=discord.ButtonStyle.red)

    async def trade_callback(interaction):

        tier_view = View()

        for tier in MM_TIERS:
            btn = Button(label=tier.replace("Middleman ", ""), style=discord.ButtonStyle.blurple)

            async def tier_callback(interaction, tier=tier):
                await open_trade_ticket(interaction, tier)

            btn.callback = tier_callback
            tier_view.add_item(btn)

        await interaction.response.send_message(
            "Select your trade tier:",
            view=tier_view,
            ephemeral=True
        )

    async def support_callback(interaction):
        await open_support_ticket(interaction)

    trade_button.callback = trade_callback
    support_button.callback = support_callback

    view = View()
    view.add_item(trade_button)
    view.add_item(support_button)

    embed = discord.Embed(
        title="🎫 Lights MM Service Tickets",
        description=(
            "Open a ticket below:\n\n"
            "💎 Trade Ticket → Select tier, pings tier + above\n"
            "🛠️ Support/Scam → General help\n\n"
            "🔒 Only Staff can close tickets."
        ),
        color=discord.Color.purple()
    )

    await ctx.send(embed=embed, view=view)

# ----------------------------
# READY EVENT
# ----------------------------
@bot.event
async def on_ready():
    print(f"✅ {bot.user} is online!")

# ----------------------------
# RUN BOT
# ----------------------------
import os
bot.run(os.getenv("TOKEN"))