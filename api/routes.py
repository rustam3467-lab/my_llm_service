from flask import Blueprint, jsonify, request
from utils_logger import setup_logger

logger = setup_logger()

def create_chat_blueprint(chat_service, max_length: int) -> Blueprint:
    bp = Blueprint("chat", __name__)

    @bp.route("/chat", methods=["POST"])
    def chat():
        data = request.get_json(silent=True)
        logger.info("Входящий запрос на /chat", extra={"stage": "api_in", "extra_data": {"body": data}})

        if not data or "message" not in data or not isinstance(data["message"], str):
            logger.warning("Ошибка валидации: отсутствует строковое поле message", extra={"stage": "validation"})
            return jsonify({"error": "Поле 'message' обязательно и должно быть строкой."}), 400

        message = data["message"].strip()
        if not message:
            logger.warning("Ошибка валидации: пустой message", extra={"stage": "validation"})
            return jsonify({"error": "Поле 'message' не может быть пустым."}), 400

        if len(message) > max_length:
            logger.warning(f"Ошибка валидации: длина {len(message)} > {max_length}", extra={"stage": "validation"})
            return jsonify({"error": f"Длина сообщения не должна превышать {max_length} символов."}), 400

        response_body, status_code = chat_service.process_message(message)
        return jsonify(response_body), status_code

    return bp
