import logging

from django.utils import timezone

from committees.models import sync_ended_memberships

logger = logging.getLogger(__name__)

SESSION_KEY = "committee_rights_checked"


class CommitteeRightsMiddleware:
    """Remove the rights of committee memberships that ended.

    Memberships can end in the future, without a scheduled job nothing would
    remove the rights on that date. Instead the memberships of a logged in
    user are checked on their first request of the day.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            today = timezone.now().date().isoformat()
            if request.session.get(SESSION_KEY) != today:
                for change in sync_ended_memberships(user):
                    logger.info("Committee membership ended: %s", change)
                request.session[SESSION_KEY] = today
        return self.get_response(request)
