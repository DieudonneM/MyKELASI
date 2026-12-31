import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse

from accounts.tokens import make_email_verification_token
from profiles.models import LearnerProfile, TeacherProfile


@pytest.mark.django_db
def test_api_registration_verification_login_and_logout(api_client):
    register_response = api_client.post(
        reverse("accounts-api:register"),
        {
            "email": "api-user@example.com",
            "first_name": "David",
            "last_name": "Kanku",
            "account_type": "LEARNER",
            "password": "Strong-password-2026",
            "password_confirm": "Strong-password-2026",
        },
        format="json",
    )

    assert register_response.status_code == 201
    assert "password" not in register_response.data
    user = get_user_model().objects.get(email="api-user@example.com")
    assert register_response.data["id"] == user.id
    assert register_response.data["email_verified"] is False
    assert len(mail.outbox) == 1

    login_before_verification = api_client.post(
        reverse("accounts-api:login"),
        {"email": user.email, "password": "Strong-password-2026"},
        format="json",
    )
    assert login_before_verification.status_code == 200
    assert login_before_verification.data["access"]

    verify_response = api_client.post(
        reverse("accounts-api:verify-email"),
        {"token": make_email_verification_token(user)},
        format="json",
    )
    assert verify_response.status_code == 200

    login_response = api_client.post(
        reverse("accounts-api:login"),
        {"email": user.email, "password": "Strong-password-2026"},
        format="json",
    )
    assert login_response.status_code == 200
    access = login_response.data["access"]
    refresh = login_response.data["refresh"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me_response = api_client.get(reverse("accounts-api:me"))
    assert me_response.status_code == 200
    assert me_response.data["email"] == user.email

    logout_response = api_client.post(
        reverse("accounts-api:logout"),
        {"refresh": refresh},
        format="json",
    )
    assert logout_response.status_code == 204

    api_client.credentials()
    refresh_response = api_client.post(
        reverse("accounts-api:refresh"),
        {"refresh": refresh},
        format="json",
    )
    assert refresh_response.status_code == 401


@pytest.mark.django_db
def test_api_me_requires_authentication(api_client):
    response = api_client.get(reverse("accounts-api:me"))

    assert response.status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("account_type", "profile_model"),
    (
        ("LEARNER", LearnerProfile),
        ("TEACHER", TeacherProfile),
    ),
)
def test_api_registration_returns_mobile_contract_and_creates_profile(
    api_client, account_type, profile_model
):
    response = api_client.post(
        reverse("accounts-api:register"),
        {
            "email": f"{account_type.lower()}-mobile@example.com",
            "first_name": "Aline",
            "last_name": "Mukendi",
            "account_type": account_type,
            "password": "Strong-password-2026",
            "password_confirm": "Strong-password-2026",
        },
        format="json",
    )

    assert response.status_code == 201
    user = get_user_model().objects.get(email=f"{account_type.lower()}-mobile@example.com")
    assert response.data["id"] == user.id
    assert response.data["email"] == user.email
    assert response.data["account_type"] == account_type
    assert response.data["email_verified"] is False
    assert profile_model.objects.filter(user=user).exists()


@pytest.fixture
def api_client():
    from rest_framework.test import APIClient

    return APIClient()
