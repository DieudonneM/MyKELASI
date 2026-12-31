from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from profiles.models import (
    Availability,
    Level,
    ServiceArea,
    Subject,
    TeacherProfile,
    TeachingMode,
)

TEACHERS = (
    ("Jeanne", "Mukendi", "Kinshasa", "Gombe"),
    ("Patrice", "Ilunga", "Kinshasa", "Limete"),
    ("Chantal", "Ngoy", "Kinshasa", "Lemba"),
    ("Eric", "Mwamba", "Kinshasa", "Mont-Ngafula"),
    ("Aline", "Kabamba", "Kinshasa", "Gombe"),
    ("Joel", "Tshibangu", "Kinshasa", "Kintambo"),
    ("Grâce", "Mbuyi", "Kinshasa", "Ngaliema"),
    ("Hervé", "Kasongo", "Kinshasa", "Masina"),
    ("Nadine", "Kalala", "Kinshasa", "Matete"),
    ("Christian", "Kanku", "Kinshasa", "Bandalungwa"),
    ("Sylvie", "Banza", "Lubumbashi", "Lubumbashi"),
    ("Arsène", "Mwamba", "Lubumbashi", "Lubumbashi"),
    ("Merveille", "Tshisekedi", "Lubumbashi", "Kamalondo"),
    ("Dieumerci", "Kalonji", "Lubumbashi", "Lubumbashi"),
    ("Prisca", "Nsanga", "Lubumbashi", "Katuba"),
    ("Fabrice", "Mulenga", "Lubumbashi", "Lubumbashi"),
    ("Odette", "Kabwe", "Lubumbashi", "Kamalondo"),
    ("Junior", "Nkulu", "Lubumbashi", "Lubumbashi"),
    ("Sarah", "Mpiana", "Lubumbashi", "Kenya"),
    ("Patrick", "Kunda", "Lubumbashi", "Lubumbashi"),
    ("Aurore", "Mwepu", "Kolwezi", "Kolwezi"),
    ("Daniel", "Mutombo", "Kolwezi", "Kolwezi"),
    ("Rachelle", "Kiswidi", "Kolwezi", "Manika"),
    ("Blaise", "Musanga", "Kolwezi", "Kolwezi"),
    ("Esther", "Nkashama", "Kolwezi", "Kapata"),
    ("Moïse", "Kabongo", "Kolwezi", "Kolwezi"),
    ("Joséphine", "Lwamba", "Kolwezi", "Dikonka"),
    ("Emmanuel", "Shomba", "Kolwezi", "Kolwezi"),
    ("Carine", "Mwana", "Kolwezi", "Manika"),
    ("Adolphe", "Tshikuna", "Kolwezi", "Kolwezi"),
    ("Véronique", "Mwanza", "Likasi", "Likasi"),
    ("Jonathan", "Kalenga", "Likasi", "Likasi"),
    ("Béatrice", "Kapinga", "Likasi", "Panda"),
    ("Trésor", "Ilunga", "Likasi", "Likasi"),
    ("Rebecca", "Tshiyuka", "Likasi", "Kikula"),
    ("Lionel", "Mwema", "Likasi", "Likasi"),
    ("Clémence", "Kashe", "Likasi", "Shangungu"),
    ("Médard", "Cilumba", "Likasi", "Likasi"),
    ("Florence", "Kalonji", "Likasi", "Panda"),
    ("Samuela", "Nsapu", "Likasi", "Likasi"),
    ("Olga", "Mputu", "Matadi", "Matadi"),
    ("Hugues", "Buabua", "Matadi", "Matadi"),
    ("Gisèle", "Nsaka", "Matadi", "Mvuzi"),
    ("Roland", "Senga", "Matadi", "Matadi"),
    ("Bernadette", "Nzinga", "Matadi", "La Force"),
    ("Kevin", "Tandu", "Matadi", "Matadi"),
    ("Rachel", "Lukusa", "Matadi", "Vunda"),
    ("Gédéon", "Mavungu", "Matadi", "Matadi"),
    ("Mireille", "Nkaka", "Matadi", "Mvuzi"),
    ("Alain", "Mazambi", "Matadi", "Matadi"),
)

