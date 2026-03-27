"""
JARVIS Intent Classifier
Determines whether user input should be handled locally or via cloud AI.
"""

import re
from typing import Literal
from utils.logger import setup_logger

log = setup_logger("ai.classifier")

# Intent complexity categories
IntentLevel = Literal["simple_command", "conversational", "complex_reasoning"]


# Keywords that indicate simple, executable desktop commands
SIMPLE_COMMAND_PATTERNS = [
    r"\b(open|launch|start|run)\b.*\b(app|application|program|browser|chrome|firefox|edge|notepad|calculator|explorer|terminal|cmd|spotify|vscode|code)\b",
    r"\b(close|quit|exit|kill|stop|end)\b.*\b(app|application|program|process)\b",
    r"\b(close|quit|exit|kill)\b\s+\w+",
    r"\b(search|google|look up|find)\b",
    r"\b(shut\s*down|restart|reboot|sleep|lock|log\s*off)\b",
    r"\b(volume|mute|unmute|brightness)\b",
    r"\b(screenshot|screen\s*shot|capture\s*screen)\b",
    r"\b(create|make|new)\s+(file|folder|directory)\b",
    r"\b(delete|remove|trash)\s+(file|folder|directory)\b",
    r"\b(copy|move|rename)\s+(file|folder)\b",
    r"\b(list|show)\s+(files|folders|directory)\b",
    r"\b(what\s+time|current\s+time|date\s+today)\b",
    r"\b(system\s+info|battery|cpu|memory|disk)\b",
    r"\b(play|youtube)\b",
    r"\b(open|go\s+to|navigate)\b.*\.(com|org|net|io|dev)\b",
    # Screen control patterns
    r"\b(click|tap|press)\b.*\b(at|on|button|screen|position)\b",
    r"\b(type|write|enter|input)\b.*\b(text|into|field)\b",
    r"\b(scroll)\b.*\b(up|down|page)\b",
    r"\b(move\s+mouse|cursor)\b",
    r"\b(double[\s-]?click|right[\s-]?click)\b",
    r"\b(press|hit)\s+(enter|tab|escape|space|backspace|delete)\b",
    r"\b(ctrl|alt|shift)\s*\+\s*\w+",
    # Window management patterns
    r"\b(minimize|maximise|maximize|restore|resize|focus|bring)\b.*\b(window|app)\b",
    r"\b(move|arrange|snap|tile)\b.*\b(window|screen)\b",
    r"\b(list|show)\s+(windows|open\s+apps)\b",
    r"\b(switch\s+to|go\s+to|alt[\s-]?tab)\b",
    r"\b(focus)\s+\w+",
]

# Keywords indicating conversational / simple Q&A
CONVERSATIONAL_PATTERNS = [
    r"^(hi|hello|hey|good\s+(morning|afternoon|evening)|thanks|thank you|bye|goodbye)\b",
    r"\b(how\s+are\s+you|what\'?s\s+up|who\s+are\s+you|your\s+name)\b",
    r"\b(tell\s+me\s+a\s+joke|say\s+something)\b",
    r"^(yes|no|ok|okay|sure|alright|got\s+it)\b",
]

# Keywords that indicate complex reasoning needed
COMPLEX_PATTERNS = [
    r"\b(explain|describe|compare|analyze|summarize|write|compose|draft)\b",
    r"\b(why|how\s+does|what\s+is\s+the\s+difference|pros?\s+and\s+cons?)\b",
    r"\b(code|program|script|function|algorithm|debug)\b",
    r"\b(translate|convert|calculate|solve|equation)\b",
    r"\b(essay|article|report|story|poem|email)\b",
    r"\b(recommend|suggest|advise|help\s+me\s+(decide|choose|think))\b",
    r"\b(plan|strategy|roadmap|architecture|design)\b",
]


def classify_intent(user_input: str) -> IntentLevel:
    """Classify user input into complexity category.
    
    Returns:
        'simple_command' — Can be handled by local LLM + executed
        'conversational' — Simple chat, local LLM is fine
        'complex_reasoning' — Needs cloud AI for quality response
    """
    text = user_input.lower().strip()

    # Check simple commands first (highest priority)
    for pattern in SIMPLE_COMMAND_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            log.debug(f"Classified as simple_command: '{text[:60]}'")
            return "simple_command"

    # Check conversational
    for pattern in CONVERSATIONAL_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            log.debug(f"Classified as conversational: '{text[:60]}'")
            return "conversational"

    # Check complex reasoning
    for pattern in COMPLEX_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            log.debug(f"Classified as complex_reasoning: '{text[:60]}'")
            return "complex_reasoning"

    # Default: if input is short, treat as simple; if long, treat as complex
    if len(text.split()) <= 8:
        log.debug(f"Default classified as conversational (short): '{text[:60]}'")
        return "conversational"
    else:
        log.debug(f"Default classified as complex_reasoning (long): '{text[:60]}'")
        return "complex_reasoning"
