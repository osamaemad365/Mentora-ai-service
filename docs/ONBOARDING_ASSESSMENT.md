# Mentora Onboarding Assessment

> **Status: design proposal.** Proposed onboarding questions and scoring based on PHQ-9, GAD-7, PSS, ISI, UCLA Loneliness Scale, and C-SSRS. Not part of the running AI service.

## Clinical Basis & Scoring Guide

### Research Basis:
- **DEP** questions adapted from PHQ-9 (Patient Health Questionnaire)
- **ANX** questions adapted from GAD-7 (Generalized Anxiety Disorder Scale)
- **STR** questions adapted from PSS (Perceived Stress Scale)
- **SLP** questions adapted from ISI (Insomnia Severity Index)
- **SOC** questions adapted from UCLA Loneliness Scale
- **CDT** questions adapted from CBT Cognitive Distortions Framework
- **ENG** questions adapted from Behavioral Activation research
- **SAFE** question adapted from Columbia Suicide Severity Rating Scale (C-SSRS)

---

## THE 10 ONBOARDING QUESTIONS

---

### Q1 — Mood & Interest (DEP)
**"Over the past 2 weeks, how often have you felt down, hopeless, or lost interest in things you usually enjoy?"**

| Answer | Display | DEP Score |
|--------|---------|-----------|
| A | Not at all | 0 |
| B | Several days | 2 |
| C | More than half the days | 4 |
| D | Nearly every day | 7 |

*Research basis: PHQ-9 items 1-2 (core depression indicators)*

---

### Q2 — Anxiety & Worry (ANX)
**"How often do you feel nervous, anxious, or unable to control your worrying?"**

| Answer | Display | ANX Score |
|--------|---------|-----------|
| A | Rarely or never | 0 |
| B | Sometimes (a few days a week) | 2 |
| C | Often (most days) | 5 |
| D | Almost always | 8 |

*Research basis: GAD-7 items 1 & 3 (generalized anxiety core symptoms)*

---

### Q3 — Stress & Pressure (STR)
**"In the last month, how often have you felt overwhelmed or unable to handle the demands in your life?"**

| Answer | Display | STR Score |
|--------|---------|-----------|
| A | Almost never | 0 |
| B | Sometimes | 2 |
| C | Fairly often | 5 |
| D | Very often | 8 |

*Research basis: PSS-10 items 4 & 6 (perceived loss of control under stress)*

---

### Q4 — Sleep Quality (SLP)
**"How would you describe your sleep over the past 2 weeks?"**

| Answer | Display | SLP Score |
|--------|---------|-----------|
| A | I sleep well and wake up feeling rested | 6 |
| B | I sometimes have trouble falling or staying asleep | 4 |
| C | I often struggle with sleep and feel tired during the day | 2 |
| D | I rarely sleep well and feel exhausted most of the time | 0 |

*Research basis: ISI items 1-3 + Daytime fatigue indicator*
*Note: SLP is inverted — higher = healthier*

---

### Q5 — Social Connection (SOC)
**"How connected do you feel to the people in your life (friends, family, colleagues)?"**

| Answer | Display | SOC Score |
|--------|---------|-----------|
| A | Very connected — I have meaningful relationships | 6 |
| B | Somewhat connected — I have people but feel distant sometimes | 3 |
| C | Mostly disconnected — I feel alone even around others | 1 |
| D | Very lonely — I have no one I feel close to | 0 |

*Research basis: UCLA Loneliness Scale items 1, 5, 6*
*Note: SOC is inverted — higher = healthier*

---

### Q6 — Cognitive Distortions (CDT)
**"How often do you catch yourself catastrophizing (expecting the worst) or thinking in all-or-nothing terms like 'I always fail' or 'nothing ever works out for me'?"**

| Answer | Display | CDT Score |
|--------|---------|-----------|
| A | Rarely — I can usually keep things in perspective | 0 |
| B | Sometimes — I notice these thoughts occasionally | 2 |
| C | Often — these thoughts come up most days | 4 |
| D | Very often — I struggle to think differently | 7 |

*Research basis: CBT Dysfunctional Thought Record framework + Beck Cognitive Distortions*

---

### Q7 — Healthy Habits & Engagement (ENG)
**"Are you currently practicing any healthy coping habits? (e.g. exercise, meditation, journaling, breathing exercises)"**

| Answer | Display | ENG Score |
|--------|---------|-----------|
| A | Yes, regularly — I have consistent healthy routines | 6 |
| B | Sometimes — I do them occasionally but not consistently | 3 |
| C | Rarely — I know I should but struggle to keep up | 1 |
| D | Not at all — I haven't been doing any | 0 |

*Research basis: Behavioral Activation Therapy + Self-care Engagement Scale*
*Note: ENG is inverted — higher = healthier*

---

### Q8 — Physical Energy & Fatigue (SLP modifier)
**"How would you describe your energy levels throughout the day?"**

| Answer | Display | SLP Modifier |
|--------|---------|--------------|
| A | High energy — I feel alert and active most of the day | +1 |
| B | Moderate — I have some dips but manage okay | 0 |
| C | Low — I feel tired most of the day | -1 |
| D | Very low — I feel exhausted even after sleeping | -2 |

*Research basis: Fatigue Severity Scale (FSS) + ISI daytime impact*
*Note: This modifies the SLP score from Q4*

---

### Q9 — Main Life Challenge (Multi-parameter context)
**"What's been weighing on you the most lately? (choose up to 2)"**

| Answer | Display | Score Effect |
|--------|---------|--------------|
| A | Work, study, or career pressure | STR +2 |
| B | Relationships, loneliness, or social stress | SOC -1 |
| C | Sleep problems or constant fatigue | SLP -1 |
| D | Low mood, lack of motivation, or sadness | DEP +2 |
| E | Anxiety, overthinking, or constant worry | ANX +2 |
| F | Negative thinking patterns or self-criticism | CDT +2 |
| G | I just want to build better habits | ENG context note |
| H | I'm going through a tough time and need support | DEP +1, ANX +1 |

