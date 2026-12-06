# 03 Identity and Account Lifecycle

States: `pending_verification`, `active`, `pending_guardian_approval`, `restricted`, `suspended`, `locked`, `deletion_pending`, `deleted`. Registration creates pending verification; successful verification activates adult/eligible accounts or leaves guardian-required states pending. Suspension/deletion are server workflows and cannot be changed by profile PATCH requests.

An account deletion request has pending/cancelled/completed states and no direct immediate deletion behavior.