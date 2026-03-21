
class PyTfiException(Exception):
    pass


class ClientException(PyTfiException):
    pass


class ServerException(PyTfiException):
    def __init__(self, message: str, status_code: int, response: str):
        self.status_code = status_code
        self.response = response
        super().__init__(message)


class DecodingException(PyTfiException):
    pass


class RedirectionException(ServerException):
    pass


class InternalException(PyTfiException):
    pass


class InputException(PyTfiException):
    pass
