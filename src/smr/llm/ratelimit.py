"""Controle dos limites de uso de uma API: por minuto (requisições e tokens) e por dia."""

import time
from collections import deque
from datetime import datetime
from datetime import time as dtime
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles")


class RateLimiter:
    """Janela deslizante de 60 s para requisições (rpm) e tokens (tpm)."""

    def __init__(self, rpm: int, tpm: int, clock=time.monotonic, sleep=time.sleep):
        self.rpm, self.tpm = rpm, tpm
        self.clock, self.sleep = clock, sleep
        self.events: deque[tuple[float, int]] = deque()

    def _prune(self, now: float) -> None:
        while self.events and now - self.events[0][0] >= 60:
            self.events.popleft()

    def wait_turn(self, estimated_tokens: int) -> float:
        """Espera até que uma requisição com `estimated_tokens` caiba nos limites."""
        waited = 0.0
        while True:
            now = self.clock()
            self._prune(now)
            used_tokens = sum(t for _, t in self.events)
            if len(self.events) < self.rpm and used_tokens + estimated_tokens <= self.tpm:
                self.events.append((now, estimated_tokens))
                return waited
            delay = max(0.5, 60 - (now - self.events[0][0]) + 0.5)
            self.sleep(delay)
            waited += delay

    def record_tokens(self, actual_tokens: int) -> None:
        """Substitui a estimativa da última requisição pelo total real de tokens."""
        if self.events and actual_tokens:
            moment, _ = self.events.pop()
            self.events.append((moment, actual_tokens))


def pacific_day_start(now: datetime | None = None) -> datetime:
    """Início do dia atual no horário do Pacífico (quando a cota diária reinicia)."""
    now = (now or datetime.now(PACIFIC)).astimezone(PACIFIC)
    return datetime.combine(now.date(), dtime(0), tzinfo=PACIFIC)
