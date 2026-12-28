from ipaddress import ip_address

from .models import AuditLog


def get_request_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    candidate = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    try:
        ip_address(candidate)
        return candidate
    except (TypeError, ValueError):
        return None


def write_audit(request, action, entity, entity_id="", detail=None):
    AuditLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        action=action,
        entity=entity,
        entity_id=str(entity_id),
        ip_address=get_request_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:255],
        detail=detail or {},
    )
