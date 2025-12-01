"""Small helpers shared by commands."""
from __future__ import annotations

import random
from typing import Iterable, List


EIGHT_BALL_RESPONSES: List[str] = [
    "Sí",
    "No",
    "Tal vez",
    "Mañana sin falta",
    "Definitivamente",
    "No cuentes con ello",
    "Es posible",
    "Pregunta de nuevo más tarde",
]

TROLL_PHRASES = [
    "@usuario fue hackeado por el FBI.",
    "@usuario intentó prender la PC sin conectar el cable.",
    "@usuario se cayó del Wi-Fi.",
    "@usuario olvidó guardar la partida y perdió todo.",
    "@usuario intentó abrir un .exe en el microondas.",
]

FAKEBAN_REASON = "🚨 {mention} fue baneado por respirar aire sin permiso."


def choose_one(options: Iterable[str]) -> str:
    values = list(options)
    return random.choice(values)


def roll_die(sides: int) -> int:
    if sides < 1:
        raise ValueError("El dado debe tener al menos 1 cara")
    return random.randint(1, sides)
