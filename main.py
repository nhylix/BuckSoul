# Imports
import discord  # pip install py-cord
import os  # Pre-installed
from addons.rr_atlas import startup  # Local file
from discord.ext import commands  # Pre-installed with py-cord
from dotenv import load_dotenv  # pip install python-dotenv
import pytz  # pip install pytz
from datetime import datetime  # Pre-installed

load_dotenv()

bot = commands.Bot(intents=discord.Intents.default(), auto_sync_commands=True)
bot.tz = pytz.timezone(os.getenv("TIMEZONE"))
bot.start_time = datetime.now(bot.tz)
extensions = [  # Auto-load all command files in cmds/ directory
    f"cmds.{file[:-3]}" for file in os.listdir("cmds") if file.endswith(".py")
]


@bot.event
async def on_connect():  # Load extensions and print bot info on connect
    print(
        f"""
    ★ | Authenticated in Discord.  
    User: {bot.user.name}
    ID: {bot.user.id}
        """)

    if extensions:
        print("★ | Loading extensions...")
        for ext in extensions:
            try:
                bot.load_extension(ext)
                print(f"✓ | Loaded {ext}")
            except Exception as e:
                print(f"✗ | Failed to load {ext}: {e}")
        print()


@bot.event
async def on_ready():  # Print bot info on ready
    if not hasattr(bot, 'synced'):
        await bot.sync_commands(force=True)
        bot.synced = True
        print("✓ | Commands synced.")

    print("Guilds:")
    for guild in bot.guilds:
        print(f"- {guild.name} (ID: {guild.id})")
    print(f"✓ | Ready! Ping: {round(bot.latency * 1000)}ms")
    
@bot.before_invoke
async def auto_indicator(ctx):
    try:
        if isinstance(ctx, discord.ApplicationContext):
            if not ctx.response.is_done():
                await ctx.defer() 
    except discord.NotFound:
        pass
    except Exception as e:
        print(f"Error while acknowledging interaction: {e}")
        
# Startup
if __name__ == '__main__':
    db = startup(os.getenv("DB_URL"))  # Connect to MongoDB
    if db is None:
        raise ValueError("Database connection failed.")
    bot.run(os.getenv("TOKEN"))  # Start the bot
