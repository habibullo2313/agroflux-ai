from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .engine import AgroFluxSpatialEngine


class SpatialOptimizeRequest(BaseModel):
    nir_band: list[list[float]] = Field(..., description="2D NIR matrix")
    red_band: list[list[float]] = Field(..., description="2D Red matrix")
    soil_type: str
    crop_variety: str
    p_crop: float
    c_n: float
    c_fixed: float = 0.0


app = FastAPI(title="AgroFlux AI Spatial Optimization API", version="1.0.0")
engine = AgroFluxSpatialEngine()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/frontend", StaticFiles(directory="agroflux_api/frontend"), name="frontend")


@app.get("/")
def index():
    return FileResponse("agroflux_api/frontend/index.html")


@app.post("/api/v1/spatial-optimize")
def spatial_optimize(payload: SpatialOptimizeRequest):
    try:
        return engine.spatial_optimize(
            nir_band=payload.nir_band,
            red_band=payload.red_band,
            soil_type=payload.soil_type,
            crop_variety=payload.crop_variety,
            p_crop=payload.p_crop,
            c_n=payload.c_n,
            c_fixed=payload.c_fixed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
