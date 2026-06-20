import logging
from harness.core.exceptions.llm_exceptions import BaseLLMException


class GlobalExceptionHandler:
    ### Global excpetion handler class

    def __init__(self, logger: logging.Logge):
        self.logger = logger
        self._handlers = {BaseLLMException: self._handle_llm_exceptions}

    def __call__(self, e: Exception) -> dict:
        ### Class caller dunder method

        handler = self._handlers.get(type(e))

        if handler:
            return handler(e)

        return self._unhandled_excpetion(e)

    def _handle_llm_exceptions(self, e: Exception):
        return {
            "type": type(e),
            "message": e.message,
            "status code": e.status_code,
            "payload": e.payload,
        }

    def _unhandled_exception(self, e: Exception):
        return {"type": type(e), "message": str(e), "status code": 500, "payload": {}}
