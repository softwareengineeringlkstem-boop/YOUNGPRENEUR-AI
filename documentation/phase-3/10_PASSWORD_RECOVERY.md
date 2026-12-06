# 10 Password Recovery

Forgot-password returns a generic response. Eligible accounts receive a 60-minute hashed reset token. Reset validates password policy, marks token used and revokes active sessions. Password change requires current password and an authenticated session.