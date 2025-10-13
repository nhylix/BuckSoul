# Imports
import discord # pip install py-cord
import os # Pre-installed
from database import startup # Local file
from discord.ext import commands # Pre-installed with py-cord
from dotenv import load_dotenv # pip install python-dotenv

load_dotenv()

token = os.getenv("TOKEN") # Set on .env file
db_url = os.getenv("DB_URL") 
intents = discord.Intents.all() # For convenience; adjust as needed

bot = commands.Bot(intents=intents, auto_sync_commands=True)

extensions = [ # Auto-load all command files in cmds/ directory
    f"cmds.{file[:-3]}" for file in os.listdir("cmds") if file.endswith(".py")
]

# Events
# on_connect
@bot.event
async def on_connect():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    if not hasattr(bot, 'ext_loaded'):  # Custom attribute to prevent re-loading
        if extensions:
            print("Loading extensions...")
            for ext in extensions:
                try:
                    bot.load_extension(ext)
                    print(f"✓ Loaded {ext}")
                except Exception as e:
                    print(f"✗ Failed to load {ext}: {e}")
        bot.ext_loaded = True # Mark extensions as loaded
    if not hasattr(bot, 'synced'): # Custom attribute to prevent re-syncing
        await bot.sync_commands(force=True)
        bot.synced = True # Mark commands as synced
        print("✓ Commands synced.")

# on_ready
@bot.event
async def on_ready():
    print("Guilds:")
    for guild in bot.guilds: # List all guilds the bot is in
        print(f"- {guild.name} (ID: {guild.id})")
    print(f"✓ Ready! Ping: {round(bot.latency * 1000)}ms")
    print(f"Ready to go. Extensions loaded: {len(bot.extensions)}")
    

# Startup
if __name__ == '__main__':
    db = startup(db_url) # Connect to MongoDB
    if db is None:
        raise ValueError("Database connection failed.")
    bot.run(token) # Start the bot

