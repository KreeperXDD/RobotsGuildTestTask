class AnalysisError(Exception):
    status_code = 502
    public_message = "Не удалось обработать встречу. Повторите запрос."


class ModelUnavailableError(AnalysisError):
    status_code = 503
    public_message = "Сервис анализа недоступен. Повторите запрос позднее."


class ModelConfigurationError(AnalysisError):
    status_code = 503
    public_message = "Сервис анализа не настроен. Обратитесь к администратору."


class ModelTimeoutError(AnalysisError):
    status_code = 504
    public_message = "Модель не успела ответить. Попробуйте ещё раз."


class ModelRateLimitError(AnalysisError):
    status_code = 503
    public_message = "Сервис временно перегружен или достиг лимита. Попробуйте позднее."


class InvalidModelOutputError(AnalysisError):
    public_message = (
        "Не удалось получить корректный результат анализа. "
        "Повторите запрос или уточните расшифровку."
    )
