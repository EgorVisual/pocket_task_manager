class DomainError(Exception):
    pass


class TaskNotFoundError(DomainError):
    pass


class InvalidTitleError(DomainError):
    pass


class InvalidIdeaTextError(DomainError):
    pass


class EmailAlreadyExistsError(DomainError):
    pass


class InvalidCredentialsError(DomainError):
    pass


class ProjectNotFoundError(DomainError):
    pass


class InvalidProjectNameError(DomainError):
    pass


class DuplicateProjectNameError(DomainError):
    pass


class InvalidBoardConfigError(DomainError):
    pass


class InvalidTelegramBindCodeError(DomainError):
    pass


class TelegramBindRateLimitError(DomainError):
    pass


class TelegramBindConflictError(DomainError):
    pass
