from sqlalchemy.orm import Session

from app.models.domain import Ambulance, Hospital, Incident
from app.schemas.api import AmbulanceRecommendationItem, HospitalRecommendationItem
from app.services.osrm import calculate_route


def recommend_ambulances(db: Session, incident: Incident) -> list[AmbulanceRecommendationItem]:
    available = db.query(Ambulance).filter(Ambulance.status == "Available").all()
    if not available:
        return []

    needs_als = incident.severity in {"Critical", "High"} or incident.priority == "Immediate"
    scored: list[tuple[float, AmbulanceRecommendationItem]] = []

    for amb in available:
        route = calculate_route(amb.latitude, amb.longitude, incident.latitude, incident.longitude)
        distance_km = round(route.distance_meters / 1000.0, 2)
        eta_min = round(max(route.duration_seconds / 60.0, 1.0), 1)

        # Lower score is better: ETA + medical capability penalty
        capability_penalty = 0.0
        if needs_als and amb.ambulance_type != "ALS":
            capability_penalty = 8.0
        elif not needs_als and amb.ambulance_type == "ALS":
            # Slight preference to preserve ALS units for critical calls if a BLS unit is close
            capability_penalty = 1.5

        score = round(eta_min + capability_penalty, 2)
        if needs_als and amb.ambulance_type == "ALS":
            reason = f"ALS capability matches {incident.severity} severity ({incident.priority} priority); {distance_km} km away."
        elif needs_als:
            reason = f"BLS unit available {distance_km} km away (no closer ALS unit scored higher)."
        else:
            reason = f"{amb.ambulance_type} unit suitable for {incident.severity} incident; {distance_km} km away."

        if route.routing_source == "FALLBACK_ESTIMATE":
            reason += " [Estimated corridor fallback]"

        item = AmbulanceRecommendationItem(
            ambulance_id=amb.id,
            unit_name=amb.unit_name,
            ambulance_type=amb.ambulance_type,
            status=amb.status,
            driver_name=amb.driver_name,
            driver_phone=amb.driver_phone,
            latitude=amb.latitude,
            longitude=amb.longitude,
            distance_km=distance_km,
            eta_minutes=eta_min,
            routing_source=route.routing_source,
            fallback_reason=route.fallback_reason,
            score=score,
            recommended=False,
            recommendation_reason=reason,
        )
        scored.append((score, item))

    scored.sort(key=lambda pair: (pair[0], pair[1].eta_minutes, pair[1].distance_km))
    results = [item for _, item in scored]
    if results:
        results[0].recommended = True
    return results


def recommend_hospitals(db: Session, incident: Incident) -> list[HospitalRecommendationItem]:
    hospitals = db.query(Hospital).all()
    if not hospitals:
        return []

    needs_trauma = incident.severity in {"Critical", "High"} or incident.priority == "Immediate"
    scored: list[tuple[float, HospitalRecommendationItem]] = []

    for hosp in hospitals:
        route = calculate_route(incident.latitude, incident.longitude, hosp.latitude, hosp.longitude)
        distance_km = round(route.distance_meters / 1000.0, 2)
        eta_min = round(max(route.duration_seconds / 60.0, 1.0), 1)

        trauma_penalty = 0.0 if (not needs_trauma or hosp.trauma_capable) else 7.0
        icu_bonus = -1.0 if hosp.icu_beds_demo > 0 else 4.0
        score = eta_min + trauma_penalty + icu_bonus

        if hosp.trauma_capable and needs_trauma:
            reason = f"Trauma-capable with {hosp.icu_beds_demo} demo ICU beds; ~{eta_min} min from scene."
        else:
            reason = f"{hosp.emergency_facilities}; ~{eta_min} min ({distance_km} km) from scene."

        item = HospitalRecommendationItem(
            hospital_id=hosp.id,
            name=hosp.name,
            address=hosp.address,
            latitude=hosp.latitude,
            longitude=hosp.longitude,
            emergency_facilities=hosp.emergency_facilities,
            trauma_capable=hosp.trauma_capable,
            icu_beds_demo=hosp.icu_beds_demo,
            availability_status=hosp.availability_status,
            is_demo_data=hosp.is_demo_data,
            distance_km=distance_km,
            eta_minutes=eta_min,
            routing_source=route.routing_source,
            fallback_reason=route.fallback_reason,
            recommended=False,
            recommendation_reason=reason,
        )
        scored.append((score, item))

    scored.sort(key=lambda pair: (pair[0], pair[1].eta_minutes))
    results = [item for _, item in scored]
    if results:
        results[0].recommended = True
    return results
