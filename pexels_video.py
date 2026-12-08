import json
import os
import subprocess
import tempfile
from pathlib import Path

import gradio as gr
import imageio_ffmpeg
import requests

from llm import generate

PEXELS_SEARCH = "https://api.pexels.com/videos/search"


def _scenes_from_story(story, count):
    if not story or not story.strip():
        raise ValueError("Paste your stickman story or narration first.")
    prompt = f'''Create exactly {count} stock-footage scene plans for a calm, hand-inked-style explainer about this story.
Return only a JSON array with objects containing string fields: title, narration, search_query.
Keep narration faithful to the provided story and divide it into sequential short beats. Make each search_query a short generic visual search phrase likely to find suitable non-graphic stock footage on Pexels (no real person's name, no logos, no graphic violence). Use atmospheric locations, objects, archives, landscapes, maps, buildings, and people from behind where relevant. Do not invent historical facts.
STORY:
{story}'''
    answer = generate(prompt, temperature=0.4, max_tokens=2200)
    start, end = answer.find("["), answer.rfind("]")
    if start < 0 or end < start:
        raise RuntimeError("The model did not return a readable scene list.")
    scenes = json.loads(answer[start:end + 1])
    if not isinstance(scenes, list) or len(scenes) != count:
        raise RuntimeError("The model returned an incomplete scene list; please try again.")
    normalized = []
    for item in scenes:
        if not isinstance(item, dict):
            raise RuntimeError("One of the generated scenes was invalid.")
        normalized.append({
            "title": str(item.get("title", "Story scene"))[:100],
            "narration": str(item.get("narration", ""))[:600],
            "search_query": str(item.get("search_query", "cinematic archive landscape"))[:120],
        })
    return normalized


def _search_pexels(query, api_key, orientation):
    response = requests.get(
        PEXELS_SEARCH,
        headers={"Authorization": api_key},
        params={"query": query, "per_page": 10, "orientation": orientation},
        timeout=30,
    )
    if response.status_code == 401:
        raise RuntimeError("Pexels rejected the API key. Check PEXELS_API_KEY in your Space secrets.")
    response.raise_for_status()
    videos = response.json().get("videos", [])
    if not videos:
        raise RuntimeError(f"No Pexels footage found for: {query}")
    # Prefer HD landscape/portrait footage that is at least 720px along its short side.
    candidates = []
    for video in videos:
        files = [f for f in video.get("video_files", []) if f.get("link") and f.get("file_type") == "video/mp4"]
        if not files:
            continue
        files.sort(key=lambda f: (f.get("width", 0) * f.get("height", 0), f.get("quality") == "hd"), reverse=True)
        candidates.append((video, files[0]))
    if not candidates:
        raise RuntimeError(f"Pexels returned no downloadable MP4 for: {query}")
    video, chosen = candidates[0]
    return chosen["link"], video


def _download(url, path):
    with requests.get(url, stream=True, timeout=(20, 90)) as response:
        response.raise_for_status()
        size = 0
        with open(path, "wb") as out:
            for block in response.iter_content(chunk_size=1024 * 512):
                if not block:
                    continue
                size += len(block)
                if size > 100 * 1024 * 1024:
                    raise RuntimeError("A Pexels clip exceeded the 100 MB download limit.")
                out.write(block)


def _run_ffmpeg(args):
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", *args]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if result.returncode:
        raise RuntimeError("Video rendering failed: " + (result.stderr[-1200:] or "FFmpeg returned an error."))


def build_pexels_video(story, duration, ratio, narration_audio):
    api_key = os.getenv("PEXELS_API_KEY")
    if not api_key:
        raise RuntimeError("PEXELS_API_KEY is missing. Add your Pexels API key under Hugging Face Space Settings → Variables and secrets.")
    seconds = int(duration)
    if seconds < 4 or seconds > 120:
        raise ValueError("Choose a video length from 4 to 120 seconds.")
    orientation = {"16:9": "landscape", "9:16": "portrait", "1:1": "square"}[ratio]
    width, height = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (720, 720)}[ratio]
    count = (seconds + 3) // 4
    scenes = _scenes_from_story(story, count)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    workdir = tempfile.mkdtemp(prefix="pexels_explainer_")
    clip_paths, attributions = [], []
    try:
        for index, scene in enumerate(scenes):
            clip_duration = min(4, seconds - index * 4)
            url, metadata = _search_pexels(scene["search_query"], api_key, orientation)
            source = os.path.join(workdir, f"source_{index:03d}.mp4")
            clip = os.path.join(workdir, f"clip_{index:03d}.mp4")
            _download(url, source)
            _run_ffmpeg([
                "-stream_loop", "-1", "-i", source, "-t", str(clip_duration),
                "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},fps=24,setsar=1,format=yuv420p",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-movflags", "+faststart", clip,
            ])
            clip_paths.append(clip)
            creator = metadata.get("user", {}).get("name", "Pexels contributor")
            page = metadata.get("url", "https://www.pexels.com/videos/")
            attributions.append(f"Scene {index + 1}: {scene['title']} — footage by {creator}: {page}\nSearch: {scene['search_query']}\nNarration: {scene['narration']}")

        concat_file = os.path.join(workdir, "clips.txt")
        with open(concat_file, "w", encoding="utf-8") as handle:
            for clip in clip_paths:
                handle.write(f"file '{clip}'\n")
        silent = os.path.join(workdir, "joined.mp4")
        _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", concat_file, "-c", "copy", "-movflags", "+faststart", silent])

        output = os.path.join(workdir, "pexels_story_video.mp4")
        if narration_audio:
            _run_ffmpeg([
                "-i", silent, "-i", narration_audio, "-map", "0:v:0", "-map", "1:a:0",
                "-af", "apad", "-t", str(seconds), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", output,
            ])
        else:
            _run_ffmpeg(["-i", silent, "-c", "copy", "-movflags", "+faststart", output])
        return output, "\n\n".join(attributions), "\n\n".join(s["narration"] for s in scenes)
    except Exception:
        import shutil
        shutil.rmtree(workdir, ignore_errors=True)
        raise


def add_pexels_tab():
    with gr.Tab("Pexels + Audacity"):
        gr.Markdown(
            "## Turn the stickman story into a stock-footage video\n"
            "Creates a scene-matched MP4 from Pexels footage, with your choice of aspect ratio and runtime. "
            "Use the narration script in Audacity: record or generate a voice track, export it as WAV/MP3, then upload it below to mux it into the MP4. "
            "A Pexels API key is required; stock footage is subject to Pexels' license and API limits."
        )
        story = gr.Textbox(label="Stickman story or voiceover script", lines=10, placeholder="Paste your finished story/script here")
        with gr.Row():
            duration = gr.Slider(4, 60, value=30, step=1, label="Video duration (seconds)")
            ratio = gr.Dropdown(["16:9", "9:16", "1:1"], value="16:9", label="Aspect ratio")
        audio = gr.Audio(label="Optional Audacity narration export (WAV/MP3)", sources=["upload"], type="filepath")
        create = gr.Button("Find Pexels footage and build MP4", variant="primary")
        video = gr.Video(label="Pexels story video", format="mp4")
        narration = gr.Textbox(label="Narration beats (copy into Audacity or a voice tool)", lines=8)
        credits = gr.Textbox(label="Pexels footage credits and scene details", lines=10)

        def run(story_text, length, aspect, audio_path):
            try:
                return build_pexels_video(story_text, length, aspect, audio_path)
            except Exception as exc:
                return None, f"Could not build the video: {exc}", ""

        create.click(run, [story, duration, ratio, audio], [video, credits, narration])
