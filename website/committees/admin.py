from django.contrib import admin, messages
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from committees.models import Committee, CommitteeMembership


class CommitteeMembershipInline(admin.TabularInline):
    model = CommitteeMembership
    can_delete = False


@admin.register(Committee)
class CommitteeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "active_member_count",
        "active",
        "is_staff",
        "show_in_achievements",
    )
    list_filter = ("active", "is_staff", "image")

    inlines = (CommitteeMembershipInline,)
    fields = (
        ("name_en", "name_nl"),
        "image",
        "email",
        ("show_members", "active"),
        ("is_staff", "show_in_achievements"),
        "perm_group",
    )

    def formfield_for_dbfield(self, db_field, *args, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, *args, **kwargs)

        if db_field.attname == "perm_group_id":
            formfield.widget.can_delete_related = False
            formfield.widget.can_add_related = False

        return formfield

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)
        # All added and changed memberships, changed_objects also lists the
        # names of the changed fields, which are not needed here
        saved = list(formset.new_objects) + [
            obj for obj, _changed_fields in formset.changed_objects
        ]
        for instance in saved:
            for change_message in getattr(instance, "rights_changes", []):
                messages.warning(request, change_message)

    @admin.display(description=_("Active members"))
    def active_member_count(self, obj: Committee):
        return obj.committeemembership_set.exclude(until__lte=timezone.now()).count()
