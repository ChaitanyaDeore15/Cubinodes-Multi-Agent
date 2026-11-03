from typing import Any, Dict, Optional
from fastapi import HTTPException, status


class AIBOSException(HTTPException):
    def __init__(
        self,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        code: str = "INTERNAL_SERVER_ERROR",
        message: str = "An unexpected error occurred",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            status_code=status_code,
            detail={"code": code, "message": message, "details": details or {}},
        )


class EntityNotFoundException(AIBOSException):
    def __init__(self, entity_name: str, entity_id: Any):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ENTITY_NOT_FOUND",
            message=f"{entity_name} with identifier '{entity_id}' was not found.",
        )


class TenantAccessDeniedException(AIBOSException):
    def __init__(self, message: str = "Access to requested tenant is unauthorized"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            code="TENANT_ACCESS_DENIED",
            message=message,
        )


class InvalidCredentialsException(AIBOSException):
    def __init__(self, message: str = "Incorrect email or password"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message=message,
        )


class ConsequentialActionApprovalRequired(AIBOSException):
    def __init__(self, action_name: str, ticket_id: str):
        super().__init__(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,  # or 428 Precondition Required
            code="HUMAN_APPROVAL_REQUIRED",
            message=f"Action '{action_name}' is Tier 3 consequential and requires explicit human approval.",
            details={"ticket_id": ticket_id, "action_name": action_name},
        )
