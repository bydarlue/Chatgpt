from __future__ import annotations

import hashlib
import json
import pathlib
import random
import time
from dataclasses import dataclass
from typing import Callable, Iterable

from moviepy.editor import AudioFileClip, concatenate_videoclips

from .render import (
    RenderProfile,
    ScenePlan,
    SceneTiming,
    TransitionPlan,
    render_scene,
    render_srt,
    select_transitions,
)
from .tts import narrate_script
from .utils import ensure_dir, split_sentences, words_count


@dataclass
class GenerationSettings:
    output_path: pathlib.Path
    voice_name: str
    use_tts: bool
    subtitles: bool
    use_hw_accel: bool
    seed: str


def generate_video(
    script: str,
    settings: GenerationSettings,
    log: Callable[[str], None],
) -> str:
    output_path = settings.output_path
    ensure_dir(output_path.parent)
    cache_dir = output_path.parent / "cache"
    ensure_dir(cache_dir)

    seed_value = _resolve_seed(settings.seed)
    rng = random.Random(seed_value)

    log("🧭 Analizando guion...")
    sentences = split_sentences(script)
    if not sentences:
        raise ValueError("El guion no contiene frases detectables.")

    audio_path = None
    audio_duration = None
    if settings.use_tts:
        log("🎙️ Generando narración...")
        audio_path, audio_duration = narrate_script(
            script=script,
            output_dir=output_path.parent,
            voice_name=settings.voice_name,
        )
        log(f"🔊 Narración lista: {audio_path.name}")

    if audio_duration is None:
        audio_duration = _estimate_duration(sentences)
        log(
            "⚠️ No hay duración real de audio, usando estimación aproximada."
        )

    timings = _distribute_timings(sentences, audio_duration)
    transitions = select_transitions(len(sentences), rng)

    render_profile = RenderProfile(
        width=1920,
        height=1080,
        fps=30,
        background_grain=0.06,
        seed=seed_value,
    )

    log("🎬 Renderizando escenas...")
    clips = []
    for index, (sentence, timing) in enumerate(zip(sentences, timings, strict=False)):
        scene_plan = ScenePlan(
            index=index,
            text=sentence,
            timing=timing,
            style_seed=rng.randint(0, 10_000_000),
        )
        cache_path = cache_dir / f"scene_{_scene_hash(scene_plan)}.mp4"
        clip = render_scene(scene_plan, render_profile, cache_path, log)
        clips.append(clip)

    log("🧩 Aplicando transiciones...")
    composed = _apply_transitions(clips, transitions)

    if audio_path:
        audio_clip = AudioFileClip(str(audio_path))
        composed = composed.set_audio(audio_clip)

    log("📦 Exportando video final...")
    temp_output = output_path.with_suffix(".tmp.mp4")
    composed.write_videofile(
        str(temp_output),
        fps=render_profile.fps,
        codec=_select_codec(settings.use_hw_accel),
        audio_codec="aac",
        threads=4,
        preset="medium",
        ffmpeg_params=["-movflags", "+faststart"],
        logger=None,
    )
    temp_output.replace(output_path)

    if settings.subtitles:
        render_srt(sentences, timings, output_path.with_suffix(".srt"))

    return _build_report(sentences, output_path, seed_value, audio_duration)


def _resolve_seed(seed: str) -> int:
    if seed.lower() == "auto":
        return int(time.time() * 1000) % 10_000_000
    return int(seed)


def _estimate_duration(sentences: Iterable[str]) -> float:
    words = sum(words_count(sentence) for sentence in sentences)
    words_per_minute = 155
    return max(8.0, (words / words_per_minute) * 60.0)


def _distribute_timings(sentences: list[str], total_duration: float) -> list[SceneTiming]:
    word_counts = [max(1, words_count(sentence)) for sentence in sentences]
    total_words = sum(word_counts)
    timings = []
    cursor = 0.0
    for count in word_counts:
        duration = (count / total_words) * total_duration
        timings.append(SceneTiming(start=cursor, duration=duration))
        cursor += duration
    return timings


def _apply_transitions(clips, transitions: list[TransitionPlan]):
    composite = clips[0]
    for next_clip, transition in zip(clips[1:], transitions, strict=False):
        if transition.kind == "crossfade":
            composite = concatenate_videoclips(
                [composite, next_clip],
                method="compose",
                padding=-transition.duration,
            )
        elif transition.kind == "slide":
            composite = concatenate_videoclips(
                [composite, next_clip],
                method="compose",
            )
        else:
            composite = concatenate_videoclips(
                [composite, next_clip],
                method="compose",
            )
    return composite


def _scene_hash(scene_plan: ScenePlan) -> str:
    payload = json.dumps(
        {
            "text": scene_plan.text,
            "duration": scene_plan.timing.duration,
            "seed": scene_plan.style_seed,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha1(payload).hexdigest()[:12]


def _select_codec(use_hw_accel: bool) -> str:
    return "h264_nvenc" if use_hw_accel else "libx264"


def _build_report(
    sentences: list[str],
    output_path: pathlib.Path,
    seed_value: int,
    duration: float,
) -> str:
    return (
        "\n".join(
            [
                f"🎛️ Semilla: {seed_value}",
                f"🧩 Escenas: {len(sentences)}",
                f"⏱️ Duración total: {duration:.2f}s",
                f"📁 Archivo: {output_path}",
            ]
        )
    )
