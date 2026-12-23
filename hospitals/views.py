from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, get_object_or_404
from accounts.models import Profile
from .models import Hospital


SPECIALTY_CHOICES = [
    "Cardiology",
    "Oncology",
    "Nephrology",
    "Hepatology",
    "Gastroenterology",
    "Endocrinology",
    "Neurology",
    "Critical Care",
    "Organ Transplant",
]


@login_required
def hospital_list(request):
    query = request.GET.get("q", "").strip()
    city_filter = request.GET.get("city", "").strip()
    state_filter = request.GET.get("state", "").strip()
    specialty_filter = request.GET.get("specialty", "").strip()

    hospitals = Hospital.objects.all().order_by("state", "city", "name")

    if query:
        hospitals = hospitals.filter(
            Q(name__icontains=query) |
            Q(city__icontains=query) |
            Q(state__icontains=query) |
            Q(specialties__icontains=query) |
            Q(address__icontains=query)
        )

    if state_filter:
        hospitals = hospitals.filter(state__iexact=state_filter)

    if city_filter:
        hospitals = hospitals.filter(city__icontains=city_filter)

    if specialty_filter:
        hospitals = hospitals.filter(specialties__icontains=specialty_filter)

    # Distinct states and cities for quick filtering
    available_states = [s for s in Hospital.objects.values_list("state", flat=True).distinct().order_by("state") if s]
    available_cities = Hospital.objects.values_list("city", flat=True).distinct().order_by("city")
    profile = Profile.objects.filter(user=request.user).first()
    user_city = profile.city.strip() if profile and profile.city else ""

    paginator = Paginator(hospitals, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "hospitals/list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "city_filter": city_filter,
            "state_filter": state_filter,
            "specialty_filter": specialty_filter,
            "available_states": available_states,
            "available_cities": available_cities,
            "available_specialties": SPECIALTY_CHOICES,
            "user_city": user_city,
            "total_count": paginator.count,
        }
    )


@login_required
def hospital_detail(request, pk):
    hospital = get_object_or_404(Hospital, pk=pk)
    return render(
        request,
        "hospitals/detail.html",
        {
            "hospital": hospital,
        }
    )
