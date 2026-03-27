"""
JARVIS Sample Plugin
Demonstrates how to create a JARVIS plugin.
"""

import random
from core.command_schema import Command, CommandResult


JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "There are only 10 types of people in the world: those who understand binary and those who don't.",
    "A SQL query walks into a bar, sees two tables, and asks: 'Can I JOIN you?'",
    "Why was the JavaScript developer sad? Because he didn't Node how to Express himself.",
    "What's a computer's favorite snack? Microchips!",
    "Why do Java developers wear glasses? Because they can't C#.",
    "How many programmers does it take to change a light bulb? None. That's a hardware problem.",
    "What's the object-oriented way to become wealthy? Inheritance.",
]


def tell_joke(command: Command) -> CommandResult:
    """Tell a random joke."""
    joke = random.choice(JOKES)
    return CommandResult(True, joke)


def coin_flip(command: Command) -> CommandResult:
    """Flip a coin."""
    result = random.choice(["Heads", "Tails"])
    return CommandResult(True, f"🪙 {result}!")


def roll_dice(command: Command) -> CommandResult:
    """Roll a dice."""
    sides = command.parameters.get("sides", 6)
    try:
        sides = int(sides)
    except (ValueError, TypeError):
        sides = 6
    result = random.randint(1, sides)
    return CommandResult(True, f"🎲 You rolled a {result}! (d{sides})")


def register(registry):
    """Register this plugin's commands with JARVIS.
    
    This function is called automatically by the plugin loader.
    """
    registry.register("tell_joke", tell_joke, "Tell a random joke")
    registry.register("coin_flip", coin_flip, "Flip a coin")
    registry.register("roll_dice", roll_dice, "Roll a dice")
