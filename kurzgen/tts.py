from __future__ import annotations

import pathlib

import edge_tts


async def _synthesize(text: str, voice: str, output_path: pathlib.Path) -> None:
    communicator = edge_tts.Communicate(text=text, voice=voice)
    await communicator.save(str(output_path))


def narrate_script(script: str, output_dir: pathlib.Path, voice_name: str):
    output_path = output_dir / "narration.mp3"

    import asyncio

    asyncio.run(_synthesize(script, voice_name, output_path))

    from moviepy.editor import AudioFileClip

    with AudioFileClip(str(output_path)) as audio_clip:
        duration = audio_clip.duration

    return output_path, duration
