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

Paste a mystery or thriller premise, choose the mood and scene count, and create a downloadable MP4 storyboard animatic.

## Deploy on Render

1. Sign in to Render and choose **New → Blueprint**.
2. Connect this GitHub repository: `francisfas2004-ikiris/AI-video`.
3. Render reads `render.yaml`; review the `ai-video` web service and create it.
4. Add your `GROQ_API_KEY` when prompted (or in the service's **Environment** settings), then deploy.
5. Open the Render URL once the deployment is live.

The API key is configured as a secret and is not stored in this repository. Video generation uses the Groq API for the storyboard and renders an illustrated animatic locally; it is not photorealistic footage.
