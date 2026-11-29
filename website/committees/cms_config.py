from cms.app_base import CMSAppConfig

from committees.models import Committee
from committees.views import committee_detail_endpoint_view


class CommitteeConfig(CMSAppConfig):
    """Lets django CMS edit the description of a committee on its own page.

    Since django CMS 4 placeholders outside of CMS pages (like the description
    of a committee) can only be edited in the CMS toolbar when the model is
    registered here, with the view that renders it. Without this the "Edit"
    button on a committee page shows nothing to edit.
    """

    cms_enabled = True
    cms_toolbar_enabled_models = [(Committee, committee_detail_endpoint_view)]
