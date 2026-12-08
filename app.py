import json
import os
import tempfile
import textwrap
import zlib

import gradio as gr
import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from llm import generate
from stickman_engine import add_stickman_tab

WIDTH, HEIGHT = 960, 540
FPS = 12


def get_storyboard(fiction, scene_count, mood):
    if not fiction or not fiction.strip():
        raise ValueError("Paste a story, premise, or fiction prompt first.")

    prompt = f'''Create an exact JSON array of {scene_count} cinematic storyboard scenes.
Return only valid JSON. Every item must have string fields: title, visual, narration.
Preserve the source fiction and mystery; do not invent a conclusion or resolve the twist.
Visual mood: {mood}
Each narration must be 1-2 short sentences suitable for a teaser.

FICTION:
{fiction}'''
    result = generate(prompt, temperature=0.7, max_tokens=2200)
    start = result.find("[")
    end = result.rfind("]")
    if start < 0 or end < start:
        raise RuntimeError("The model did not return a usable storyboard.")

    scenes = json.loads(result[start:end + 1])
    if not isinstance(scenes, list) or len(scenes) != scene_count:
        raise RuntimeError("The model returned an incomplete storyboard.")

    cleaned = []
    for scene in scenes:
        cleaned.append({
            "title": str(scene.get("title", "The Clue"))[:80],
            "visual": str(scene.get("visual", "A shadowed mystery scene"))[:400],
            "narration": str(scene.get("narration", "The truth is closer than it seems."))[:500],
        })
    return cleaned


def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def scene_card(scene, index):
    seed = zlib.crc32((scene["visual"] + str(index)).encode())
    palettes = [
        ((10, 20, 38), (35, 64, 78), (184, 92, 72)),
        ((23, 16, 34), (72, 38, 58), (222, 151, 89)),
        ((9, 31, 40), (31, 72, 72), (188, 184, 128)),
    ]
    top, bottom, accent = palettes[seed % len(palettes)]

    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = image.load()
    for y in range(HEIGHT):
        t = y / HEIGHT
        color = tuple(int(top[c] * (1-t) + bottom[c] * t) for c in range(3))
        for x in range(WIDTH):
            pixels[x, y] = color

    draw = ImageDraw.Draw(image, "RGBA")
    light_x = 620 + seed % 190
    draw.ellipse((light_x-46, 88, light_x+46, 180), fill=(*accent, 180))

    for layer in range(2):
        baseline = 330 + layer * 50
        x = -20
        while x < WIDTH:
            h = 70 + ((seed >> (x % 16)) + x * 7 + layer * 19) % 170
            w = 55 + (x * 3 + seed) % 80
            draw.rectangle((x, baseline-h, x+w, HEIGHT), fill=(8, 12, 20, 150 if layer == 0 else 205))
            x += w - 7

    figure_x = 190 + seed % 250
    draw.ellipse((figure_x-19, 300, figure_x+19, 340), fill=(5, 8, 12, 255))
    draw.polygon([(figure_x-25,338),(figure_x+25,338),(figure_x+42,470),(figure_x-40,470)], fill=(5,8,12,255))

    for n in range(65):
        x = (n*137 + seed) % WIDTH
        y = (n*83 + seed//7) % HEIGHT
        draw.line((x,y,x-8,y+22), fill=(210,220,230,45), width=1)

    draw.rectangle((0,378,WIDTH,HEIGHT), fill=(3,7,12,205))
    draw.text((48,398), scene["title"], font=font(28, True), fill=(245,239,223,255))
    caption = " ".join(textwrap.wrap(scene["narration"], width=88)[:2])
    draw.multiline_text((48,442), caption, font=font(19), fill=(225,228,230,255), spacing=5)
    draw.text((WIDTH-70,30), f"{index+1:02d}", font=font(18, True), fill=(*accent,230))
    return image


def create_video(fiction, scene_count, mood):
    scenes = get_storyboard(fiction, int(scene_count), mood)
    cards = [scene_card(scene, i) for i, scene in enumerate(scenes)]

    fd, path = tempfile.mkstemp(prefix="ai_video_mystery_", suffix=".mp4")
    os.close(fd)
    frames_per_scene = FPS * 4

    with imageio.get_writer(path, fps=FPS, codec="libx264", quality=7,
                           macro_block_size=16, ffmpeg_log_level="error") as writer:
        for card in cards:
            for frame_no in range(frames_per_scene):
                scale = 1.0 + 0.045*(frame_no/max(1,frames_per_scene-1))
                w, h = int(WIDTH*scale), int(HEIGHT*scale)
                zoomed = card.resize((w,h), Image.Resampling.LANCZOS)
                left, top = (w-WIDTH)//2, (h-HEIGHT)//2
                frame = zoomed.crop((left,top,left+WIDTH,top+HEIGHT))
                writer.append_data(np.asarray(frame,dtype=np.uint8))

    storyboard = "\n\n".join(
        f"{i+1}. {s['title']}\nVisual: {s['visual']}\nNarration: {s['narration']}"
        for i,s in enumerate(scenes)
    )
    return path, storyboard


with gr.Blocks(title="AI Video") as demo:
    gr.Markdown("# AI Video\nCreate a downloadable mystery/thriller MP4 animatic from fiction.")
    with gr.Tab("Mystery Video"):
        fiction = gr.Textbox(label="Fiction or premise", lines=12)
        with gr.Row():
            scenes = gr.Slider(3,8,value=5,step=1,label="Scene count")
            mood = gr.Dropdown(["Rainy neo-noir","Gothic suspense","Small-town mystery","Cold psychological thriller","Vintage detective film"],value="Rainy neo-noir")
        button = gr.Button("Create mystery video",variant="primary")
        video = gr.Video(label="Mystery video",format="mp4")
        storyboard = gr.Textbox(label="Storyboard",lines=12)

        def run(fiction_text, scene_count, mood_name):
            try:
                return create_video(fiction_text, scene_count, mood_name)
            except Exception as exc:
                return None, f"Error: {exc}"

        button.click(run,[fiction,scenes,mood],[video,storyboard])

    add_stickman_tab()

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", "7860")))
