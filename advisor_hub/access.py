"""Trusted identities and explicit portal permissions."""
from dataclasses import dataclass
from enum import Enum


class Permission(str, Enum):
    STUDENT_DASHBOARD = "view_own_dashboard"
    INFORMATION = "use_information_assistant"
    STUDENT_AUDIT = "view_own_degree_audit"
    STUDENT_SCHEDULE = "view_own_schedule"
    STUDENT_ELECTIVES = "view_own_recommendations"
    STUDENT_REQUESTS = "view_own_requests"
    SUBMIT_REQUEST = "submit_own_request"
    STUDENT_APPOINTMENTS = "view_own_appointments"
    REQUEST_APPOINTMENT = "request_appointment"
    ADVISOR_DASHBOARD = "view_advisor_dashboard"
    STUDENT_LOOKUP = "view_authorized_students"
    ADVISOR_AUDIT = "view_authorized_student_audit"
    ADVISOR_SCHEDULE = "view_authorized_student_schedule"
    ADVISOR_ELECTIVES = "view_authorized_student_recommendations"
    ADVISOR_QUEUE = "view_advisor_queue"
    MANAGE_REQUESTS = "manage_student_requests"
    ADVISOR_APPOINTMENTS = "view_authorized_appointments"
    MANAGE_APPOINTMENTS = "manage_appointments"
    DEMO_FIXTURES = "manage_demo_fixtures"


P = Permission
ROLE_PERMISSIONS = {
    "student": frozenset({
        P.STUDENT_DASHBOARD, P.INFORMATION, P.STUDENT_AUDIT, P.STUDENT_SCHEDULE,
        P.STUDENT_ELECTIVES, P.STUDENT_REQUESTS, P.SUBMIT_REQUEST,
        P.STUDENT_APPOINTMENTS, P.REQUEST_APPOINTMENT,
    }),
    "advisor": frozenset({
        P.ADVISOR_DASHBOARD, P.STUDENT_LOOKUP, P.ADVISOR_AUDIT, P.ADVISOR_SCHEDULE,
        P.ADVISOR_ELECTIVES, P.ADVISOR_QUEUE, P.MANAGE_REQUESTS,
        P.ADVISOR_APPOINTMENTS, P.MANAGE_APPOINTMENTS, P.DEMO_FIXTURES,
    }),
}


class AccessDenied(Exception):
    """The current session lacks access to this operation or record."""


@dataclass(frozen=True)
class Identity:
    user_id: int
    username: str
    role: str
    student_id: str | None


def require(identity: Identity | None, permission: Permission) -> Identity:
    if (not isinstance(identity, Identity) or not isinstance(permission, Permission)
            or permission not in ROLE_PERMISSIONS.get(identity.role, ())):
        raise AccessDenied("You do not have permission to access this page or record.")
    return identity
