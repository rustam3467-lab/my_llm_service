import time
from cache.ttl_cache import TTLCache
from llm.client import LLMClient, LLMServiceUnavailable
from llm.prompt_builder import build_messages, postprocess_response
from utils_logger import setup_logger

logger = setup_logger()

class ChatService:
    def __init__(self, llm_client: LLMClient, cache: TTLCache, system_prompt: str, fallback_message: str):
        self.llm_client = llm_client
        self.cache = cache
        self.system_prompt = system_prompt
        self.fallback_message = fallback_message

    def process_message(self, user_message: str) -> tuple[dict, int]:
        start_total = time.perf_counter()
        cache_key = self.cache.build_key(
            message=user_message.strip(),
            model=self.llm_client.model,
            temperature=self.llm_client.temperature,
            system_prompt=self.system_prompt,
        )

        cached_reply = self.cache.get(cache_key)
        if cached_reply is not None:
            logger.info("Cache HIT", extra={"stage": "cache", "extra_data": {"key": cache_key[:12]}})
            return {"reply": cached_reply, "cached": True, "fallback": False}, 200

        logger.info("Cache MISS", extra={"stage": "cache", "extra_data": {"key": cache_key[:12]}})

        messages = build_messages(self.system_prompt, user_message)
        logger.info("Сформирован промпт", extra={"stage": "prompt_builder", "extra_data": {"messages": messages}})

        try:
            raw_reply = self.llm_client.generate(messages)
            clean_reply = postprocess_response(raw_reply)
            self.cache.set(cache_key, clean_reply)

            elapsed = round((time.perf_counter() - start_total) * 1000, 2)
            logger.info(
                "Запрос успешно обработан",
                extra={"stage": "complete", "extra_data": {"total_ms": elapsed, "reply_len": len(clean_reply)}},
            )
            return {"reply": clean_reply, "cached": False, "fallback": False}, 200

        except (LLMServiceUnavailable, ValueError) as exc:
            elapsed = round((time.perf_counter() - start_total) * 1000, 2)
            logger.error(
                f"Возврат fallback-ответа из-за ошибки: {exc}",
                extra={"stage": "fallback", "extra_data": {"total_ms": elapsed}},
            )
            return {"reply": self.fallback_message, "cached": False, "fallback": True}, 503
