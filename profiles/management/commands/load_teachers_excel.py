from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from openpyxl import load_workbook

from accounts.models import User
from profiles.models import (
    Level,
    ServiceArea,
    Subject,
    TeacherProfile,
    TeachingMode,
)


class Command(BaseCommand):
    help = "Charge ou met à jour les enseignants depuis listes_enseignants.xlsx."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default="listes_enseignants.xlsx",
            help="Chemin du fichier Excel.",
        )
        parser.add_argument(
            "--password",
            default="",
            help="Mot de passe initial des nouveaux comptes. Vide = mot de passe non utilisable.",
        )
        parser.add_argument(
            "--private",
            action="store_true",
            help="Charge les profils comme privés.",
        )

    def handle(self, *args, **options):
        file_path = Path(options["file"])
        if not file_path.is_absolute():
            file_path = Path(__file__).resolve().parents[3] / file_path
        if not file_path.exists():
            raise CommandError(f"Fichier Excel introuvable: {file_path}")

        try:
            workbook = load_workbook(file_path, read_only=True, data_only=True)
        except Exception as exc:
            raise CommandError(f"Impossible de lire le fichier Excel: {exc}") from exc

        worksheet = workbook.active
        rows = worksheet.iter_rows(values_only=True)
        try:
            headers = [str(value).strip() if value is not None else "" for value in next(rows)]
        except StopIteration as exc:
            raise CommandError("Le fichier Excel est vide.") from exc

        required = {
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
        }
        normalized_headers = {header.lower(): index for index, header in enumerate(headers)}
        missing = sorted(required - normalized_headers.keys())
        if missing:
            raise CommandError(f"Colonnes obligatoires manquantes: {', '.join(missing)}")

        created_count = 0
        updated_count = 0

        with transaction.atomic():
            for row_number, values in enumerate(rows, start=2):
                if not any(value is not None and str(value).strip() for value in values):
                    continue

                def value(name):
                    index = normalized_headers[name]
                    return values[index] if index < len(values) else None

                email = str(value("email") or "").strip().lower()
                if not email:
                    raise CommandError(f"Ligne {row_number}: l'adresse email est obligatoire.")

                first_name = str(value("prenom") or "").strip()
                last_name = str(value("nom") or "").strip()
                city = str(value("ville") or "").strip()
                zone_name = str(value("zone") or "").strip()
                zone_name = zone_name or city
                if not first_name or not last_name or not city:
                    raise CommandError(
                        f"Ligne {row_number}: prénom, nom et ville sont obligatoires."
                    )

                subject_name = str(value("matiere") or "").strip()
                level_name = str(value("niveau") or "").strip()
                mode_name = str(value("mode") or "").strip()
                subject = Subject.objects.filter(name=subject_name, is_active=True).first()
                level = Level.objects.filter(name=level_name, is_active=True).first()
                mode = TeachingMode.objects.filter(name=mode_name, is_active=True).first()
                if not subject or not level or not mode:
                    raise CommandError(
                        f"Ligne {row_number}: matière, niveau ou mode d'enseignement inconnu."
                    )

                try:
                    hourly_rate = Decimal(str(value("tarif_cdf"))).quantize(Decimal("0.01"))
                    latitude = Decimal(str(value("latitude")))
                    longitude = Decimal(str(value("longitude")))
                    experience = int(value("experience"))
                except (InvalidOperation, TypeError, ValueError) as exc:
                    raise CommandError(
                        f"Ligne {row_number}: tarif, expérience ou coordonnées invalides."
                    ) from exc

                user, created = User.objects.get_or_create(
                    email=email,
                    defaults={
                        "account_type": User.AccountType.TEACHER,
                        "email_verified": True,
                        "first_name": first_name,
                        "last_name": last_name,
                        "is_active": True,
                    },
                )
                if created:
                    if options["password"]:
                        user.set_password(options["password"])
                    else:
                        user.set_unusable_password()
                    user.save(update_fields=("password",))
                    created_count += 1
                else:
                    changed = {
                        "account_type": User.AccountType.TEACHER,
                        "email_verified": True,
                        "first_name": first_name,
                        "last_name": last_name,
                        "is_active": True,
                    }
                    for field, field_value in changed.items():
                        setattr(user, field, field_value)
                    user.save(update_fields=tuple(changed))
                    updated_count += 1

                profile = TeacherProfile.objects.get(user=user)
                profile.headline = f"{subject_name} — accompagnement personnalisé"
                profile.bio = (
                    f"Enseignant(e) basé(e) à {city}, spécialisé(e) en {subject_name.lower()}. "
                    "Cours adaptés aux objectifs de chaque apprenant, avec une pédagogie "
                    "progressive et des exercices pratiques."
                )
                profile.years_experience = experience
                profile.hourly_rate = hourly_rate
                profile.languages = str(value("langues") or "").strip()
                profile.is_public = not options["private"]
                profile.latitude = latitude
                profile.longitude = longitude
                profile.save()
                profile.subjects.set([subject])
                profile.levels.set([level])
                profile.teaching_modes.set([mode])

                city_area, _ = ServiceArea.objects.get_or_create(
                    name=city,
                    defaults={
                        "slug": city.lower().replace(" ", "-").replace("'", "-"),
                        "latitude": latitude,
                        "longitude": longitude,
                    },
                )
                zone_area, _ = ServiceArea.objects.get_or_create(
                    name=zone_name,
                    defaults={
                        "slug": zone_name.lower().replace(" ", "-").replace("'", "-"),
                        "latitude": latitude,
                        "longitude": longitude,
                    },
                )
                profile.service_areas.set([city_area, zone_area])

        workbook.close()
        self.stdout.write(
            self.style.SUCCESS(
                f"{created_count + updated_count} enseignants traités "
                f"({created_count} créés, {updated_count} mis à jour)."
            )
        )
