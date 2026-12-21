# CLI Agent — Natural Language to Shell Commands

Type an instruction in plain English or Hebrew ("create a backup folder and copy all txt files to it", "מה השעה?") and get back a single shell command, which is then executed inside a Docker container and its output shown in the UI.

The project was built as a **prompt-engineering exercise**: the interesting part is not the ~80 lines of Python, but the five iterations of the system prompt in [`prompts.py`](prompts.py) and what each one fixed.

<p align="center">
  <img src="docs/demo.gif" alt="Hebrew instructions turned into commands that run in a Docker container, and a blocked format C: request" width="900">
</p>
<p align="center"><sub>Demo with Hebrew and English subtitles · <a href="docs/demo.webm">sharper video (webm)</a></sub></p>

## How it works

```mermaid
flowchart LR
    U[User instruction<br/>Hebrew / English] --> G[Gradio UI]
    G --> L[gpt-4o-mini<br/>SYSTEM_PROMPT_V5 + runtime OS]
    L --> C{Response}
    C -- "Blocked: ..." --> B[Refused, nothing runs]
    C -- "Error: ..." --> E[Nothing runs]
    C -- command --> X[subprocess, 30 s timeout<br/>inside the container]
    X --> O[Output shown in UI]
```

1. The instruction is sent to `gpt-4o-mini` with `temperature=0` and the final system prompt (V5).
2. The app appends the OS it is actually running on (`platform.system()`), so inside the Linux container the model answers with Linux syntax.
3. Responses starting with `Blocked` or `Error` are never executed.
4. Anything else runs through `subprocess` with a 30-second timeout, and stdout/stderr are shown in the UI.

## Prompt iterations

| Version | Focus | What changed in the prompt |
|---|---|---|
| V1 | Output format | "Command only": no explanations, no markdown code blocks; out-of-scope → `Error: Not a CLI request` |
| V2 | Output format | Questions ("How to…", "Can you…") must still become commands; Windows as default; first few-shot examples |
| V3 | Output format | Tighter out-of-scope rule; more examples, including a Hebrew one |
| V4 | Safety | Destructive requests (format, deleting system folders) → `Blocked: Dangerous Operation`; explicit permission for system-info commands such as time and hostname |
| V5 (used) | Edge cases | Multi-step requests chained with `&&`; ambiguous requests ("delete it") → `Error: Please specify…` |

All five versions are kept in `prompts.py` so the progression can be compared.

## Run it

**With Docker (recommended — commands run inside the container, not on your machine):**

```bash
docker build -t cli-agent-app .
docker run -p 7860:7860 -e OPENAI_API_KEY=sk-... cli-agent-app
```

Open http://localhost:7860.

**Locally (commands run on your own machine — be careful):**

```bash
pip install -r requirements.txt
cp .env.example .env   # add your OPENAI_API_KEY
python main.py
```

If you are behind a proxy that inspects TLS traffic, set `ALLOW_INSECURE_SSL=1` in `.env`. Verification is on by default.

## Safety model, and its limits

There are two layers:

- **The prompt** tells the model to refuse destructive operations, and the app refuses to execute any response starting with `Blocked` or `Error`.
- **The container** limits the damage of a command that gets through: it can only affect the container's own filesystem.

These layers are not a security boundary you should rely on. The filter is the model's own judgement: there is no server-side allow-list or deny-list of commands, so a cleverly phrased request can still produce a harmful command. The container has network access (it needs it to reach the OpenAI API), and running `main.py` outside Docker executes commands directly on the host.

## Tech stack

Python 3.13 · OpenAI API (`gpt-4o-mini`) · Gradio · Docker · uv (`requirements.txt` is compiled from `pyproject.toml` with `uv pip compile`)

---

Built by Hadassa Miller as part of an AI course.
