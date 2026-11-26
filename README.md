# Mentora AI Service

AI microservice behind **Mentora**, a mental health companion mobile app (graduation project, Faculty of Computer Science, El Nahda University).

It turns free text (journal entries and chat messages) into structured psychological scores, replies like a supportive companion, detects crisis risk, and keeps a long-term memory of each user.

**Status:** deployed on PythonAnywhere during development and the graduation project; the demo instance is currently offline. You can run it locally in a couple of minutes (see [Run locally](#run-locally)).

## What it does

| Endpoint | Purpose |
|----------|---------|
| `POST /analyze` | Scores a journal entry on 8 parameters, returns tags, risk level, and suggested exercises |
| `POST /chat` | Scores the message in real time and generates a context-aware reply (scores, recent journals, mood, memory, chat history) |
| `POST /summarize` | Updates the user's long-term memory and returns suggested exercises when a session ends or a risk alert triggers |

Highlights:

- **Multilingual input**: Arabic, Egyptian dialect, Franco-Arabic (Arabizi), English, typos, and emojis
- **Clinically grounded scoring**: 8 parameter sheets built on PHQ-9, GAD-7, PSS, ISI, UCLA Loneliness Scale, and CBT frameworks
- **Crisis detection**: separates real suicidal ideation (even when hidden behind jokes) from technical language such as "kill the process"; risk level is `normal`, `elevated`, or `crisis`
- **Recovery detection**: positive recovery items lower the bad scores (or raise the healthy ones) when the user clearly improves
- **Stepped exercise recommendation**: 1 / 2 / 3 exercises depending on severity, driven by score ranges in the sheets
- **Gender-aware Arabic replies** and language mirroring
- **Long-term memory**: a short third-person profile rebuilt after each conversation

## Example outputs

Real responses from the service (trimmed).

**Journal entry** (`POST /analyze`, all scores start at 0):

```json
// input
{"journal_text": "I feel so anxious today, I cannot stop worrying about everything"}

// output
{
  "matched_items": [{"parameter": "ANX", "items": [{"id": "ANX2", "intensity_0_3": 2, "match_text": "I cannot stop worrying about everything"}]}],
  "deltas": {"ANX": 2, "...": 0},
  "new_scores": {"ANX": 2, "...": 0},
  "tags": ["worry"],
  "risk_level": "normal",
  "suggested_exercises": [{"id": "Basic_Breathing_1xDay", "parameter": "ANX", "score": 2, "score_range": "0–4"}]
}
```

**Recovery** (scores go *down* when the user clearly improves; starting ANX = 8, ENG = 1):

```json
// input
{"journal_text": "I tried the breathing exercise today and it really helped me calm down. I feel much better and less anxious than before."}

// output
{
  "matched_items": [
    {"parameter": "ANX", "items": [
      {"id": "ANX_P2", "intensity_0_3": -2, "match_text": "less anxious"},
      {"id": "ANX_P3", "intensity_0_3": -1, "match_text": "breathing exercise helped me calm down"}]},
    {"parameter": "ENG", "items": [{"id": "ENG8", "intensity_0_3": 2, "match_text": "breathing exercise helped me calm down"}]}
  ],
  "deltas": {"ANX": -3, "ENG": 2, "...": 0},
  "new_scores": {"ANX": 5, "ENG": 3, "...": 0},
  "suggested_exercises": [{"id": "Box_Breathing_3min", "parameter": "ANX", "score": 5, "score_range": "5–9"}, "..."]
}
```

As the ANX score drops from the 10–14 range into 5–9, the suggested exercises automatically become lighter.

## The 8 parameters

| Code | Meaning | Direction |
|------|---------|-----------|
| ANX | Anxiety and worry | Higher = worse |
| DEP | Depression and low mood | Higher = worse |
| STR | Stress and pressure | Higher = worse |
| CDT | Cognitive distortions | Higher = worse |
| SAFE | Safety / self-harm risk | Higher = worse |
| SLP | Sleep and energy | Higher = healthier |
| SOC | Social connection | Higher = healthier |
| ENG | Engagement with healthy habits | Higher = healthier |

## Architecture

```
React Native app --> ASP.NET Core backend --> Flask AI service (this repo) --> OpenAI GPT-4o-mini
                                                     |
                                       8 Excel parameter sheets (data/)
```

This is a **prompt-based LLM system**, not an agentic one: one structured-JSON scoring call per message, a second call for the chat reply, and deterministic Python post-processing (risk-level enforcement, score clamping, exercise mapping from the sheet ranges). The backend owns persistence (scores, chat history, memory) and sends the full context with every request, so the service itself is stateless.

## Project structure

```
app.py                 Flask app (all endpoints and prompts)
wsgi.py.example        WSGI template for PythonAnywhere (copy to wsgi.py)
requirements.txt
data/                  8 Excel parameter sheets (Sheet1 = scoring items, Sheet2 = exercise ranges)
docs/
  API.md               Request/response reference
  DEPLOYMENT.md        PythonAnywhere deployment guide
  CRISIS_MANAGEMENT_PATH.md
  ONBOARDING_ASSESSMENT.md
```

## Run locally

Requires Python 3.9+ and your own OpenAI API key (the service calls `gpt-4o-mini`).

```bash
git clone https://github.com/osamaemad365/Mentora-ai-service.git
cd Mentora-ai-service
pip install -r requirements.txt
```

Set your key, then start the server:

```bash
# macOS / Linux
export OPENAI_API_KEY="your-key"

# Windows (cmd)
set OPENAI_API_KEY=your-key

# Windows (PowerShell)
$env:OPENAI_API_KEY="your-key"

python app.py
```

Then open `http://127.0.0.1:5000/` for the health check, and try an analysis:

```bash
curl -X POST http://127.0.0.1:5000/analyze \
  -H "Content-Type: application/json" \
  -d '{"journal_text": "I feel so anxious today, I cannot stop worrying about everything",
       "current_scores": {"ANX":0,"DEP":0,"STR":0,"SLP":0,"SOC":0,"CDT":0,"SAFE":0,"ENG":0}}'
```

On Windows cmd, put the `curl` command on one line, or use Postman.

See [`docs/API.md`](docs/API.md) for all request and response formats and [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for deployment.

## Known limitations

- Scoring depends on GPT-4o-mini: heavily misspelled Arabic death-wish phrases can occasionally be missed
- Recovery statements are matched conservatively, so vague positives ("I'm fine") do not lower scores
- Exercise selection is rule-based from the sheets; filtering out already-completed exercises is planned

## Roadmap

- Post-crisis monitoring mode and strict SAFE recovery validation (see `docs/CRISIS_MANAGEMENT_PATH.md`)
- `completed_exercises` filtering so users get fresh exercises
- Context-aware exercise selection by the LLM
- Smart-home / IoT integration

## Author

AI Engineer on the Mentora graduation project. I designed and built this service end to end: the scoring engine, prompts, parameter-sheet integration, chatbot, memory, crisis logic, exercise mapping, and deployment.

## Disclaimer

Mentora is a supportive companion, not a medical device, and does not replace professional care. If you are in crisis, contact local emergency services or a crisis line.
