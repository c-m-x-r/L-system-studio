import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from lsystem.engine import LSystemEngine
from lsystem.presets import PRESETS

app = FastAPI(title="L-System Studio")
app.mount("/static", StaticFiles(directory="static"), name="static")


# ---------- request/response models ----------

class EvolveRequest(BaseModel):
    axiom: str
    rules: dict[str, str]
    angle: float
    start_angle: float = 90.0
    iterations: int
    draw_symbols: list[str] = ["F", "G"]


class SegmentsRequest(BaseModel):
    axiom: str
    rules: dict[str, str]
    angle: float
    start_angle: float = 90.0
    iterations: int
    draw_symbols: list[str] = ["F", "G"]


# ---------- routes ----------

@app.get("/", response_class=HTMLResponse)
async def index():
    with open("static/index.html") as f:
        return f.read()


@app.get("/api/presets")
async def get_presets():
    return PRESETS


@app.post("/api/evolve")
async def evolve(req: EvolveRequest):
    """Return each generation string for the evolution panel."""
    engine = LSystemEngine(req.axiom, req.rules, req.angle, req.start_angle, tuple(req.draw_symbols))
    generations = engine.evolve(req.iterations)
    return {
        "generations": [
            {"index": i, "length": len(g), "string": g if len(g) <= 300 else g[:300]}
            for i, g in enumerate(generations)
        ],
        "full_strings": generations,  # full strings for rendering
    }


@app.post("/api/render")
async def render(req: SegmentsRequest):
    """Run the engine and return normalised line segments for the canvas."""
    engine = LSystemEngine(req.axiom, req.rules, req.angle, req.start_angle, tuple(req.draw_symbols))
    generations = engine.evolve(req.iterations)
    result = engine.interpret(generations[-1])

    min_x, min_y, max_x, max_y = result.bounds
    width = max_x - min_x or 1.0
    height = max_y - min_y or 1.0

    def norm(seg):
        x1, y1, x2, y2 = seg
        return [
            (x1 - min_x) / width,
            (y1 - min_y) / height,
            (x2 - min_x) / width,
            (y2 - min_y) / height,
        ]

    return {
        "segments": [norm(s) for s in result.segments],
        "segment_count": len(result.segments),
        "string_length": len(generations[-1]),
        "generations_computed": len(generations),
    }


@app.post("/api/render-all")
async def render_all(req: SegmentsRequest):
    """
    Return segments for every generation (0 … N), all normalised to the
    final generation's bounding box so the viewport stays stable during
    playback animation.
    """
    engine = LSystemEngine(req.axiom, req.rules, req.angle, req.start_angle, tuple(req.draw_symbols))
    generations = engine.evolve(req.iterations)

    # Compute bounding box from the final (largest) generation
    final_result = engine.interpret(generations[-1])
    min_x, min_y, max_x, max_y = final_result.bounds
    width  = max_x - min_x or 1.0
    height = max_y - min_y or 1.0

    def norm(seg):
        x1, y1, x2, y2 = seg
        return [
            (x1 - min_x) / width,
            (y1 - min_y) / height,
            (x2 - min_x) / width,
            (y2 - min_y) / height,
        ]

    all_segs = []
    for gen_str in generations:
        result = engine.interpret(gen_str)
        all_segs.append([norm(s) for s in result.segments])

    return {
        "all_segments": all_segs,          # one array of segments per generation
        "segment_count": len(final_result.segments),
        "string_length": len(generations[-1]),
        "generations_computed": len(generations),
    }


def main():
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    main()
