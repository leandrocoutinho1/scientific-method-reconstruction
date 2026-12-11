"""Cliente do Gemini (biblioteca oficial google-genai)."""

import time


class GeminiError(RuntimeError):
    """kind: "daily_quota", "minute_quota", "transient" ou "fatal"."""

    def __init__(self, message: str, kind: str):
        super().__init__(message)
        self.kind = kind


def classify_api_error(code: int | None, text: str) -> str:
    if code == 429:
        return "daily_quota" if "PerDay" in text or "per day" in text.lower() else "minute_quota"
    if code is not None and (code >= 500 or code == 408):
        return "transient"
    return "fatal"


class GeminiClient:
    def __init__(self, api_key: str, timeout_s: int = 300, client=None):
        if client is None:
            from google import genai
            from google.genai import types

            client = genai.Client(
                api_key=api_key, http_options=types.HttpOptions(timeout=timeout_s * 1000)
            )
        self.client = client

    def generate_json(
        self,
        model: str,
        system: str,
        user: str,
        schema: dict,
        temperature: float,
        seed: int,
        max_output_tokens: int,
        thinking_level: str | None = None,
    ) -> dict:
        from google.genai import errors, types

        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            seed=seed,
            max_output_tokens=max_output_tokens,
            response_mime_type="application/json",
            response_json_schema=schema,
            thinking_config=(
                types.ThinkingConfig(thinking_level=thinking_level) if thinking_level else None
            ),
        )
        started = time.perf_counter()
        try:
            response = self.client.models.generate_content(
                model=model, contents=user, config=config
            )
        except errors.APIError as exc:
            kind = classify_api_error(exc.code, str(exc))
            raise GeminiError(f"HTTP {exc.code}: {exc}", kind) from exc
        except Exception as exc:  # falhas de rede da biblioteca HTTP
            raise GeminiError(f"{type(exc).__name__}: {exc}", "transient") from exc

        usage = response.usage_metadata
        candidate = (response.candidates or [None])[0]
        return {
            "text": response.text or "",
            "finish_reason": str(getattr(candidate, "finish_reason", "") or ""),
            "model_version": getattr(response, "model_version", None),
            "input_tokens": getattr(usage, "prompt_token_count", None),
            "output_tokens": getattr(usage, "candidates_token_count", None),
            "thinking_tokens": getattr(usage, "thoughts_token_count", None),
            "total_tokens": getattr(usage, "total_token_count", None),
            "wall_time_s": round(time.perf_counter() - started, 3),
        }
