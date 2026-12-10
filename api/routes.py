from flask import Blueprint, jsonify, render_template_string, request
from utils_logger import setup_logger

logger = setup_logger()

HTML_PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>YandexGPT Assistant — my_llm_service</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #f4f6f9;
            color: #1e293b;
            display: flex;
            justify-content: center;
            padding: 48px 16px;
        }
        .card {
            width: 100%;
            max-width: 720px;
            background: #ffffff;
            border-radius: 16px;
            box-shadow: 0 10px 30px rgba(15, 23, 42, 0.07);
            padding: 32px;
            border: 1px solid #e2e8f0;
        }
        .header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 8px;
        }
        h1 { font-size: 22px; font-weight: 700; color: #0f172a; }
        .model-tag {
            font-size: 12px;
            font-weight: 600;
            background: #eff6ff;
            color: #2563eb;
            padding: 4px 10px;
            border-radius: 999px;
            border: 1px solid #bfdbfe;
        }
        .subtitle { color: #64748b; font-size: 14px; margin-bottom: 24px; }
        .presets { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
        .preset-btn {
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            color: #334155;
            font-size: 12px;
            padding: 6px 12px;
            border-radius: 8px;
            cursor: pointer;
        }
        .preset-btn:hover { background: #e2e8f0; }
        textarea {
            width: 100%;
            height: 120px;
            background: #ffffff;
            color: #0f172a;
            border: 1.5px solid #cbd5e1;
            border-radius: 12px;
            padding: 14px;
            font-size: 15px;
            line-height: 1.5;
            resize: vertical;
            outline: none;
        }
        textarea:focus { border-color: #2563eb; }
        .meta-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin: 8px 0 16px;
            font-size: 12px;
            color: #64748b;
        }
        .actions { display: flex; gap: 10px; }
        .send-btn {
            flex: 1;
            padding: 13px 20px;
            background: #2563eb;
            color: #ffffff;
            border: none;
            border-radius: 10px;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
        }
        .send-btn:hover { background: #1d4ed8; }
        .clear-btn {
            padding: 13px 18px;
            background: #f1f5f9;
            color: #475569;
            border: 1px solid #cbd5e1;
            border-radius: 10px;
            font-size: 14px;
            cursor: pointer;
        }
        .output-section { margin-top: 26px; padding-top: 22px; border-top: 1px solid #e2e8f0; }
        .output-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
        .output-title { font-size: 13px; font-weight: 600; color: #475569; text-transform: uppercase; }
        .status-badge { font-size: 12px; font-weight: 600; padding: 4px 10px; border-radius: 6px; background: #e2e8f0; color: #334155; }
        .status-ok { background: #dbeafe; color: #1d4ed8; }
        .status-cache { background: #dcfce7; color: #15803d; }
        .status-err { background: #fee2e2; color: #b91c1c; }
        .result-box {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 16px;
            min-height: 100px;
            font-size: 15px;
            line-height: 1.6;
            white-space: pre-wrap;
        }
        .placeholder { color: #94a3b8; font-style: italic; }
    </style>
</head>
<body>
    <div class="card">
        <div class="header">
            <h1>ИИ-ассистент разработчика</h1>
            <span class="model-tag">YandexGPT Lite · REST API</span>
        </div>
        <p class="subtitle">Отправьте запрос в сервис: поддерживается валидация длины, TTL-кеширование, ретраи и fallback.</p>
        <div class="presets">
            <button class="preset-btn" onclick="setPreset('Объясни в двух предложениях, что такое Docker')">Пример 1: Docker</button>
            <button class="preset-btn" onclick="setPreset('Зачем нужен CI/CD пайплайн?')">Пример 2: CI/CD</button>
            <button class="preset-btn" onclick="setPreset('')">Тест 400: Пустой запрос</button>
        </div>
        <textarea id="msg" placeholder="Введите ваш вопрос..." oninput="updateCounter()"></textarea>
        <div class="meta-row">
            <span>Ctrl + Enter — быстрая отправка</span>
            <span id="counter">0 / {{ max_length }} символов</span>
        </div>
        <div class="actions">
            <button class="send-btn" onclick="sendMessage()">Отправить запрос</button>
            <button class="clear-btn" onclick="clearForm()">Очистить</button>
        </div>
        <div class="output-section">
            <div class="output-header">
                <span class="output-title">Ответ сервиса</span>
                <span class="status-badge" id="badge">Ожидание запроса</span>
            </div>
            <div class="result-box" id="result"><span class="placeholder">Здесь появится ответ модели или сообщение об ошибке...</span></div>
        </div>
    </div>
    <script>
        const maxLen = {{ max_length }};
        const msgEl = document.getElementById("msg");
        const counterEl = document.getElementById("counter");
        const resEl = document.getElementById("result");
        const badgeEl = document.getElementById("badge");
        function updateCounter() {
            const len = msgEl.value.length;
            counterEl.textContent = `${len} / ${maxLen} символов`;
            counterEl.style.color = len > maxLen ? "#dc2626" : "#64748b";
        }
        function setPreset(text) { msgEl.value = text; updateCounter(); }
        function clearForm() {
            msgEl.value = ""; updateCounter();
            resEl.innerHTML = '<span class="placeholder">Здесь появится ответ модели или сообщение об ошибке...</span>';
            badgeEl.className = "status-badge"; badgeEl.textContent = "Ожидание запроса";
        }
        msgEl.addEventListener("keydown", (e) => { if (e.ctrlKey && e.key === "Enter") sendMessage(); });
        async function sendMessage() {
            const start = performance.now();
            badgeEl.className = "status-badge"; badgeEl.textContent = "Выполнение...";
            resEl.textContent = "Обработка запроса...";
            try {
                const response = await fetch("/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ message: msgEl.value })
                });
                const data = await response.json();
                const ms = Math.round(performance.now() - start);
                if (!response.ok) {
                    badgeEl.className = "status-badge status-err";
                    badgeEl.textContent = `HTTP ${response.status} · ${ms} мс`;
                    resEl.textContent = data.reply || data.error || "Ошибка обработки запроса";
                    return;
                }
                badgeEl.className = data.cached ? "status-badge status-cache" : "status-badge status-ok";
                badgeEl.textContent = data.cached ? `200 OK · Cache HIT (${ms} мс)` : `200 OK · YandexGPT (${ms} мс)`;
                resEl.textContent = data.reply;
            } catch (err) {
                badgeEl.className = "status-badge status-err";
                badgeEl.textContent = "Ошибка соединения";
                resEl.textContent = "Не удалось связаться с локальным сервером Flask.";
            }
        }
    </script>
</body>
</html>"""

def create_chat_blueprint(chat_service, max_length: int) -> Blueprint:
    bp = Blueprint("chat", __name__)

    @bp.route("/", methods=["GET"])
    def index():
        return render_template_string(HTML_PAGE, max_length=max_length)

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
