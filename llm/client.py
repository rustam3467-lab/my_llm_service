import os
import time
import requests
from utils_logger import setup_logger

logger = setup_logger()

class LLMServiceUnavailable(Exception):
    pass

class LLMClient:
    def __init__(self, model: str, temperature: float, timeout: int, max_retries: int, base_delay: float):
        self.api_key = os.getenv("LLM_API_KEY", "")
        self.base_url = os.getenv("LLM_BASE_URL", "https://yandex.net")
        self.model = os.getenv("LLM_MODEL", model)
        self.temperature = temperature
        self.timeout = timeout
        self.max_retries = max_retries
        self.base_delay = base_delay

    def generate(self, messages: list[dict[str, str]]) -> str:
        if not self.api_key:
            logger.error("Отсутствует LLM_API_KEY", extra={"stage": "llm_call"})
            raise LLMServiceUnavailable("API ключ не настроен")

        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                start = time.perf_counter()
                resp = requests.post(self.base_url, headers=headers, json=payload, timeout=self.timeout)
                elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

                if resp.status_code >= 500 or resp.status_code == 429:
                    raise requests.HTTPError(f"HTTP {resp.status_code}", response=resp)

                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"]

                logger.info(
                    "Успешный ответ от LLM",
                    extra={"stage": "llm_call", "extra_data": {"attempt": attempt, "latency_ms": elapsed_ms}},
                )
                return content

            except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as exc:
                last_error = exc
                logger.warning(
                    f"Сбой вызова LLM (попытка {attempt}/{self.max_retries}): {exc}",
                    extra={"stage": "llm_retry"},
                )
                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** (attempt - 1))
                    time.sleep(delay)
            except (KeyError, IndexError, ValueError, TypeError) as exc:
                logger.error(f"Ошибка парсинга ответа модели: {exc}", extra={"stage": "llm_parse"})
                raise LLMServiceUnavailable("Некорректный формат ответа от модели") from exc

        logger.error(f"Все попытки вызова LLM исчерпаны: {last_error}", extra={"stage": "llm_fallback"})
        raise LLMServiceUnavailable("Сервис временно недоступен")
