"""领域与协议错误类型。"""


class AppError(Exception):
    """Business or protocol error mapped to the HTTP envelope.

    Handlers register this base class once; subclasses need no extra handler.
    """

    def __init__(
        self,
        status: int,
        code: int,
        message: str,
    ) -> None:
        """Bind HTTP status, envelope code, and client-facing message.

        :param status: HTTP status written on the response.
        :param code: Envelope business code.
        :param message: Short client-facing sentence.
        """
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


class UnauthorizedError(AppError):
    """Authentication is missing or invalid. Default code 40100."""

    def __init__(
        self,
        message: str = 'unauthorized',
        *,
        code: int = 40100,
    ) -> None:
        super().__init__(
            status=401,
            code=code,
            message=message,
        )


class ForbiddenError(AppError):
    """Authenticated user is not allowed to perform the action. Default code 40300."""

    def __init__(
        self,
        message: str = 'forbidden',
        *,
        code: int = 40300,
    ) -> None:
        super().__init__(
            status=403,
            code=code,
            message=message,
        )


class NotFoundError(AppError):
    """Resource does not exist. Default code 40400; modules pass 40401–40499."""

    def __init__(
        self,
        message: str = 'not found',
        *,
        code: int = 40400,
    ) -> None:
        super().__init__(
            status=404,
            code=code,
            message=message,
        )


class BadRequestError(AppError):
    """Input failed domain validation that Pydantic cannot express. Default code 40000."""

    def __init__(
        self,
        message: str = 'bad request',
        *,
        code: int = 40000,
    ) -> None:
        super().__init__(
            status=400,
            code=code,
            message=message,
        )


class ConflictError(AppError):
    """State conflict such as a duplicate resource. Default code 40900."""

    def __init__(
        self,
        message: str = 'conflict',
        *,
        code: int = 40900,
    ) -> None:
        super().__init__(
            status=409,
            code=code,
            message=message,
        )
