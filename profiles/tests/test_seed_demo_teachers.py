import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from profiles.models import TeacherProfile


@pytest.mark.django_db
def test_seed_demo_teachers_is_idempotent_and_distributed():
    call_command("seed_demo_teachers", count=50)
    call_command("seed_demo_teachers", count=50)

    users = get_user_model().objects.filter(email__startswith="enseignant.demo.", is_active=True)
    profiles = TeacherProfile.objects.filter(user__in=users, is_public=True)

    assert users.count() == 50
    assert profiles.count() == 50
    for city in ("Kinshasa", "Lubumbashi", "Kolwezi", "Likasi", "Matadi"):
        assert profiles.filter(service_areas__name=city).count() == 10
    assert all(profile.subjects.count() == 1 for profile in profiles)
    assert all(profile.levels.count() == 1 for profile in profiles)
    assert all(profile.teaching_modes.count() == 1 for profile in profiles)
    assert all(profile.service_areas.count() >= 1 for profile in profiles)
