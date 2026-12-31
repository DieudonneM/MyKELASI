from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from openpyxl import Workbook

from profiles.models import Level, Subject, TeacherProfile, TeachingMode


@pytest.mark.django_db
def test_load_teachers_excel_is_idempotent(tmp_path):
    subject = Subject.objects.first()
    level = Level.objects.first()
    mode = TeachingMode.objects.first()

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(
        [
            "prenom",
            "nom",
            "ville",
            "zone",
            "matiere",
            "niveau",
            "mode",
            "tarif_cdf",
            "experience",
            "langues",
            "latitude",
            "longitude",
            "email",
        ]
    )
    worksheet.append(
        [
            "Test",
            "Enseignant",
            "Kinshasa",
            "Gombe",
            subject.name,
            level.name,
            mode.name,
            25000,
            8,
            "Français",
            -4.3276,
            15.3136,
            "test.enseignant@mykelasi.cd",
        ]
    )
    file_path = tmp_path / "enseignants.xlsx"
    workbook.save(file_path)

    call_command("load_teachers_excel", file=str(file_path))
    call_command("load_teachers_excel", file=str(file_path))

    user = get_user_model().objects.get(email="test.enseignant@mykelasi.cd")
    profile = TeacherProfile.objects.get(user=user)
    assert user.has_usable_password() is False
    assert profile.hourly_rate == Decimal("25000.00")
    assert profile.subjects.get() == subject
    assert profile.levels.get() == level
    assert profile.teaching_modes.get() == mode
    assert profile.service_areas.filter(name__in=["Kinshasa", "Gombe"]).count() == 2
