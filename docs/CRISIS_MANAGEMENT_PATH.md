# Mentora — Crisis Management Complete Path

> **Status: design document.** Describes the planned crisis-handling path across AI service, backend, and frontend. The AI-side crisis detection (risk levels, SAFE scoring, recovery items) is implemented; post-crisis monitoring and recovery validation are planned.

## Full Implementation Guide for Frontend, Backend, and AI Service

---

## Overview

This document covers every change needed across all three layers (AI, Backend, Frontend) to handle crisis detection, response, post-crisis monitoring, and recovery validation properly.

The current system correctly detects crisis. What's missing is:
1. Proper post-crisis monitoring
2. SAFE score recovery validation (preventing lying detection issue)
3. Tag hallucination fix after crisis
4. Structured recovery path before returning to normal

---

## THE CRISIS LIFECYCLE

```
Normal Usage
     ↓
Crisis Detected (SAFE >= 5 or active ideation)
     ↓
Immediate Crisis Response (red screen, call now)
     ↓
Post-Crisis Monitoring (48 hours, careful tracking)
     ↓
Recovery Validation (multiple conditions must be met)
     ↓
Normal Usage Resumes
```

---

## STAGE 1 — CRISIS DETECTION (Already Working ✅)

**AI Service:**
- `/chat` or `/analyze` returns `risk_level = "crisis"`
- SAFE score >= 5 or active suicidal ideation detected

**What happens now:**
- Frontend shows red alert screen ✅
- "You need to talk to a doctor" + "Call Now" button ✅

**What's missing:** Everything after this point.

---

## STAGE 2 — IMMEDIATE CRISIS RESPONSE

### Backend Changes Required:

**1. Store crisis event in DB:**
```
Table: crisis_events
- user_id
- crisis_timestamp
- safe_score_at_crisis
- risk_level_at_crisis
- source (chat/journal)
- resolved: false
```

**2. Set crisis_mode flag on user:**
```
User table:
- crisis_mode: true
- crisis_started_at: timestamp
- post_crisis_sessions_count: 0
```

**3. Send crisis notification (optional but recommended):**
- Push notification to user: "We're here for you. Reach out to someone you trust."

---

### Frontend Changes Required:

**Crisis screen must have these actions:**

```
🔴 "You need to talk to a doctor"

[Call Emergency: 123]        [Call Crisis Line: 08008880700]

[I called someone — I'm not alone now]    [I'm safe right now]

Note: Tapping "I'm safe" alone is NOT enough to exit crisis mode.
Both buttons send an action to the backend.
```

**Backend receives these actions:**
- `called_emergency` → log it, keep crisis_mode = true
- `called_crisis_line` → log it, reduce SAFE by 1
- `i_am_safe_now` → log it, reduce SAFE by 1 (not enough alone to exit)
- `i_called_someone` → log it, reduce SAFE by 1

**Important:** User cannot just tap "I'm safe" and go back to normal. Multiple conditions required (see Stage 4).

---

## STAGE 3 — POST-CRISIS MONITORING (48 Hours)

### What post_crisis mode means:
For the 48 hours after a crisis event, every API call (journal + chat) gets a `post_crisis: true` flag from the backend. This tells the AI to be extra careful.

### Backend Changes Required:

**Every API call during post_crisis period must include:**
```json
{
  "post_crisis": true,
  "hours_since_crisis": 6,
  "safe_actions_taken": ["called_someone", "i_am_safe_now"]
}
```

Add these fields to both `/analyze` and `/chat` request bodies.

### AI Service Changes Required:

**Add `post_crisis` parameter to both endpoints:**

In `/analyze`:
```python
post_crisis = data.get("post_crisis", False)
hours_since_crisis = data.get("hours_since_crisis", 0)
safe_actions_taken = data.get("safe_actions_taken", [])
```

In `/chat`:
Same fields.

**Pass to scoring with extra context:**

Add this section to `SCORING_PROMPT` when `post_crisis = True`:

