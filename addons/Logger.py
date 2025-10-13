import logging
import os
from pytz import timezone
from datetime import datetime
from logging.handlers import RotatingFileHandler

# Ensure logs directory exists
os.makedirs("logs", exist_ok=True)

# Logger Setup
logger = logging.getLogger("bot")
logger.setLevel(logging.DEBUG)  # Capture all levels

# Console Handler (for immediate feedback)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Log Format (with time zone adjustment)
formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s", datefmt='%m/%d/%Y %I:%M:%S %p')
formatter.converter = lambda *args: datetime.now(tz=timezone('America/Bogota')).timetuple()

# Custom Filters to separate logs
class InfoFilter(logging.Filter):
    def filter(self, record):
        return record.levelno >= logging.INFO  # Allows INFO, WARNING, ERROR, CRITICAL

class DebugFilter(logging.Filter):
    def filter(self, record):
        return True  # Allows ALL levels (DEBUG and higher)

# Apply Formatter
console_handler.setFormatter(formatter)

# Add Handlers to Logger
logger.addHandler(console_handler)

# Custom Logging Function
async def logs(type, category, message, ctx=None):
    func = getattr(logger, type, None)  # Get the logging function dynamically
    if func is not None:
        if ctx is not None:
            func(f"[{category.upper()}] {message} (User: {ctx.author} ({ctx.author.id}), Guild: {ctx.guild} ({ctx.guild.id}))")
        else:
            func(f"[{category.upper()}] {message}")
    else:
        logger.error(f"[LOG ERROR] Invalid log type: {type} on category {category} with message {message}")
