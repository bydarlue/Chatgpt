from __future__ import annotations

import math
import pathlib
import random
from dataclasses import dataclass

import numpy as np
from moviepy.editor import VideoClip, VideoFileClip
from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class SceneTiming:
    start: float
    duration: float


@dataclass(frozen=True)
class ScenePlan:
    index: int
    text: str
    timing: SceneTiming
    style_seed: int


@dataclass(frozen=True)
class RenderProfile:
    width: int
    height: int
    fps: int
    background_grain: float
    seed: int


@dataclass(frozen=True)
class TransitionPlan:
    kind: str
    duration: float


TRANSITIONS = ["crossfade", "slide", "cut", "zoom"]


def render_scene(
    scene_plan: ScenePlan,
    profile: RenderProfile,
    cache_path: pathlib.Path,
    log,
):
    if cache_path.exists():
        log(f"♻️ Usando caché para escena {scene_plan.index + 1}.")
        return VideoFileClip(str(cache_path))

    rng = random.Random(scene_plan.style_seed)
    palette = _build_palette(rng)

    def make_frame(t: float):
        progress = t / scene_plan.timing.duration if scene_plan.timing.duration else 0
        return _draw_frame(
            profile,
            scene_plan.text,
            palette,
            rng,
            progress,
            scene_plan.index,
        )

    clip = VideoClip(make_frame, duration=scene_plan.timing.duration)
    clip.write_videofile(
        str(cache_path),
        fps=profile.fps,
        codec="libx264",
        audio=False,
        logger=None,
    )
    return clip


def render_srt(sentences: list[str], timings: list[SceneTiming], output_path: pathlib.Path):
    lines = []
    for index, (sentence, timing) in enumerate(zip(sentences, timings, strict=False), start=1):
        start = _format_srt_time(timing.start)
        end = _format_srt_time(timing.start + timing.duration)
        lines.append(str(index))
        lines.append(f"{start} --> {end}")
        lines.append(sentence)
        lines.append("")
    output_path.write_text("\n".join(lines), encoding="utf-8")


def select_transitions(scene_count: int, rng: random.Random) -> list[TransitionPlan]:
    transitions: list[TransitionPlan] = []
    last = None
    for _ in range(scene_count - 1):
        candidates = [t for t in TRANSITIONS if t != last]
        choice = rng.choice(candidates)
        last = choice
        duration = 0.4 if choice == "crossfade" else 0.0
        transitions.append(TransitionPlan(kind=choice, duration=duration))
    return transitions


def _draw_frame(
    profile: RenderProfile,
    text: str,
    palette: list[tuple[int, int, int]],
    rng: random.Random,
    progress: float,
    index: int,
):
    width = profile.width
    height = profile.height
    background = Image.new("RGB", (width, height), palette[0])
    draw = ImageDraw.Draw(background)

    offset = math.sin(progress * math.pi * 2) * 18
    base_x = width * 0.1 + offset
    base_y = height * 0.2 + (index % 3) * 80

    _draw_blob(draw, palette[1], base_x, base_y, width * 0.3, height * 0.25)
    _draw_blob(draw, palette[2], width * 0.55, height * 0.55, width * 0.35, height * 0.3)
    _draw_orbit(draw, palette[3], width * 0.75, height * 0.28, 60 + progress * 40)

    font = _load_font(int(height * 0.06))
    text_block = _wrap_text(text, font, width * 0.72)

    text_x = width * 0.12
    text_y = height * 0.64
    draw.multiline_text(
        (text_x, text_y),
        text_block,
        font=font,
        fill=palette[4],
        spacing=10,
    )

    grain = _grain_layer(width, height, profile.background_grain)
    background = Image.blend(background, grain, profile.background_grain)
    return np.array(background)


def _draw_blob(draw: ImageDraw.ImageDraw, color, x, y, w, h):
    draw.rounded_rectangle(
        [x, y, x + w, y + h],
        radius=min(w, h) * 0.2,
        fill=color,
    )


def _draw_orbit(draw: ImageDraw.ImageDraw, color, x, y, radius):
    draw.ellipse(
        [x - radius, y - radius, x + radius, y + radius],
        outline=color,
        width=8,
    )


def _build_palette(rng: random.Random) -> list[tuple[int, int, int]]:
    palettes = [
        [(15, 35, 70), (255, 202, 58), (255, 99, 72), (88, 204, 237), (248, 248, 248)],
        [(19, 24, 52), (255, 159, 67), (238, 66, 102), (61, 193, 211), (255, 255, 255)],
        [(22, 45, 85), (129, 236, 236), (255, 107, 107), (255, 230, 109), (250, 250, 250)],
    ]
    return rng.choice(palettes)


def _wrap_text(text: str, font: ImageFont.ImageFont, max_width: float) -> str:
    words = text.split()
    lines = []
    current = []
    for word in words:
        current.append(word)
        trial = " ".join(current)
        width = font.getlength(trial)
        if width > max_width and len(current) > 1:
            current.pop()
            lines.append(" ".join(current))
            current = [word]
    if current:
        lines.append(" ".join(current))
    return "\n".join(lines)


def _load_font(size: int) -> ImageFont.ImageFont:
    return ImageFont.truetype("DejaVuSans.ttf", size=size)


def _grain_layer(width: int, height: int, intensity: float) -> Image:
    noise = (np.random.rand(height, width, 3) * 255 * intensity).astype("uint8")
    return Image.fromarray(noise, mode="RGB")


def _format_srt_time(seconds: float) -> str:
    millis = int(seconds * 1000)
    hours, remainder = divmod(millis, 3600 * 1000)
    minutes, remainder = divmod(remainder, 60 * 1000)
    seconds, millis = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"
