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


class PermissionDeniedException(AIBOSException):
    def __init__(self, message: str = "Insufficient role permissions for this operation"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            code="PERMISSION_DENIED",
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
            status_code=status.HTTP_428_PRECONDITION_REQUIRED,
            code="HUMAN_APPROVAL_REQUIRED",
            message=f"Action '{action_name}' is Tier 3 consequential and requires explicit human approval.",
            details={"ticket_id": ticket_id, "action_name": action_name},
        )


class ApprovalExpiredException(AIBOSException):
    def __init__(self, ticket_id: str):
        super().__init__(
            status_code=status.HTTP_410_GONE,
            code="APPROVAL_EXPIRED",
            message=f"Approval ticket '{ticket_id}' has expired and can no longer be executed.",
        )


class ProviderNotConfiguredException(AIBOSException):
    def __init__(self, provider: str, message: Optional[str] = None):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="PROVIDER_NOT_CONFIGURED",
            message=message or f"LLM provider '{provider}' is not configured. Provide its API key in environment variables.",
            details={"provider": provider},
        )


class PromptInjectionDetectedException(AIBOSException):
    def __init__(self, reasons: list[str]):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="PROMPT_INJECTION_DETECTED",
            message="Input blocked by prompt injection protection policy.",
            details={"reasons": reasons},
        )


class QuotaExceededException(AIBOSException):
    def __init__(self, resource: str, limit: int, current: int):
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="QUOTA_EXCEEDED",
            message=f"Tenant quota exceeded for '{resource}' ({current}/{limit}). Upgrade subscription tier to increase limits.",
            details={"resource": resource, "limit": limit, "current": current},
        )


class RateLimitExceededException(AIBOSException):
    def __init__(self, limit: int):
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMIT_EXCEEDED",
            message=f"Rate limit exceeded ({limit} requests/minute). Please retry shortly.",
        )
