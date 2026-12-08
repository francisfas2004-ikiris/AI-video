# Stickman Explainer Engine on Hugging Face Spaces

The **Stickman Explainer Engine** is available as a tab in this Gradio Space. It generates a step-by-step production package: ten real-story ideas, an aspect-ratio-locked character-sheet prompt, a duration-matched voiceover, one animation prompt per scene, and an optional 16:9 thumbnail prompt. It generates prompts for a video model; it does not itself render generated animation clips.

## Run or deploy

This repository is configured as a Gradio Hugging Face Space. Set `GROQ_API_KEY` in the Space's **Settings → Variables and secrets** (as a secret) to enable script and prompt generation. Then open the **Stickman Explainer Engine** tab and use **Continue** to move through the workflow. The ideas list appears immediately. Choose a suggested real event or enter a custom topic, select an aspect ratio, then enter a video duration. Scene count is calculated as `ceil(duration / 4)`; the final scene uses the remaining seconds.

The ten starter ideas are fixed, broadly documented events. Model-generated scripts are instructed to avoid unsupported claims, but factual details should be independently checked before publication. Narration includes names and facts; visual prompts keep people and places generic and avoid depictions of harm.

The existing **Mystery Video** tab remains available and renders its own illustrated animatic MP4.
