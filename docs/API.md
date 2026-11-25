# Mentora AI Service: API Reference

Base URL: `http://127.0.0.1:5000` when running locally (the hosted PythonAnywhere demo is currently offline)
All endpoints accept and return JSON. All 8 score keys (`ANX, DEP, STR, SLP, SOC, CDT, SAFE, ENG`) must be present in every `current_scores`.

## Risk levels

| Value | Meaning |
|-------|---------|
| `normal` | No safety concern |
| `elevated` | SAFE score > 0 (passive ideation): show a gentle alert |
| `crisis` | SAFE score >= 5 or active ideation: show the crisis screen |

Risk level comes from the SAFE parameter only, and Python enforces that it is always one of these three values.

## GET /

Health check. Returns `{"status": "ok", "service": "Mentora AI — Journal + Chat"}`.

## POST /analyze

Analyze a journal entry.

```json
{
  "journal_text": "I feel so anxious today, I cannot stop worrying",
  "current_scores": {"ANX": 0, "DEP": 0, "STR": 0, "SLP": 0, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0}
}
```

Response:

```json
{
  "matched_items": [{"parameter": "ANX", "items": [{"id": "ANX2", "intensity_0_3": 2, "match_text": "..."}], "reason": "..."}],
  "deltas": {"ANX": 2, "DEP": 0, "STR": 0, "SLP": 0, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0},
  "new_scores": {"ANX": 2, "DEP": 0, "STR": 0, "SLP": 0, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0},
  "tags": ["worry"],
  "risk_level": "normal",
  "suggested_exercises": [{"id": "Basic_Breathing_1xDay", "parameter": "ANX", "score": 2, "score_range": "0–4"}]
}
```

The backend should save `new_scores` and replace the stored exercises with `suggested_exercises`.

## POST /chat

Score one chat message and generate a reply.

```json
{
  "user_message": "انا تعبانة اوي النهارده",
  "chat_history": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}],
  "current_scores": {"ANX": 3, "DEP": 2, "STR": 4, "SLP": 1, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 1},
  "recent_journals": [{"date": "2026-04-10", "text": "..."}],
  "today_mood": 2,
  "suggested_exercises": [{"id": "Basic_Breathing_1xDay", "parameter": "ANX"}],
  "user_memory": "Long-term memory text from /summarize, or null",
  "user_profile": {"name": "Manar", "preferred_language": null, "gender": "female"}
}
```

| Field | Notes |
|-------|-------|
| `chat_history` | Last 20 messages at most; `[]` for the first message |
| `recent_journals` | Last 5 entries; `[]` if none |
| `today_mood` | Slider value 1–5, or `null` |
| `suggested_exercises` | The user's current exercises (context only); `[]` if none |
| `user_memory` | Memory from `/summarize`, or `null` for new users |
| `user_profile.gender` | `"male"` or `"female"`, used for correct Arabic grammar |
| `user_profile.preferred_language` | `null` = mirror the user's language |

Response:

```json
{
  "response": "Mentora's reply",
  "new_scores": {"ANX": 3, "DEP": 5, "STR": 4, "SLP": 1, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 1},
  "deltas": {"ANX": 0, "DEP": 3, "STR": 0, "SLP": 0, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0},
  "risk_level": "normal",
  "tags": ["fatigue"],
  "suggested_exercises": []
}
```

`suggested_exercises` is always `[]` here; exercises come from `/summarize`.

## POST /summarize

Update the user's memory and get the new exercise plan. The backend calls it when a session ends, or immediately when `/chat` returns `elevated` or `crisis`.

```json
{
  "conversation": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}],
  "existing_memory": null,
  "user_profile": {"name": "Manar", "gender": "female"},
  "final_scores": {"ANX": 5, "DEP": 3, "STR": 4, "SLP": 2, "SOC": 1, "CDT": 2, "SAFE": 0, "ENG": 3}
}
```

Response:

```json
{
  "updated_memory": "Manar is a female user who ... (max ~200 words, third person)",
  "suggested_exercises": [{"id": "Box_Breathing_3min", "parameter": "ANX", "score": 5, "score_range": "5–9"}]
}
```

Store `updated_memory` per user and send it back as `user_memory` in future `/chat` calls.

## Exercise selection rule

For each parameter, the service finds the Sheet2 range that contains the score and returns:

| Range starts at | Exercises returned |
|-----------------|--------------------|
| 0–4 | 1 |
| 5–9 | 2 |
| 10+ | 3 |

## Errors

| Status | Meaning |
|--------|---------|
| 400 | Missing or invalid field (for example `user_message is required`) |
| 500 | Server or OpenAI error (`{"error": "..."}`) |
