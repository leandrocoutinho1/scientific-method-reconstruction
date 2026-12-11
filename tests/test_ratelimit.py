from datetime import datetime

from smr.llm.gemini import classify_api_error
from smr.llm.ratelimit import PACIFIC, RateLimiter, pacific_day_start


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def test_requests_per_minute_are_respected():
    clock = Clock()
    limiter = RateLimiter(rpm=5, tpm=10**9, clock=clock, sleep=clock.sleep)
    starts = []
    for _ in range(7):
        limiter.wait_turn(10)
        starts.append(clock.now)
    assert starts[:5] == [0.0] * 5
    assert starts[5] >= 60 and starts[6] >= 60
    # nunca mais de 5 requisições em qualquer janela de 60 s
    assert all(sum(1 for s in starts if t <= s < t + 60) <= 5 for t in starts)


def test_tokens_per_minute_are_respected():
    clock = Clock()
    limiter = RateLimiter(rpm=100, tpm=10_000, clock=clock, sleep=clock.sleep)
    limiter.wait_turn(6_000)
    limiter.wait_turn(6_000)
    assert clock.now >= 60


def test_real_token_count_replaces_estimate():
    clock = Clock()
    limiter = RateLimiter(rpm=100, tpm=10_000, clock=clock, sleep=clock.sleep)
    limiter.wait_turn(9_000)
    limiter.record_tokens(1_000)
    limiter.wait_turn(8_000)
    assert clock.now == 0


def test_pacific_day_start():
    moment = datetime(2026, 12, 11, 4, 30, tzinfo=PACIFIC)
    assert pacific_day_start(moment) == datetime(2026, 12, 11, 0, 0, tzinfo=PACIFIC)


def test_classify_api_errors():
    assert (
        classify_api_error(429, "Quota exceeded: GenerateRequestsPerDayPerProject") == "daily_quota"
    )
    assert classify_api_error(429, "Quota exceeded: GenerateRequestsPerMinute") == "minute_quota"
    assert classify_api_error(503, "unavailable") == "transient"
    assert classify_api_error(400, "API key not valid") == "fatal"
