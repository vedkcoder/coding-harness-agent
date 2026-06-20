class BaseLLMException(Exception):
    ### Base class for all LLM related exceptions

    def __init__(self, message: str, status_code: int = 510, payload: dict = None):
        self.prefix = "LLM Exception"
        self.message = f"{self.prefix} : {self.message}" if message else self.prefix
        super().__init__(self.message)


class InvalidProviderException(BaseLLMException):
    ### Raise when invalid provider is used

    def __init__(self, provider: str, message: str = "Provider is Invalid"):
        self.provider = provider
        class_message = f"{message} : {self.provider}"

        super().__init__(
            message=class_message, status_code=511, payload={provider: self.provider}
        )


class ProviderModelMismatchException(BaseLLMException):
    ### Raise when model is not in allowed models list for provider

    def __init__(
        self,
        model: str,
        provider: str,
        message: str = "Model is invalid for given provider",
    ):
        self.model = model
        self.provider = provider
        class_message = f"{message} : {self.provider} , {self.model}"

        super().__init__(
            message=class_message,
            status_code=512,
            payload={"provider": self.provider, "model": self.model},
        )
