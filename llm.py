import os
from dotenv import load_dotenv
load_dotenv()


def generate(prompt, temperature=0.7, max_tokens=2200):
    try:
        from groq import Groq
    except ImportError as exc:
        raise RuntimeError("Groq is not installed.") from exc
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it as an environment secret.")

    client = Groq(api_key=key)
    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL","openai/gpt-oss-20b"),
        messages=[
            {"role":"system","content":"You are a precise mystery-story visual director."},
            {"role":"user","content":prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    result = response.choices[0].message.content
    if not result:
        raise RuntimeError("The model returned no storyboard.")
    return result.strip()
