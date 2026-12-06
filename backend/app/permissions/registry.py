"""Initial platform role and permission registry."""

PLATFORM_ROLES = {
    "individual_user": "Standard authenticated user",
    "guardian": "Authorized guardian within scoped relationships",
    "platform_support": "Support personnel with narrow approved access",
    "platform_moderator": "Authorized platform moderation role",
    "platform_security_admin": "Security administration role",
    "platform_admin": "Platform administration role",
    "platform_super_admin": "Break-glass platform role",
}

PERMISSIONS = {
    "profile.read.self": "Read own profile",
    "profile.update.self": "Update own profile",
    "account.read.self": "Read own account",
    "account.security.manage": "Manage own security settings",
    "session.read.self": "Read own sessions",
    "session.revoke.self": "Revoke own sessions",
    "consent.read.self": "Read own consents",
    "consent.manage.self": "Manage own consents",
    "guardian.invite": "Invite a guardian relationship",
    "guardian.approve": "Approve an assigned guardian relationship",
    "guardian.relationship.read": "Read authorized guardian relationships",
    "platform.user.read": "Read platform users",
    "platform.user.manage": "Manage platform users",
    "platform.role.manage": "Assign platform roles",
    "platform.audit.read": "Read platform audit logs",
}


def has_permission(role_codes: set[str], permission: str) -> bool:
    if "platform_super_admin" in role_codes:
        return True
    return permission in {
        "profile.read.self", "profile.update.self", "account.read.self",
        "account.security.manage", "session.read.self", "session.revoke.self",
        "consent.read.self", "consent.manage.self",
    } and "individual_user" in role_codes
