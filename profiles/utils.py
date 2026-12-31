from geopy.distance import geodesic

from .models import TeacherProfile


def get_teachers_within_radius(user_lat, user_lng, radius_km=50, queryset=None):
    """
    Retourne les enseignants publics situés à moins de `radius_km` de l'utilisateur.
    """
    teachers = queryset or TeacherProfile.objects.filter(is_public=True)
    teachers = teachers.filter(latitude__isnull=False, longitude__isnull=False)

    nearby_teachers = []
    user_coords = (user_lat, user_lng)

    for teacher in teachers:
        teacher_coords = (float(teacher.latitude), float(teacher.longitude))
        distance = geodesic(user_coords, teacher_coords).km

        if distance <= radius_km:
            teacher.distance_km = round(distance, 1)
            nearby_teachers.append(teacher)

    return nearby_teachers
