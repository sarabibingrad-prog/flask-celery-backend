class AppError(Exception):
    status_code = 500
    message = "Application error"

    def __init__(self, message: str | None = None):
        self.message = message or self.message
        super().__init__(self.message)


class ProjectError(AppError):
    status_code = 400
    message = "Project error"


class ProjectAlreadyExists(ProjectError):
    status_code = 409
    message = "Project already exists"


class ProjectNotExist(ProjectError):
    status_code = 404
    message = "Project doesn't exist"


class ProjectNotEmpty(ProjectError):
    status_code = 409
    message = "Project isn't empty"


class QueryError(AppError):
    status_code = 400
    message = "Query error"


class QueryAlreadyExists(QueryError):
    status_code = 409
    message = "Query with this name already exists"


class QueryNotExist(QueryError):
    status_code = 404
    message = "Query doesn't exist"

class WrongJsonFormat(AppError):
    status_code = 400
    message = "Wrong json format"


class IfaasServiceError(AppError):
    status_code = 502
    message = "Service error"

class IfaasBadRequestError(AppError):
    status_code = 500
    message = "Bad request"

class TransactionError(AppError):
    status_code = 500
    message = "Transaction not found"

class IfError(AppError):
    status_code = 500
    message = "If not found"

class IfFailed(AppError):
    status_code = 400
    message = "If failed"

class StillPending(AppError):
    status_code = 409
    message = "Query still pending, try again later"