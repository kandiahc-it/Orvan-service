from fastapi import HTTPException, status

class TenantIsolationException(HTTPException):
    def __init__(self, detail: str = "Access denied: Strict tenant isolation violation."):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)

class UnauthorizedException(HTTPException):
    def __init__(self, detail: str = "Authentication credentials were missing or invalid."):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )

class ResourceNotFoundException(HTTPException):
    def __init__(self, resource: str = "Resource"):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"{resource} not found in current tenant scope."
        )
