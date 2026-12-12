"""Run with python app.py, then visit http://localhost:3000."""
from io import BytesIO
from pathlib import Path
import zipfile

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from expressions import InputError
from presets import PRESETS
from reflection import compute

BASE = Path(__file__).resolve().parent
app = FastAPI(title="Reflection Lab", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=BASE/"static"), name="static")


class Parameters(BaseModel):
    f: str = Field(max_length=160)
    g: str = Field(max_length=160)
    source: tuple[float, float]
    mirror: tuple[float, float]
    count: int = Field(ge=11, le=1001)
    mutual: bool = False


@app.get("/")
def index():
    return FileResponse(BASE/"static"/"index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/presets")
def presets():
    return PRESETS


@app.post("/api/reflect")
def calculate(params: Parameters):
    try:
        return compute(**params.model_dump())
    except InputError as exc:
        return JSONResponse({"field": exc.field, "message": str(exc)}, status_code=422)


@app.get("/download/reflection-lab.zip")
def download():
    # Only ship the application files, never user data or the surrounding workspace.
    files = ["app.py", "expressions.py", "reflection.py", "presets.py", "requirements.txt",
             "README.md", "tests/test_reflection.py", "static/index.html", "static/app.js",
             "static/style.css", "static/mark.svg", "static/vendor/plotly.min.js",
             "static/vendor/Plotly-LICENSE", "static/vendor/inter.woff2", "static/vendor/inter-LICENSE",
             "static/vendor/jetbrains-mono.woff2", "static/vendor/jetbrains-mono-LICENSE"]
    with BytesIO() as buf:
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in files:
                archive.write(BASE/name, "reflection-lab/"+name)
        return Response(buf.getvalue(), media_type="application/zip",
                        headers={"Content-Disposition": 'attachment; filename="reflection-lab.zip"'})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=3000)
