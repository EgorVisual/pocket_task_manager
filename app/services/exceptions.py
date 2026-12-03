class DomainError(Exception):
    pass


class TaskNotFoundError(DomainError):
    pass


class InvalidTitleError(DomainError):
    pass


class EmailAlreadyExistsError(DomainError):
    pass


class InvalidCredentialsError(DomainError):
    pass
