"""Run with python app.py, then visit http://localhost:3000."""

import json
import math
import zipfile
from importlib.resources import files as package_files
from io import BytesIO
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from expressions import InputError
from presets import PRESETS
from reflection import compute

BASE = Path(__file__).resolve().parent
app = FastAPI(title="Reflection Lab", docs_url=None, redoc_url=None)


@app.get("/static/vendor/plotly.min.js")
def plotly_bundle():
    path = package_files("plotly").joinpath("package_data/plotly.min.js")
    return FileResponse(str(path), media_type="application/javascript")


app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


class Parameters(BaseModel):
    f: str = Field(max_length=160)
    g: str = Field(max_length=160)
    source: tuple[float, float]
    mirror: tuple[float, float]
    count: int = Field(ge=11, le=1001)
    mutual: bool = False
    mode: Literal["closest", "all", "vertical"] = "closest"
    clamp: bool = True
    adaptive: bool = False
    evolute_overlay: bool = False


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    error = exc.errors()[0]
    return JSONResponse(
        {"field": str(error["loc"][1]) if len(error["loc"]) > 1 else "f", "message": error["msg"]},
        status_code=400,
    )


def plot_coordinates(rows):
    # Round only the wire format. Keep all projection and tie tests at full precision.
    return [
        None
        if row is None
        else [float(format(value, ".6g")) if math.isfinite(value) else None for value in row]
        for row in rows
    ]


def plot_response(result):
    for key in ("original", "mirror", "evolute", "reverse_evolute"):
        if key in result:
            result[key] = plot_coordinates(result[key])
    for direction in ("forward", "reverse"):
        if result[direction]:
            result[direction]["points"] = plot_coordinates(result[direction]["points"])
    return Response(
        json.dumps(result, allow_nan=False, separators=(",", ":")), media_type="application/json"
    )


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/presets")
def presets():
    return PRESETS


@app.post("/api/reflect")
def calculate(params: Parameters):
    try:
        return plot_response(compute(**params.model_dump()))
    except InputError as exc:
        return JSONResponse({"field": exc.field, "message": str(exc)}, status_code=400)


@app.get("/download/reflection-lab.zip")
def download():
    # Only ship the application files, never user data or the surrounding workspace.
    files = [
        "app.py",
        "expressions.py",
        "reflection.py",
        "reflection_core.py",
        "presets.py",
        "requirements.txt",
        "README.md",
        "tests/test_reflection.py",
        "static/index.html",
        "static/app.js",
        "static/style.css",
        "static/mark.svg",
        "static/vendor/Plotly-LICENSE",
        "static/vendor/inter.woff2",
        "static/vendor/inter-LICENSE",
        "static/vendor/jetbrains-mono.woff2",
        "static/vendor/jetbrains-mono-LICENSE",
    ]
    with BytesIO() as buf:
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in files:
                archive.write(BASE / name, "reflection-lab/" + name)
        return Response(
            buf.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="reflection-lab.zip"'},
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=3000)
