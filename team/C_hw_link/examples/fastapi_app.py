"""Example for A: how the booth FastAPI app mounts hw_link.

    pip install -r requirements.txt
    python examples/fastapi_app.py            # http://127.0.0.1:8000/drive and /docs

Rules shown here:
  1. hw routes are plain `def` (FastAPI runs them in a thread). `async def` would freeze the
     whole server, STOP included, during the 1 s lock settle.
  2. One uvicorn worker (one process holds the serial port).
  3. HwError -> JSON with code + operator_action, so D's screen can show what to do.
  4. Bind 127.0.0.1; the laptop comes in with  ssh -L 8000:127.0.0.1:8000 pi@<Pi address>
"""
from pathlib import Path
import sys

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from typing import Literal

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hw_link  # noqa: E402
from hw_link.drive_page import make_router  # noqa: E402

app = FastAPI(title="PhotoBuddy (A) — hw_link example")
app.include_router(make_router())          # /drive page + /hw/* (localhost, token in real mode)


@app.exception_handler(hw_link.HwError)
def hw_error(_request, exc: hw_link.HwError):
    return JSONResponse(exc.to_dict(), status_code=503 if isinstance(exc, hw_link.HwLinkLost) else 409)


class StartBody(BaseModel):
    shot: Literal["full", "upper"]  # anything else -> 422, not a KeyError 500


HEIGHT_MM = {"full": 50, "upper": 150}


@app.post("/session/start")
def start(body: StartBody):                 # plain def: blocks a worker thread, not the server
    hw = hw_link.get_link()
    hw.claim("auto")
    try:
        return {"height": hw.set_height(HEIGHT_MM[body.shot]), "status": hw.status()}
    except Exception:
        hw.claim("manual")                  # failed start: give the robot back to the laptop
        raise


@app.post("/session/end")
def end():
    return hw_link.get_link().claim("manual")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, workers=1)
