from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status

from app.core.security import decode_access_token
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/ws", tags=["WebSockets"])

def _validate_ws_token(token: str | None) -> dict | None:
    if not token:
        return None
    try:
        return decode_access_token(token)
    except Exception:
        return None

async def _reject(websocket: WebSocket) -> None:
    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)

@router.websocket("/dispatcher")
async def ws_dispatcher(websocket: WebSocket, token: str | None = Query(default=None)):
    claims = _validate_ws_token(token)
    if not claims or claims.get("role") != "DISPATCHER":
        await _reject(websocket)
        return
    await ws_manager.connect_dispatcher(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_dispatcher(websocket)

@router.websocket("/ambulance/{ambulance_id}")
async def ws_ambulance(websocket: WebSocket, ambulance_id: str, token: str | None = Query(default=None)):
    claims = _validate_ws_token(token)
    if not claims:
        await _reject(websocket)
        return
    role = claims.get("role")
    if role not in {"DISPATCHER", "AMBULANCE"} or (role == "AMBULANCE" and claims.get("ambulance_id") != ambulance_id):
        await _reject(websocket)
        return
    await ws_manager.connect_ambulance(ambulance_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_ambulance(ambulance_id, websocket)

@router.websocket("/police/{officer_id}")
async def ws_police(websocket: WebSocket, officer_id: str, token: str | None = Query(default=None)):
    claims = _validate_ws_token(token)
    if not claims:
        await _reject(websocket)
        return
    role = claims.get("role")
    if role not in {"DISPATCHER", "POLICE"} or (role == "POLICE" and claims.get("police_officer_id") != officer_id):
        await _reject(websocket)
        return
    await ws_manager.connect_police(officer_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_police(officer_id, websocket)
