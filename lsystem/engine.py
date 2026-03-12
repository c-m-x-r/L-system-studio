import math
from dataclasses import dataclass, field


@dataclass
class TurtleState:
    x: float
    y: float
    angle: float  # degrees


@dataclass
class RenderResult:
    segments: list[tuple[float, float, float, float]]  # (x1, y1, x2, y2)
    bounds: tuple[float, float, float, float]          # (min_x, min_y, max_x, max_y)


class LSystemEngine:
    def __init__(
        self,
        axiom: str,
        rules: dict[str, str],
        angle: float,
        start_angle: float = 90.0,
        draw_symbols: tuple[str, ...] = ("F", "G"),
    ):
        self.axiom = axiom.strip()
        self.rules = rules
        self.angle = angle
        self.start_angle = start_angle
        self.draw_symbols = frozenset(draw_symbols)

    def evolve(self, n: int) -> list[str]:
        """Return [axiom, gen1, ..., genN] — the full rewriting history."""
        generations = [self.axiom]
        current = self.axiom
        for _ in range(n):
            current = "".join(self.rules.get(c, c) for c in current)
            generations.append(current)
            # Safety: stop early if string gets enormous
            if len(current) > 500_000:
                break
        return generations

    def interpret(self, string: str) -> RenderResult:
        """
        Walk the turtle through the L-system string and collect line segments.

        Symbols:
          F, G       — draw forward one step
          f          — move forward (no draw)
          +          — turn left by angle
          -          — turn right by angle
          |          — reverse (turn 180°)
          [          — push state
          ]          — pop state
          (anything else) — ignored (context variables like X, Y, A, B)
        """
        step = 1.0
        stack: list[TurtleState] = []
        state = TurtleState(x=0.0, y=0.0, angle=self.start_angle)
        segments: list[tuple[float, float, float, float]] = []

        angle_rad = math.radians(self.angle)

        for char in string:
            if char in self.draw_symbols:
                nx = state.x + step * math.cos(math.radians(state.angle))
                ny = state.y + step * math.sin(math.radians(state.angle))
                segments.append((state.x, state.y, nx, ny))
                state.x, state.y = nx, ny
            elif char == "f":
                state.x += step * math.cos(math.radians(state.angle))
                state.y += step * math.sin(math.radians(state.angle))
            elif char == "+":
                state.angle += self.angle
            elif char == "-":
                state.angle -= self.angle
            elif char == "|":
                state.angle += 180.0
            elif char == "[":
                stack.append(TurtleState(state.x, state.y, state.angle))
            elif char == "]":
                if stack:
                    state = stack.pop()

        if not segments:
            return RenderResult(segments=[], bounds=(0, 0, 1, 1))

        xs = [x for seg in segments for x in (seg[0], seg[2])]
        ys = [y for seg in segments for y in (seg[1], seg[3])]
        return RenderResult(
            segments=segments,
            bounds=(min(xs), min(ys), max(xs), max(ys)),
        )
