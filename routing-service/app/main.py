from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.schemas import (
    EtaSimulationRequest,
    EtaSimulationResponse,
    PoliceMatchRequest,
    RoutePlanRequest,
    RouteRequest,
    RouteDeviationRequest,
)
from app.services.eta import simulate_eta
from app.services.geospatial import analyse_route_deviation, match_checkpoints_to_route
from app.services.osrm_client import calculate_osrm_route

settings = get_settings()
app = FastAPI(
    title="ResQCorridor Routing & Geospatial Service",
    version="1.0.0",
    description=(
        "OSRM route calculation, route-based police checkpoint matching, "
        "and optional ETA scenario simulation for the ResQCorridor prototype."
    ),
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "resqcorridor-routing", "version": "1.0.0"}


@app.post("/api/v1/routes/calculate")
async def calculate_route(request: RouteRequest):
    route = await calculate_osrm_route(
        settings, request.origin, request.destination,
        request.profile, request.include_steps,
    )
    return {"status": "ok", "route": route}


@app.post("/api/v1/routes/match-police")
async def match_police(request: PoliceMatchRequest):
    corridor = request.corridor_width_meters or settings.police_route_corridor_meters
    try:
        matches = match_checkpoints_to_route(
            request.route_coordinates, request.checkpoints, corridor
        )
    except (ValueError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "status": "ok",
        "corridor_width_meters": corridor,
        "matched_count": len(matches),
        "checkpoints": matches,
        "matching_basis": "route geometry and assigned on-duty checkpoints",
    }


@app.post("/api/v1/routes/plan")
async def plan_route(request: RoutePlanRequest):
    route = await calculate_osrm_route(
        settings, request.origin, request.destination,
        request.profile, request.include_steps,
    )
    corridor = request.corridor_width_meters or settings.police_route_corridor_meters
    try:
        matches = match_checkpoints_to_route(
            route["geometry"]["coordinates"], request.checkpoints, corridor
        )
    except (ValueError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    base_duration = float(route["duration_seconds"])
    effective_duration = base_duration * request.traffic_multiplier
    return {
        "status": "ok",
        "route": {
            **route,
            "base_duration_seconds": round(base_duration, 2),
            "estimated_duration_seconds": round(effective_duration, 2),
            "traffic_multiplier": request.traffic_multiplier,
            "eta_note": (
                "OSRM baseline with an optional demonstration multiplier; "
                "not live traffic-aware routing."
            ),
        },
        "police": {
            "corridor_width_meters": corridor,
            "matched_count": len(matches),
            "checkpoints": matches,
        },
    }


@app.post("/api/v1/routes/reroute")
async def reroute(request: RoutePlanRequest):
    # Rerouting uses the same safe route-plan logic with the ambulance's latest
    # known position as origin. Persistence and notification fan-out stay in Spring Boot.
    return await plan_route(request)


@app.post("/api/v1/eta/simulate", response_model=EtaSimulationResponse)
async def eta_scenarios(request: EtaSimulationRequest):
    return simulate_eta(
        request.base_duration_seconds,
        request.samples,
        request.mean_delay_percent,
        request.std_delay_percent,
        request.random_seed,
    )


@app.post("/api/v1/routes/check-deviation")
async def check_route_deviation(request: RouteDeviationRequest):
    """Return whether a GPS point has moved outside the configured route corridor.

    This endpoint only measures deviation. The main application owns persistence,
    rerouting decisions, and notification fan-out.
    """
    try:
        result = analyse_route_deviation(
            request.route_coordinates,
            request.current_position.longitude,
            request.current_position.latitude,
            request.threshold_meters,
        )
    except (ValueError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"status": "ok", **result}
