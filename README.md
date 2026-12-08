---
title: AI Video
emoji: 🎬
colorFrom: red
colorTo: purple
sdk: gradio
sdk_version: 5.0.0
app_file: app.py
python_version: 3.11
---

# AI Video

Create a mystery animatic, generate Stickman Explainer Engine production prompts, or assemble story-matched Pexels stock footage into an MP4. The **Pexels + Audacity** tab turns a pasted story/script into short scene queries, searches Pexels, and renders the selected footage into one MP4. Record narration in Audacity and upload a WAV/MP3 export to combine it with the video; narration text is also returned for editing.

## Hugging Face Space setup

Add `GROQ_API_KEY` and `PEXELS_API_KEY` under Space **Settings → Variables and secrets**. Keep both keys secret. Pexels footage search and downloads are subject to Pexels' API limits and license. The app includes source credits for each selected clip.

## Render deployment

Connect this repository as a Render Blueprint, set both API keys as secrets, and deploy. Existing Mystery Video and Stickman Explainer Engine tabs remain available.