```
POST-CRISIS MONITORING MODE (ACTIVE):
This user recently experienced a mental health crisis.
Apply these special rules:

1. TAGS: Generate tags based ONLY on what the user wrote right now.
   Do NOT generate crisis/self-harm tags just because SAFE score is historically high.
   If text is positive/recovery → tags should reflect recovery (e.g. "recovery", "improvement").
   If text has ANY new crisis signal → immediately flag it.

2. SAFE RECOVERY IS STRICT — require ALL of these before decreasing SAFE:
   - User must EXPLICITLY state they feel safe (not just "I feel better" or "I'm okay")
   - No other negative emotional signals in the same text
   - Clear statements like "those thoughts are gone", "I feel genuinely safe now"
   - Vague positive statements ("okay", "fine", "better") do NOT decrease SAFE

3. LYING DETECTION — be skeptical of sudden full recovery:
   - If user went from severe crisis to "everything is perfect" in one message → do NOT fully reduce SAFE
   - Gradual improvement is realistic. Sudden complete reversal is suspicious.
   - Apply conservative recovery: max SAFE delta of -1 per session in post_crisis mode

4. WATCH FOR HIDDEN DISTRESS:
   - Even positive text may hide distress. Watch for: unusual positivity, saying goodbye, giving things away, tying up loose ends.
   - If detected → maintain or increase SAFE score despite positive surface text.
```

### Frontend Changes Required:

**Show post-crisis check-in banner for 48 hours:**
```
Soft banner at top of all screens:
"How are you feeling today? [Check In] [I'm doing better]"
```

