class DomainError(Exception):
    pass


class TaskNotFoundError(DomainError):
    pass


class InvalidTitleError(DomainError):
    pass
