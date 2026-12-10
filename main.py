import yaml
from dotenv import load_dotenv
from flask import Flask
from api.routes import create_chat_blueprint
from cache.ttl_cache import TTLCache
from llm.client import LLMClient
from services.chat_service import ChatService

load_dotenv()

def create_app() -> Flask:
    with open("config/settings.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    llm_cfg = cfg["llm"]
    cache_cfg = cfg["cache"]
    app_cfg = cfg["app"]

    llm_client = LLMClient(
        model=llm_cfg["model"],
        temperature=llm_cfg["temperature"],
        timeout=llm_cfg["timeout_seconds"],
        max_retries=llm_cfg["max_retries"],
        base_delay=llm_cfg["base_delay_seconds"],
    )
    cache = TTLCache(ttl_seconds=cache_cfg["ttl_seconds"])
    chat_service = ChatService(
        llm_client=llm_client,
        cache=cache,
        system_prompt=llm_cfg["system_prompt"],
        fallback_message=llm_cfg["fallback_message"],
    )

    app = Flask(__name__)
    app.register_blueprint(create_chat_blueprint(chat_service, max_length=app_cfg["max_message_length"]))
    return app

if __name__ == "__main__":
    with open("config/settings.yaml", "r", encoding="utf-8") as f:
        app_cfg = yaml.safe_load(f)["app"]

    application = create_app()
    application.run(host=app_cfg["host"], port=app_cfg["port"], debug=False)
