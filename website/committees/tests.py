import datetime

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from committees.models import Committee, CommitteeMembership


class CommitteeRightsTest(TestCase):
    def setUp(self):
        self.webmasters = Committee.objects.create(
            name_en="Webmasters", name_nl="Webmasters", email="web@example.com"
        )
        self.staff_committee = Committee.objects.create(
            name_en="Board", name_nl="Bestuur", email="b@example.com", is_staff=True
        )

    def test_membership_adds_to_group(self):
        user = User.objects.create_user("a")
        CommitteeMembership.objects.create(user=user, committee=self.webmasters)
        self.assertIn(user, self.webmasters.perm_group.user_set.all())

    def test_editing_one_membership_keeps_others_in_group(self):
        manual = User.objects.create_user("manual")
        self.webmasters.perm_group.user_set.add(manual)
        user = User.objects.create_user("a")
        membership = CommitteeMembership.objects.create(
            user=user, committee=self.webmasters
        )
        membership.chair = True
        membership.save()
        self.assertIn(manual, self.webmasters.perm_group.user_set.all())

    def test_superuser_keeps_staff(self):
        admin = User.objects.create_superuser("admin", "admin@example.com", "pw")
        CommitteeMembership.objects.create(user=admin, committee=self.webmasters)
        admin.refresh_from_db()
        self.assertTrue(admin.is_staff)

    def test_staff_committee_grants_and_revokes_staff(self):
        user = User.objects.create_user("a")
        membership = CommitteeMembership.objects.create(
            user=user, committee=self.staff_committee, since=datetime.date(2020, 1, 1)
        )
        user.refresh_from_db()
        self.assertTrue(user.is_staff)

        membership.until = datetime.date(2021, 1, 1)
        membership.save()
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertNotIn(user, self.staff_committee.perm_group.user_set.all())
        self.assertTrue(membership.rights_changes)

    def test_until_in_future_is_allowed(self):
        user = User.objects.create_user("a")
        membership = CommitteeMembership(
            user=user,
            committee=self.staff_committee,
            since=datetime.date(2020, 1, 1),
            until=datetime.date.today() + datetime.timedelta(days=30),
        )
        membership.clean()
        membership.save()
        # Still a member, so the rights stay until that date
        user.refresh_from_db()
        self.assertTrue(user.is_staff)
        self.assertIn(user, self.staff_committee.perm_group.user_set.all())

    def test_until_before_since_is_rejected(self):
        membership = CommitteeMembership(
            user=User.objects.create_user("a"),
            committee=self.webmasters,
            since=datetime.date(2021, 1, 1),
            until=datetime.date(2020, 1, 1),
        )
        with self.assertRaises(ValidationError):
            membership.clean()

    def end_membership_in_the_past(self, membership):
        # As if the end date was in the future when it was saved
        CommitteeMembership.objects.filter(pk=membership.pk).update(
            until=datetime.date.today() - datetime.timedelta(days=1)
        )

    def test_ended_membership_loses_rights(self):
        from committees.models import sync_ended_memberships

        user = User.objects.create_user("a")
        membership = CommitteeMembership.objects.create(
            user=user, committee=self.staff_committee, since=datetime.date(2020, 1, 1)
        )
        self.end_membership_in_the_past(membership)
        user.refresh_from_db()
        self.assertTrue(sync_ended_memberships(user))
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertNotIn(user, self.staff_committee.perm_group.user_set.all())
        # Nothing to do the second time
        self.assertEqual(sync_ended_memberships(user), [])

    def test_ended_membership_keeps_other_rights(self):
        from committees.models import sync_ended_memberships

        user = User.objects.create_user("a")
        old = CommitteeMembership.objects.create(
            user=user, committee=self.staff_committee, since=datetime.date(2020, 1, 1)
        )
        # A new membership of the same committee
        CommitteeMembership.objects.create(
            user=user, committee=self.staff_committee, since=datetime.date.today()
        )
        CommitteeMembership.objects.filter(pk=old.pk).update(
            since=datetime.date(2020, 1, 1), until=datetime.date(2021, 1, 1)
        )
        user.refresh_from_db()
        self.assertEqual(sync_ended_memberships(user), [])
        user.refresh_from_db()
        self.assertTrue(user.is_staff)

    def test_middleware_removes_rights_once_a_day(self):
        user = User.objects.create_user("a", password="pw")
        membership = CommitteeMembership.objects.create(
            user=user, committee=self.webmasters, since=datetime.date(2020, 1, 1)
        )
        self.client.force_login(user)
        self.client.get(reverse("admin:login"))
        self.end_membership_in_the_past(membership)
        # Already checked today
        self.client.get(reverse("admin:login"))
        self.assertIn(user, self.webmasters.perm_group.user_set.all())
        # The next day
        session = self.client.session
        session["committee_rights_checked"] = "2000-01-01"
        session.save()
        self.client.get(reverse("admin:login"))
        self.assertNotIn(user, self.webmasters.perm_group.user_set.all())