CITY_CENTERS = {
    "Kinshasa": (-4.3276, 15.3136),
    "Lubumbashi": (-11.6608, 27.4794),
    "Kolwezi": (-10.7167, 25.4667),
    "Likasi": (-10.9833, 26.7333),
    "Matadi": (-5.8167, 13.4500),
}

SUBJECTS = (
    "Mathématiques",
    "Français",
    "Anglais",
    "Physique",
    "Chimie",
    "Biologie et sciences",
    "Informatique et bureautique",
    "Programmation",
    "Comptabilité et gestion",
    "Statistiques et méthodologie",
)


class Command(BaseCommand):
    help = "Crée 50 enseignants publics de démonstration répartis dans cinq villes."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=50)

    def handle(self, *args, **options):
        count = options["count"]
        if count < 1:
            raise CommandError("Le nombre d'enseignants doit être supérieur à zéro.")

        seed = TEACHERS[:count]
        if count > len(TEACHERS):
            raise CommandError("Le maximum supporté est de 50 enseignants.")

        levels = list(Level.objects.filter(is_active=True).order_by("order"))
        modes = list(TeachingMode.objects.filter(is_active=True))
        subjects = {subject.name: subject for subject in Subject.objects.filter(is_active=True)}
        if not levels or not modes:
            raise CommandError("Référentiels incomplets. Exécutez d'abord les migrations.")

        created_count = 0
        updated_count = 0

        with transaction.atomic():
            for index, (first_name, last_name, city, local_area) in enumerate(seed, start=1):
                area_names = {city, local_area}
                areas = []
                for area_name in area_names:
                    latitude, longitude = CITY_CENTERS[city]
                    area, _ = ServiceArea.objects.get_or_create(
                        name=area_name,
                        defaults={
                            "slug": area_name.lower().replace(" ", "-").replace("'", "-"),
                            "latitude": Decimal(str(latitude)),
                            "longitude": Decimal(str(longitude)),
                        },
                    )
                    areas.append(area)

                subject_name = SUBJECTS[(index - 1) % len(SUBJECTS)]
                subject = subjects.get(subject_name)
                if subject is None:
                    raise CommandError(f"Matière manquante dans les référentiels: {subject_name}")

                email = f"enseignant.demo.{index:02}@mykelasi.demo"
                user, created = User.objects.get_or_create(
                    email=email,
                    defaults={
                        "account_type": User.AccountType.TEACHER,
                        "email_verified": True,
                        "phone_verified": False,
                        "first_name": first_name,
                        "last_name": last_name,
                        "is_active": True,
                    },
                )
                if created:
                    user.set_password("Demo2026!")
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
                    for field, value in changed.items():
                        setattr(user, field, value)
                    user.save(update_fields=tuple(changed))
                    updated_count += 1

                profile = TeacherProfile.objects.get(user=user)
                mode = modes[(index - 1) % len(modes)]
                level = levels[(index - 1) % len(levels)]
                latitude, longitude = CITY_CENTERS[city]
                latitude_offset = ((index % 5) - 2) * Decimal("0.002")
                longitude_offset = (((index + 2) % 5) - 2) * Decimal("0.002")
                latitude = Decimal(str(latitude))
                longitude = Decimal(str(longitude))
                profile.headline = f"{subject_name} — accompagnement personnalisé"
                profile.bio = (
                    f"Enseignant(e) basé(e) à {city}, spécialisé(e) en {subject_name.lower()}. "
                    f"Cours adaptés aux objectifs de chaque apprenant, avec une pédagogie "
                    f"progressive et des exercices pratiques."
                )
                profile.years_experience = 3 + ((index * 7) % 18)
                profile.hourly_rate = Decimal(str(12000 + ((index * 2500) % 30000)))
                profile.languages = "Français" if index % 4 else "Français, Anglais"
                profile.is_public = True
                profile.latitude = latitude + latitude_offset
                profile.longitude = longitude + longitude_offset
                profile.save()
                profile.subjects.set([subject])
                profile.levels.set([level])
                profile.teaching_modes.set([mode])
                profile.service_areas.set(areas)

                weekday = 1 + ((index - 1) % 6)
                Availability.objects.update_or_create(
                    teacher=profile,
                    weekday=weekday,
                    start_time="08:00",
                    defaults={"end_time": "12:00"},
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"{count} enseignants traités ({created_count} créés, {updated_count} mis à jour). "
                "Mot de passe des nouveaux comptes: Demo2026!"
            )
        )