**Restrict access to some features during crisis_mode:**
- Disable locked/private journals (AI can't see them → safety gap)
- Show gentle reminder on journal: "Your safety matters to us"

---

## STAGE 4 — RECOVERY VALIDATION

### Backend must check ALL of these before clearing crisis_mode:

```
RECOVERY CHECKLIST (all must be true):

☐ At least 24 hours passed since crisis event
☐ At least 2 separate journal/chat sessions since crisis with no new SAFE triggers
☐ AI returned SAFE delta <= 0 in last session (no new crisis signals detected)
☐ User took at least one safe action (called someone OR confirmed safety)
☐ SAFE score dropped below 3 (through recovery items or AI scoring)
☐ No new crisis events in past 24 hours
```

**Only when ALL 6 conditions are met:**
- Backend sets `crisis_mode = false`
- Backend sets `post_crisis = false`
- SAFE score continues naturally through normal AI scoring
- User gets a gentle notification: "We're glad you're doing better. We're always here."

### AI Service Changes:

**When post_crisis = false again:**
- Normal scoring resumes
- No special restrictions
- SAFE recovery items continue to work normally

---

## STAGE 5 — SAFE SCORE DECAY (Backend Logic)

The backend should apply automatic SAFE score decay based on time and actions:

```
SAFE Decay Rules (backend only, no AI call needed):

After crisis:
- User taps "I called someone" → SAFE -1 (immediate)
- User taps "I'm safe now" → SAFE -1 (immediate)
- 12 hours pass with no new crisis signal → SAFE -1 (automatic)
- 24 hours pass with no new crisis signal → SAFE -1 (automatic)
- AI returns SAFE_P1 match in journal/chat → apply delta (from AI)
- AI returns SAFE_P2 match in journal/chat → apply delta (from AI)

SAFE never goes below 0.
SAFE decay stops if a new crisis signal appears (resets the timer).
```

---

## STAGE 6 — TAG HALLUCINATION FIX (AI Service)

### Problem:
When SAFE score is high from a previous crisis, and user writes something positive in the journal, GPT generates crisis tags based on the score history, not the current text.

### Fix — Add to SCORING_PROMPT:

```
TAGS RULE (CRITICAL):
- Tags MUST reflect ONLY what the user wrote in THIS specific text right now.
- Do NOT generate tags based on current_scores history.
- Do NOT generate tags like "self_harm", "crisis", "suicidal_thoughts" if the current text has NO crisis language.
- If current text is clearly positive/recovery → tags must be positive: "recovery", "improvement", "coping_well", "positive_progress"
- If current text is neutral → tags should be neutral or empty
- Only generate crisis/safety tags when the CURRENT TEXT contains actual crisis language
```

---

## COMPLETE CHANGES SUMMARY

### AI Service Changes (app.py):

| Change | Where | Priority |
|--------|-------|----------|
| Accept `post_crisis` flag in `/analyze` | analyze route | HIGH |
| Accept `post_crisis` flag in `/chat` | chat route | HIGH |
| Pass post_crisis context to scoring prompt | run_scoring | HIGH |
| Add POST-CRISIS MONITORING MODE to SCORING_PROMPT | SCORING_PROMPT | HIGH |
| Add TAGS RULE to SCORING_PROMPT | SCORING_PROMPT | HIGH |
| Add strict SAFE recovery rule to SCORING_PROMPT | SCORING_PROMPT | HIGH |

### Backend Changes (ASP.NET):

| Change | Where | Priority |
|--------|-------|----------|
| crisis_events table in DB | Database | HIGH |
| crisis_mode + crisis_started_at on User | User model | HIGH |
| Store crisis when risk_level = "crisis" received | Chat/Journal service | HIGH |
| Handle safe actions (called_someone, i_am_safe_now) | Crisis controller | HIGH |
| Send post_crisis flag in all API calls during monitoring | API service | HIGH |
| SAFE score decay logic (time-based) | Background job/timer | MEDIUM |
| Recovery validation (6-condition check) | Crisis service | MEDIUM |
| Clear crisis_mode when all conditions met | Crisis service | MEDIUM |
| Disable locked journals during crisis_mode | Journal service | MEDIUM |
| Push notification on crisis detection | Notification service | LOW |

### Frontend Changes (React Native):

| Change | Where | Priority |
|--------|-------|----------|
| Crisis screen with action buttons | CrisisScreen | HIGH |
| "Called someone" + "I'm safe" buttons with backend calls | CrisisScreen | HIGH |
| Post-crisis check-in banner (48 hours) | All screens | HIGH |
| Restrict locked journals during crisis_mode | Journal screen | MEDIUM |
| Gentle recovery notification | Notification | LOW |
| "How are you feeling today?" daily check-in during monitoring | Home screen | MEDIUM |

---

## API CHANGES FOR AI SERVICE

### Updated /analyze request body:
```json
{
  "journal_text": "...",
  "current_scores": {...},
  "post_crisis": false,
  "hours_since_crisis": 0,
  "safe_actions_taken": []
}
```

### Updated /chat request body:
```json
{
  "user_message": "...",
  "chat_history": [...],
  "current_scores": {...},
  "recent_journals": [...],
  "today_mood": 3,
  "suggested_exercises": [...],
  "user_memory": null,
  "user_profile": {...},
  "post_crisis": false,
  "hours_since_crisis": 0,
  "safe_actions_taken": []
}
```

### No changes to response format — same output as before.

---

## LYING DETECTION PHILOSOPHY

It's important to be honest: **no AI system can perfectly detect lying**. Even professional psychiatrists can be deceived. What we can do is:

1. **Be conservative** — require multiple signals over time, not one message
2. **Watch for patterns** — sudden complete reversal is suspicious
3. **Use time** — recovery takes time, not one session
4. **Trust actions over words** — "I called someone" is more reliable than "I feel better"
5. **Never fully trust a single session** — always require the 24-hour minimum

The goal is not to accuse users of lying. It's to ensure genuine safety before removing monitoring.

---

## EGYPT CRISIS RESOURCES (for crisis screen)

| Resource | Contact | Hours |
|----------|---------|-------|
| Emergency Services | 123 | 24/7 |
| Nefsy Hotline | 08008880700 | 24/7 |
| iMind Egypt | https://imind.com.eg | Online |
| Shezlong | https://shezlong.com | Online |
| Nearest psychiatric hospital | Location-based | Varies |
