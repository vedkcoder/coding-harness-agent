class InvaliProviderException(Exception):
    ### Raise when invalid provider is used

    def __init__(self, provider: str, message: str = "Provider is Invalid"):
        self.provider = provider
        self.message = f"{message} : {self.provider}"

        super.__init__(self.message)


class ProviderModelMismatchException(Exception):
    ### Raise when model is not in allowed models list for provider

    def __init__(
        self,
        model: str,
        provider: str,
        message: str = "Model is invalid for given provider",
    ):
        self.model = model
        self.provider = provider
        self.message = f"{message} : {self.provider} , {self.model}"

        super.__init__(self.message)
