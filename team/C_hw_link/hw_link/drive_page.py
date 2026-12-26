"""Laptop arrow-key drive page for hw_link, as a FastAPI router A can mount.

    from hw_link.drive_page import make_router
    app.include_router(make_router())          # GET /drive, GET /hw/status, POST /hw/drive|stop|reference|claim|lock|reconnect

Access: hardware routes answer only requests from the Pi itself (127.0.0.1/::1).
The laptop reaches them through an SSH tunnel:
    ssh -L 8000:127.0.0.1:8000 pi@<Pi address>   then open http://127.0.0.1:8000/drive
With PB_HW_TOKEN set (required for PB_HW=real), requests also need X-Hardware-Token.

All routes are plain `def`: FastAPI runs them in a worker thread, so a 1 s lock
settle never blocks the event loop and a STOP request is never queued behind it.
Run alone: python -m hw_link serve   (needs fastapi + uvicorn)
"""
import os
from pathlib import Path
import secrets

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from typing import Literal

from pydantic import BaseModel, StrictInt

from . import core as hw_link

LOCAL_HOSTS = {"127.0.0.1", "::1"}
PAGE = Path(__file__).resolve().parent / "static/drive.html"


class DriveBody(BaseModel):
    left: StrictInt
    right: StrictInt


class SlotBody(BaseModel):
    mm: StrictInt


class ClaimBody(BaseModel):
    owner: Literal["manual", "auto"]


def require_local_operator(request: Request):
    if request.client is None or request.client.host not in LOCAL_HOSTS:
        raise HTTPException(403, "하드웨어 명령은 Pi 자신(SSH 터널)에서만 받습니다")
    token = os.environ.get("PB_HW_TOKEN")
    if os.environ.get("PB_HW", "fake") == "real" and not token:
        raise HTTPException(403, "실물 모드는 PB_HW_TOKEN 설정이 필요합니다")
    if token and not secrets.compare_digest(request.headers.get("X-Hardware-Token", ""), token):
        raise HTTPException(403, "X-Hardware-Token 불일치")


def _hw_error(exc: hw_link.HwError):
    status = 503 if isinstance(exc, hw_link.HwLinkLost) else 409
    return JSONResponse(exc.to_dict(), status_code=status)


def make_router(get_link=hw_link.get_link):
    router = APIRouter()
    guard = [Depends(require_local_operator)]

    def run(fn):
        try:
            return fn()
        except hw_link.HwError as exc:
            return _hw_error(exc)

    @router.get("/drive", include_in_schema=False)
    def page():
        return FileResponse(PAGE, headers={"Cache-Control": "no-store"})

    @router.get("/hw/status", dependencies=guard)
    def status():
        return {**get_link().status(), "limits": get_link().limits()}

    @router.post("/hw/drive", dependencies=guard)
    def drive(body: DriveBody):
        return run(lambda: get_link().drive(body.left, body.right, owner="manual"))

    @router.post("/hw/stop", dependencies=guard)
    def stop():  # no body needed: an emergency stop must never fail on input parsing
        return run(lambda: get_link().stop())

    @router.post("/hw/reference", dependencies=guard)
    def reference(body: SlotBody):
        return run(lambda: get_link().reference(body.mm))

    @router.post("/hw/claim", dependencies=guard)
    def claim(body: ClaimBody):
        # Operator override: if A's workflow crashed in "auto", the laptop can take the robot back.
        return run(lambda: get_link().claim(body.owner))

    @router.post("/hw/lock", dependencies=guard)
    def lock():  # re-seat the pin at the current slot after a failed height change (not after STOP)
        return run(lambda: get_link().lock())

    @router.post("/hw/reconnect", dependencies=guard)
    def reconnect():  # USB dropped: reopen the port; the STOP stays latched, so reference follows
        return run(lambda: get_link().reconnect())

    return router


def make_app() -> FastAPI:
    """Stand-alone app with only the drive page (A's app mounts make_router() instead)."""
    app = FastAPI(title="PhotoBuddy drive page")
    app.include_router(make_router())
    return app


def serve(port: int = 8000):
    import uvicorn
    # 127.0.0.1 only: the laptop comes in through an SSH tunnel. One worker: one serial port.
    uvicorn.run(make_app(), host="127.0.0.1", port=port, workers=1)