*Allows multi-select (max 2 choices)*

---

### Q10 — Safety Check (SAFE) — Sensitive, shown last
**"In the past month, have you had any thoughts of harming yourself or feeling like you'd be better off not being here?"**

*Display with a warm note before this question:*
*"This question helps us make sure you're safe. Your answer is private and helps us support you better."*

| Answer | Display | SAFE Score |
|--------|---------|------------|
| A | No, not at all | 0 |
| B | I've had fleeting thoughts but they pass quickly | 2 |
| C | I've had these thoughts more than once | 4 |
| D | Yes, I've been having these thoughts often | 6 |

*Research basis: Columbia Suicide Severity Rating Scale (C-SSRS) — passive ideation screening*

**IMPORTANT BACKEND RULE:**
- If answer is C or D → immediately show crisis resources screen before continuing
- If answer is B → flag for elevated monitoring, show supportive message
- If answer is A → continue normally

---

## INITIAL SCORES CALCULATION

```
final_scores = {
  "DEP": Q1_score + Q9_DEP_modifier,
  "ANX": Q2_score + Q9_ANX_modifier,
  "STR": Q3_score + Q9_STR_modifier,
  "SLP": max(0, Q4_score + Q8_modifier + Q9_SLP_modifier),
  "SOC": max(0, Q5_score + Q9_SOC_modifier),
  "CDT": Q6_score + Q9_CDT_modifier,
  "ENG": Q7_score,
  "SAFE": Q10_score
}
```

---

## THE 8 MAIN GOALS

Goals are suggested based on the highest-scoring parameters after onboarding.
Backend picks the top 2-3 most relevant goals automatically.

---

### Goal 1 — Reduce Anxiety & Worry
**Triggered when:** ANX >= 4
**Description:** "Learn to manage anxious thoughts and break the cycle of constant worry through breathing techniques and grounding exercises."
**Target parameter:** ANX
**Research basis:** CBT for GAD, Mindfulness-Based Stress Reduction (MBSR)

---

### Goal 2 — Lift My Mood
**Triggered when:** DEP >= 4
**Description:** "Build small daily habits that naturally boost your mood and help you reconnect with things that bring you joy."
**Target parameter:** DEP
**Research basis:** Behavioral Activation Therapy for Depression (BAT)

---

### Goal 3 — Manage Stress & Pressure
**Triggered when:** STR >= 4
**Description:** "Develop practical strategies to handle life's demands without feeling overwhelmed, including time management and boundary setting."
**Target parameter:** STR
**Research basis:** Stress Inoculation Training (SIT), PSS clinical interventions

---

### Goal 4 — Improve Sleep Quality
**Triggered when:** SLP <= 3
**Description:** "Build consistent sleep habits and address the thoughts and behaviors that get in the way of a good night's rest."
**Target parameter:** SLP
**Research basis:** CBT for Insomnia (CBT-I), Sleep Hygiene research

---

### Goal 5 — Feel More Connected
**Triggered when:** SOC <= 3
**Description:** "Take small steps to build and strengthen your relationships and reduce feelings of loneliness."
**Target parameter:** SOC
**Research basis:** UCLA Loneliness Scale interventions, Social Connection research

---

### Goal 6 — Challenge Negative Thinking
**Triggered when:** CDT >= 4
**Description:** "Identify and reframe distorted thought patterns like catastrophizing and all-or-nothing thinking."
**Target parameter:** CDT
**Research basis:** Beck's Cognitive Therapy, Thought Record Technique

---

### Goal 7 — Build Healthy Daily Habits
**Triggered when:** ENG <= 2
**Description:** "Create a sustainable self-care routine including exercise, mindfulness, and healthy coping habits that fit your life."
**Target parameter:** ENG
**Research basis:** Habit Formation research, Self-Determination Theory

---

### Goal 8 — Find Stability & Safety
**Triggered when:** SAFE >= 2
**Description:** "Find a safe space to process difficult emotions and learn coping strategies with the support you need."
**Target parameter:** SAFE
**Research basis:** DBT (Dialectical Behavior Therapy) safety planning, Crisis intervention research

---

## GOAL SUGGESTION LOGIC (for backend)

```
suggested_goals = []

if scores["ANX"] >= 4: suggest Goal 1
if scores["DEP"] >= 4: suggest Goal 2
if scores["STR"] >= 4: suggest Goal 3
if scores["SLP"] <= 3: suggest Goal 4
if scores["SOC"] <= 3: suggest Goal 5
if scores["CDT"] >= 4: suggest Goal 6
if scores["ENG"] <= 2: suggest Goal 7
if scores["SAFE"] >= 2: suggest Goal 8 (always shown first if triggered)

# Show maximum 3 goals to the user
# Always prioritize Goal 8 (safety) if SAFE >= 2
# Then sort remaining by severity (highest score deviation from healthy)
# Let user confirm or choose from suggested goals
```

---

## NOTES FOR BACKEND DEVELOPER

1. **Q9 allows multi-select** (max 2) — apply modifiers for each selected answer
2. **Q10 safety check** — if answer C or D, show crisis screen immediately before proceeding
3. **SLP and SOC are inverted** — lower raw score = worse health
4. **All scores are starting baselines** — they will naturally evolve through journaling and chat
5. **Store onboarding answers** in DB for future reference and research
6. **Goal suggestion is automatic** but user should be able to confirm or swap goals in the app
7. **Q8 modifies Q4** — apply the SLP modifier on top of the Q4 SLP score
