from django.db.models import Q
from geopy.distance import geodesic

from .models import TeacherProfile


def get_teachers_within_radius(user_lat, user_lng, radius_km=50, queryset=None):
    """
    Retourne les enseignants publics situés à moins de `radius_km` de l'utilisateur.
    """
    teachers = (
        (queryset if queryset is not None else TeacherProfile.objects.filter(is_public=True))
        .filter(
            Q(latitude__isnull=False, longitude__isnull=False)
            | Q(service_areas__latitude__isnull=False, service_areas__longitude__isnull=False)
        )
        .prefetch_related("service_areas")
        .distinct()
    )

    nearby_teachers = []
    user_coords = (user_lat, user_lng)

    for teacher in teachers:
        coordinates = []
        if teacher.latitude is not None and teacher.longitude is not None:
            coordinates.append((float(teacher.latitude), float(teacher.longitude)))
        coordinates.extend(
            (float(area.latitude), float(area.longitude))
            for area in teacher.service_areas.all()
            if area.latitude is not None and area.longitude is not None
        )

        distances = [geodesic(user_coords, coords).km for coords in coordinates]
        if distances and min(distances) <= radius_km:
            teacher.distance_km = round(min(distances), 1)
            nearby_teachers.append(teacher)

    return nearby_teachers
