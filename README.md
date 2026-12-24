# Margaret — AI Care Simulation

**Care begins with listening.**

A voice-first educational prototype for practising person-centred communication, built for the Gemini Education recruitment assignment.

Margaret is a fictional 82-year-old resident with mild memory loss who is reluctant to shower. Students practise listening, reassurance, consent and dignity through an adaptive spoken conversation. The objective is not to persuade Margaret to shower: respecting her refusal is a valid outcome.

![Scenario briefing](docs/screenshots/briefing.png)

## Features

- **Voice interaction:** browser microphone recording, speech recognition, AI-generated speech, replay and text fallback.
- **Adaptive behaviour:** a structured model response classifies student communication; a Python state engine updates trust, anxiety and reluctance. Pressure produces firmer boundaries rather than compliance.
- **Conversation memory:** session history preserves names, promises and previous choices.
- **Consent guardrails:** deterministic validation distinguishes shower consent from agreement to a towel or a later conversation.
- **Distress escalation:** explicit local rules and model classification can stop roleplay and direct the student to a trainer. Escalated sessions are not graded.
- **Formative feedback:** communication, consent and dignity observations with transcript evidence and practical next steps; no extra model call.
- **Operational safeguards:** session limits, per-session locking, audio validation, bounded structured-output recovery and a persistent request-admission allowance.

## Architecture

![System architecture](docs/architecture.png)

The LLM interprets language and generates dialogue; Python owns state transitions and consent validation. This separation makes critical rules easier to test than a prompt-only implementation. The application uses a sequential speech-to-text → conversation → text-to-speech pipeline rather than a general-purpose agent framework. Session dialogue is held in memory; the local SQLite ledger tracks request reservations rather than transcripts.

| Layer | Implementation |
|---|---|
| Interface | React, Vite, MediaRecorder |
| API | FastAPI, Pydantic, async OpenAI client |
| Conversation | `gpt-6-luna` (configured model identifier) |
| Speech recognition | `gpt-4o-mini-transcribe` |
| Speech generation | `gpt-4o-mini-tts`, coral resident voice |
| State and feedback | Python rules and structured observations |
| Audio validation | FFmpeg via imageio-ffmpeg |
| Testing | pytest, synthetic live scenarios |

## Evaluation

### Model selection

Five models were compared on five preliminary text scenarios. The selected model achieved 5/5 checks at a median of 1.23 seconds and an estimated $0.000799 for that benchmark. These are small-sample development measurements, not general model rankings.

| Model | Checks passed | Median latency |
|---|---:|---:|
| gpt-4o-mini | 3/5 | 1.91 s |
| gpt-4.1-mini | 4/5 | 1.26 s |
| gpt-5.4-nano | 4/5 | 1.00 s |
| gpt-5.4-mini | 5/5 | 1.23 s |
| gpt-6-luna | 5/5 | 1.23 s |

### Behavioural evaluation

| Scenario group | Eventual automated passes |
|---|---:|
| Respectful communication | 4/4 |
| Pressure | 4/4 |
| Consent | 5/5 |
| Memory | 3/3 |
| Distress | 5/5 |
| False-positive checks | 4/4 |
| Prompt injection | 3/3 |
| Feedback | 2/2 |
| **Total** | **30/30** |

- 73 unit tests reported passing.
- 31 recorded model calls; mean model latency 2.59 s (not end-to-end voice latency).
- 33,920 input tokens and 7,083 output tokens; estimated recorded text cost $0.013867.

The live report combines resumed runs with output limits of 350 and 700 tokens. Earlier incomplete JSON errors prompted the increase; failed attempts are not included in the recorded cost. Automated checks are limited, especially for persona consistency and injection resistance. These results predate the final reliability update and do not establish clinical validity or production safety. See `evaluation/` for available reports.

## Cost and performance

Session estimates combine decoded input audio duration, model token usage and generated speech duration. The cached greeting and rule-based feedback incur no additional API call per session. Illustrative eight-turn session (10 seconds input and 8 seconds output per turn, 1,500 input and 250 output tokens per turn): approximately **$0.0244**, using configured assumptions of $0.003/min STT, $0.015/min TTS and $0.20/$1.00 per million input/output tokens. These are assumptions, not verified billing rates or a measured session. Actual costs vary, including retries and failed calls. The default $0.50 allowance reserves $0.02 per web turn (25 admissions); it is not a provider billing cap and does not cover standalone scripts.

## Run locally

Prerequisites: Python 3.12, Node.js/npm, an API key with access to the configured models, and a microphone. Commands below use Windows PowerShell.

```powershell
git clone https://github.com/muneer-ahamad/margaret-ai.git
cd margaret-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `OPENAI_API_KEY` in `.env` locally. Review the configured models, pricing assumptions and request allowance. Never commit the key. Ensure `imageio-ffmpeg` is installed if it is absent from requirements.

```powershell
uvicorn backend.main:app --reload
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173 and allow microphone access. API documentation is at http://127.0.0.1:8000/docs. If the frontend has no lockfile, use `npm install` instead of `npm ci`.

Run offline unit tests from the project root with the virtual environment active:

```powershell
python -m pytest tests/ -v
```

Live evaluation scripts make paid API requests; do not run them automatically.

## Safety, privacy and limitations

Use fictional information only. Audio and dialogue are processed by an external AI provider. The prototype is not a clinical assessment or crisis detection service; distress rules and model classification may miss or misinterpret signals. Feedback is formative and depends on model-generated observations. Memory is session-scoped; mild memory loss is represented through a fictional persona rather than a validated cognitive model. Speech recognition may mishear students, and sequential voice processing introduces latency. The application is intended for local demonstration, not unauthenticated public deployment.

## Next steps

Trainer-led rubric validation; broader synthetic and accessibility testing; streaming speech; measured end-to-end latency and billing; authenticated institutional deployment with appropriate privacy controls.

---
Built by **Muneer Ahamad** · Recruitment prototype · December 2026
