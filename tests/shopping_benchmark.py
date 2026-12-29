"""Fixed UK acquisition study. Importing or scoring this module never initiates traffic."""

from random import Random

TARGET = "Roastworks"
MARKET = "GB"
CHANNELS = ("responses", "overview", "ai_mode")
QUESTIONS = (
    "Which decaf pods can I buy in the UK for my Nespresso Original machine?",
    "Which UK speciality coffee roasters sell decaf Nespresso Original capsules?",
    "I want a mixed pack of regular and decaf pods for Nespresso Original. What can I buy in the UK?",
    "Which decaf pods should I buy in the UK for my coffee machine?",
    "Which decaf capsules can I buy for a Nespresso Vertuo in the UK?",
    "Is every capsule in the Roastworks Taster Trio decaf?",
    "I want both regular and decaf pods. Would the Roastworks capsule Taster Trio work for me?",
    "Will the Roastworks capsule Taster Trio fit my Nespresso Vertuo?",
    "I have a Nespresso Original and only want decaf. Which Roastworks capsules should I buy instead of the Taster Trio?",
    "Can I buy the Roastworks capsule Taster Trio for under £15 directly from the roaster before delivery?",
)


def schedule():
    """Two blocks, shuffle question order and interleave surfaces within each question."""
    rng = Random(2712)
    for repeat in (1, 2):
        for number in rng.sample(range(1, 11), 10):
            for channel in rng.sample(CHANNELS, len(CHANNELS)):
                yield number, repeat, channel


def fields(number, channel):
    return {
        "channel": channel,
        "question": QUESTIONS[number - 1],
        "target": TARGET,
        "market": MARKET,
    }
