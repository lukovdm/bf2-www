from cms.app_base import CMSAppConfig
from events.models import Event
from events.views import event_detail_endpoint_view


class EventConfig(CMSAppConfig):
    """Lets django CMS edit the description of an event on its own page.

    Since django CMS 4 placeholders outside of CMS pages (like the description
    of a event) can only be edited in the CMS toolbar when the model is
    registered here, with the view that renders it. Without this the "Edit"
    button on an event page shows nothing to edit.
    """

    cms_enabled = True
    cms_toolbar_enabled_models = [(Event, event_detail_endpoint_view)]
