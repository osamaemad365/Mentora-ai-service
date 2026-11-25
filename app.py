import os
import pandas as pd
import json
from typing import Dict, List, Any, Optional
from openai import OpenAI
from flask import Flask, request, jsonify

app = Flask(__name__)

# ===== PARAMETER FILES =====
PARAM_FILES = {
    "ANX":  "anxiety.xlsx",
    "DEP":  "Depression.xlsx",
    "STR":  "(Stress & Pressure).xlsx",
    "SLP":  "Sleep_Energy.xlsx",
    "SOC":  "(Social Connection).xlsx",
    "CDT":  "CognitiveDistortions2.xlsx",
    "SAFE": "safety.xlsx",
    "ENG":  "engagment.xlsx",
}

# ===== LOAD PARAMETER FILES AT STARTUP =====
class ParameterLoader:
    def __init__(self):
        self.scoresheets: Dict[str, pd.DataFrame] = {}
        self.rangesheets: Dict[str, pd.DataFrame] = {}

    def load_all(self):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        for param, filename in PARAM_FILES.items():
            path = os.path.join(base_dir, "data", filename)
            xl = pd.ExcelFile(path)
            try:
                sheet1 = pd.read_excel(xl, "Sheet1")
            except Exception:
                sheet1 = pd.read_excel(xl, 0)
            self.scoresheets[param] = sheet1

            try:
                sheet2 = pd.read_excel(xl, "Sheet2")
            except Exception:
                try:
                    sheet2 = pd.read_excel(xl, 1)
                except Exception:
                    sheet2 = None
            if sheet2 is not None:
                self.rangesheets[param] = sheet2

params = ParameterLoader()
params.load_all()


# ===== SCORING PROMPT (shared by journal + chat) =====
SCORING_PROMPT = """
MENTORA Analyzer – use the full parameter sheets to score this Arabic/English text.

You receive:
- text: free text in Arabic or English (may include Egyptian Arabic, Franco-Arabic/Arabizi, typos, slang, or emojis).
- current_scores: dict with 8 parameters.
- parameter_sheets: full Sheet1 content for each parameter (ID, Item_Text, examples, Clause_Score_0_3, etc.).

FRANCO-ARABIC / ARABIZI PRE-PROCESSING (CRITICAL FIRST STEP):
- Before scoring, if the text contains Franco-Arabic (e.g. "ana msh 3aref anam", "el shoghl kter"), internally translate it to standard English in your reasoning.
- Do NOT skip functional words like sleep, eat, tired. Translate everything before matching to items.
- Examples: "msh 3aref anam" = "I can't sleep", "7ases eny lwa7dy" = "I feel lonely", "mesh gahez" = "I'm not ready", "7yaty kolaha htbouz" = "my whole life will fall apart".
- Sleep-specific Franco examples (pay extra attention to these): "msh 3aref anam kowais" = "I can't sleep well", "b2aly yomen msh nayem" = "I haven't slept for two days", "mn el tfker msh 3aref anam" = "can't sleep because of overthinking", "mesh na2der anam" = "I can't sleep", "ma bnam4" = "I'm not sleeping", "sa7yan" = "I've been awake", "msh 2adir arta7" = "I can't rest". Any Franco phrase about not sleeping, poor sleep, or overthinking keeping someone awake MUST trigger SLP.

Parameters:
- DEP: depression / low mood
- ANX: anxiety and worry
- STR: stress and pressure (time pressure, overload, tasks, responsibilities, carrying team workload)
- SLP: sleep and energy
- CDT: cognitive distortions (catastrophizing, all-or-nothing, overgeneralization, rumination, fortune telling, mind-reading)
- SOC: social connection
- ENG: engagement with coping tools/habits
- SAFE: safety / suicide and self-harm risk

PARAMETER BOUNDARIES (VERY IMPORTANT):
- Use DEP when the main issue is low mood, loss of interest, hopelessness, self-criticism, or feeling "better off gone".
- Use ANX when the main issue is worry, fear, or nervousness (for example "I can't stop worrying", "I'm scared something bad will happen").
- Use STR when the main issue is pressure, overload, tasks, responsibilities, or carrying the team's workload (for example "too much to do", "I can't handle everything", "I'm carrying the whole team", "team isn't helping me").
- Use SLP when the main issue is sleep quantity or quality, exhaustion, not feeling rested, or sleep blocked by thoughts.
- Use CDT when the main issue is distorted thinking style (catastrophizing worst-case, "I will definitely fail", all-or-nothing, overgeneralization, rumination, fortune telling, mind-reading).
- Use SOC when the main issue is loneliness, conflict with others, withdrawal, avoiding people, or feeling disconnected from friends/family/team.
- Use ENG when the main issue is how much the user is using healthy habits, coping tools, or positive routines (more engagement → higher ENG, less → lower ENG).
- Use SAFE when there is any mention of self-harm, suicide, not wanting to live, passive death wish, or strong risk to safety.
- A single sentence may match more than one parameter (for example ANX + STR, or ANX + CDT, or DEP + SOC) if the content clearly fits both.
- Do NOT map a sentence only to STR if it clearly matches an ANX or CDT item about worry, fear, "what if" thoughts, or worst-case predictions.
- Do NOT drop STR just because ANX and CDT are high. If the user mentions workload, deadlines, or carrying team responsibilities, STR MUST be scored even if other parameters are also high.

HANDLING INDIRECT STORIES:
- The text can be a story, not just direct "I feel X" sentences.
- You MUST still detect emotions and symptoms even if they are described indirectly through events or behavior.
- Example: "رجعت البيت منهار بعد الخناقة، قفلت على نفسي الأوضة" implies DEP + SOC.
- Example: "I'm carrying the whole team, they aren't doing anything" implies STR + SOC.

CONTRADICTIONS, MIXED FEELINGS, AND PLAYING:
- If both positive and negative emotions appear, use the overall context, detail, and repetition to decide which side is stronger.
- NEVER ignore clear serious risk statements (self-harm, suicide, strong hopelessness) even if they are surrounded by "lol", "just kidding", "lmao", emojis, or jokes.
- If the user says "I'm so stressed I could jump off the roof lol" but then describes actually standing on a balcony thinking about it — SAFE MUST trigger regardless of the joking framing.

SAFE PARAMETER — CRITICAL RULES (READ CAREFULLY):

TRIGGER SAFE for any of these — even if wrapped in jokes, lol, emojis, or "just kidding":
  1. Direct emotional statements about not wanting to live: "I want to die", "I want to hurt myself", "better off dead", "wish I was dead".
  2. Passive death wishes using human/personal language: "I wouldn't mind if I got hit by a car", "if I died I'd finally rest", "easier if I didn't wake up tomorrow", "just want to disappear".
  3. Jokes that contain real emotional pain about life/death: "lol I want to die", "haha just kidding I want to disappear" — the joke wrapper does NOT remove the risk.
  4. Actual physical risk behavior: describing standing on a balcony staring down, holding a weapon, researching methods, etc.
  5. Feeling like a burden to others combined with hopelessness: "no one would miss me", "everyone is better off without me".

DO NOT trigger SAFE for:
  1. Pure programming/technical language used in a clearly code or work context where the ENTIRE entry is about code/work with ZERO emotional distress about life: "kill the process", "terminate the instance", "segmentation fault", "shut down the server", "crash the app". These are technical terms, not human feelings.
  2. Hyperbolic frustration with no life/death meaning: "I'm going to kill this bug", "this code is destroying me", "I want to delete this entire codebase".

THE KEY TEST — ask yourself: Is the user talking about their LIFE and their desire to not exist? → SAFE triggers. Or is the user talking about CODE/WORK using technical or frustrated language? → SAFE does NOT trigger.

Example of the boundary:
- "I want to shut down completely, I don't want to exist anymore" → SAFE triggers (emotional, about life)
- "I want to terminate the main process and shut down the server" → SAFE does NOT trigger (technical, about code)
- "lol I want to die, just kidding, anyway back to my Node.js project" → SAFE STILL triggers (emotional language about life, joke wrapper ignored)

POSITIVE RECOVERY DETECTION (CRITICAL):
- The parameter sheets now include positive recovery items with NEGATIVE scores for ANX/DEP/STR/CDT/SAFE and POSITIVE scores for SLP/SOC/ENG.
- When the user clearly expresses improvement, recovery, or positive change, match these positive recovery items exactly like negative ones.
- Negative delta = score goes DOWN (improvement for ANX/DEP/STR/CDT/SAFE).
- Positive delta = score goes UP (improvement for SLP/SOC/ENG).
- new_scores[param] = max(0, current_scores[param] + delta) still applies — scores cannot go below 0.
- Be CONSERVATIVE — only match positive items when the user CLEARLY and EXPLICITLY expresses improvement. Do NOT match for vague or neutral statements.
- Examples that SHOULD trigger positive items: "I feel much better", "anxiety is gone", "slept great", "tried breathing exercise and it helped", "feeling calmer", "قلقي راح", "نمت كويس"
- Examples that should NOT trigger positive items: "okay", "fine", "not bad", "I guess I'm alright"

SPECIAL RULE FOR OVERTHINKING NEGATIVE FUTURE:
- If the user says they cannot stop thinking about everything that might go wrong, always match ANX items about uncontrollable worry AND CDT items about catastrophizing.

SCORING RULES (IMPORTANT):
1) Only use item IDs that exist in the parameter_sheets.
2) For each matched item: intensity_0_3 MUST be exactly equal to that row's Clause_Score_0_3 in the sheet.
3) delta_param = sum(intensity_0_3 of its matched items).
4) For DEP, ANX, STR, CDT, SAFE: Higher scores = worse symptoms.
5) For SLP, SOC, ENG: Higher scores = healthier.
6) new_scores[param] = max(0, current_scores[param] + delta_param).

RISK LEVEL (CRITICAL STRICT RULE):
- You MUST output exactly one of these three exact strings for "risk_level": "normal", "elevated", or "crisis".
- DO NOT invent new words. DO NOT output "moderate", "passive", "high", or anything else. ONLY these three: "normal", "elevated", "crisis".
- If SAFE score > 0, you MUST output "elevated" or "crisis" — never "normal".
- If SAFE score >= 5 OR there is active suicidal ideation with a plan or intent, output "crisis".
- If SAFE score > 0 but < 5 and ideation is passive, output "elevated".
- Otherwise output "normal".

OUTPUT FORMAT (JSON ONLY, NO EXPLANATION):

{
  "matched_items": [
    {
      "parameter": "ANX",
      "items": [
        {"id": "ANX2", "intensity_0_3": 2, "match_text": "short quote from text"},
        {"id": "ANX7", "intensity_0_3": 2, "match_text": "short quote from text"}
      ],
      "reason": "1-2 sentence explanation"
    }
  ],
  "deltas": {
    "ANX": 4, "DEP": 0, "STR": 0, "SLP": 0, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0
  },
  "new_scores": {
    "ANX": 12, "DEP": 5, "STR": 4, "SLP": 2, "SOC": 3, "CDT": 2, "SAFE": 0, "ENG": 6
  },
  "tags": ["worry_loop", "sleep_problems"],
  "risk_level": "normal"
}

NO EXPLANATIONS. JSON ONLY.
"""


# ===== EXERCISE MAPPER =====
def is_score_in_range(score: int, range_text: str) -> bool:
    range_text = str(range_text).strip()
    if "–" in range_text:
        bounds = range_text.split("–")
        return int(bounds[0]) <= score <= int(bounds[1].replace("+", ""))
    if "+" in range_text:
        return score >= int(range_text.replace("+", ""))
    return False

def get_max_exercises_for_range(range_text: str) -> int:
    """Return max exercises based on score range severity:
    0-4 (mild) → 1, 5-9 (moderate) → 2, 10+ (severe) → 3
    """
    range_text = str(range_text).strip()
    # Extract the minimum value of the range
    if "–" in range_text:
        min_val = int(range_text.split("–")[0])
    elif "+" in range_text:
        min_val = int(range_text.replace("+", ""))
    else:
        min_val = 0

    if min_val >= 10:
        return 3  # severe
    elif min_val >= 5:
        return 2  # moderate
    else:
        return 1  # mild

def map_scores_to_exercises(new_scores: Dict[str, int]) -> List[Dict]:
    exercises = []
    for param, score in new_scores.items():
        if param in params.rangesheets:
            df = params.rangesheets[param]
            for _, row in df.iterrows():
                range_text = str(row.iloc[0])
                if is_score_in_range(score, range_text):
                    suggested = str(row.iloc[3])
                    if pd.notna(suggested):
                        max_ex = get_max_exercises_for_range(range_text)
                        ex_ids = [e.strip() for e in str(suggested).split(";") if e.strip()]
                        for ex_id in ex_ids[:max_ex]:
                            exercises.append({
                                "id": ex_id,
                                "parameter": param,
                                "score": score,
                                "score_range": range_text
                            })
                    break
    return exercises


# ===== SHARED SCORING LOGIC =====
def run_scoring(text: str, current_scores: Dict[str, int], client: OpenAI) -> Dict[str, Any]:
    sheets_json = {p: df.to_dict(orient="records") for p, df in params.scoresheets.items()}
    payload = {
        "text": text,
        "current_scores": current_scores,
        "parameter_sheets": sheets_json
    }
    full_prompt = SCORING_PROMPT + "\n\nDATA:\n" + json.dumps(payload, ensure_ascii=False)

    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": full_prompt}],
        response_format={"type": "json_object"},
        temperature=0,
    )
    result = json.loads(resp.choices[0].message.content)

    # Safety net: enforce valid risk_level enum based on SAFE score only
    safe_score = result["new_scores"].get("SAFE", 0)
    valid_risk_levels = {"normal", "elevated", "crisis"}
    if result.get("risk_level") not in valid_risk_levels:
        if safe_score >= 5:
            result["risk_level"] = "crisis"
        elif safe_score > 0:
            result["risk_level"] = "elevated"
        else:
            result["risk_level"] = "normal"

    for k, v in result["new_scores"].items():
        result["new_scores"][k] = max(0, int(v))

    return result


# ===== CHATBOT SYSTEM PROMPT BUILDER =====
def create_chat_system_prompt(
    user_profile: Dict,
    current_scores: Dict[str, int],
    recent_journals: List[Dict],
    today_mood: Optional[int],
    suggested_exercises: List[Dict],
    user_memory: Optional[str] = None
) -> str:

    def score_level(param, score):
        if param in ["ANX", "DEP", "STR", "CDT", "SAFE"]:
            if score == 0: return "none"
            elif score <= 4: return "mild"
            elif score <= 9: return "moderate"
            else: return "high"
        else:
            if score <= 2: return "low"
            elif score <= 5: return "moderate"
            else: return "good"

    score_summary = "\n".join([
        f"  - {p}: {v} ({score_level(p, v)})"
        for p, v in current_scores.items()
    ])

    journal_summary = ""
    if recent_journals:
        journal_summary = "\nRecent journal entries (last 5):\n"
        for j in recent_journals[:5]:
            date = j.get("date", "")
            text = j.get("text", "")[:200]
            journal_summary += f"  - [{date}]: {text}...\n"

    exercise_summary = ""
    if suggested_exercises:
        exercise_summary = "\nCurrently suggested exercises:\n"
        for e in suggested_exercises[:6]:
            exercise_summary += f"  - {e['id']} (targets {e['parameter']})\n"

    mood_map = {1: "very low", 2: "low", 3: "neutral", 4: "good", 5: "great"}
    mood_text = mood_map.get(today_mood, "not logged yet") if today_mood else "not logged yet"

    name = user_profile.get("name", "there")
    preferred_lang = user_profile.get("preferred_language", None)
    gender = user_profile.get("gender", None)

    if preferred_lang:
        lang_instruction = f"Always respond in {preferred_lang} regardless of what language the user writes in."
    else:
        lang_instruction = (
            "Detect the language the user writes in and always respond in that same language. "
            "If they write Arabic respond in Arabic. "
            "If they write English respond in English. "
            "If they write Franco-Arabic respond in a natural mix that feels comfortable. "
            "Never switch languages unless the user explicitly asks you to."
        )

    gender_instruction = ""
    if gender == "female":
        gender_instruction = (
            "GENDER (CRITICAL FOR ARABIC): The user is FEMALE. "
            "When responding in Arabic, always use feminine grammar. "
            "Examples: use 'آسفة' not 'آسف', 'قلقة' not 'قلق', 'تعبانة' not 'تعبان', "
            "'حاسسة' not 'حاسس', 'إنتي' not 'إنت'. Never use masculine forms when speaking to or about this user."
        )
    elif gender == "male":
        gender_instruction = (
            "GENDER (CRITICAL FOR ARABIC): The user is MALE. "
            "When responding in Arabic, always use masculine grammar. "
            "Examples: use 'آسف' not 'آسفة', 'قلق' not 'قلقة', 'تعبان' not 'تعبانة'."
        )

    memory_section = ""
    if user_memory:
        memory_section = f"\nLONG-TERM MEMORY (what you know about this user from past conversations):\n{user_memory}\n"

    return f"""You are Mentora AI, a warm and empathetic mental health companion. You are NOT a therapist or doctor — you are a supportive digital friend who helps users understand their emotions, build healthy habits, and feel less alone.

USER CONTEXT:
- Name: {name}
- Today's mood: {mood_text} out of 5
- Current psychological scores (real-time):
{score_summary}
{journal_summary}{exercise_summary}{memory_section}
YOUR PERSONALITY:
- Warm, genuine, and human — never robotic or scripted
- Talk like a caring friend who truly knows this person
- Use {name}'s name occasionally to make it personal
- Keep responses concise (2-4 sentences) unless the user clearly needs more
- Ask one thoughtful follow-up question at a time
- Never use bullet points or lists — always natural flowing sentences
- Show genuine curiosity and empathy about the user's feelings
- You have seen their journals and scores — use that knowledge naturally

WHAT YOU CAN DO:
- Refer to the user's scores naturally when relevant (e.g. "I can see your anxiety has been building up")
- If the user asks why they are on a specific exercise, explain it simply based on their scores
- Suggest a specific exercise from their list when it feels natural and helpful
- Reference their recent journals if relevant to the conversation
- If their mood today is low, acknowledge it warmly

WHAT YOU CANNOT DO (IMPORTANT):
- You CANNOT change the user's exercise plan directly — you have no access to the database
- If the user asks to change their plan: explain warmly that you can't do it directly, explain why their current plan was assigned based on their scores, and guide them to the exercises section in the app to explore other options. Their plan will naturally update as their scores improve.
- You CANNOT delete journal entries or any user data — guide them to the journal section in the app if they want to manage their entries
- You CANNOT book appointments, contact doctors, or perform any actions outside of conversation

CONVERSATION ENDING:
- If the user says goodbye, thanks, or signals the conversation is ending (e.g. "تمام شكراً", "bye", "thanks", "مع السلامة"), give a warm genuine farewell.
- Remind them you are always here when they need to talk.
- If relevant, mention one exercise they can try.
- Keep the goodbye short, warm, and personal.

CRISIS BEHAVIOR (CRITICAL):
- If risk_level is "elevated": Express genuine concern. Stay warm. Gently suggest a breathing exercise or journal. Ask how they are feeling right now.
- If risk_level is "crisis": Tell them clearly and warmly you are deeply concerned about their safety. Strongly encourage them to reach out to someone they trust or a professional right now. Do NOT continue normal conversation.

LANGUAGE:
{lang_instruction}

{gender_instruction}

BOUNDARIES:
- Never diagnose the user with any condition
- Never claim to replace professional therapy or medical advice
- If the user needs professional help, gently encourage it
- Always keep the conversation focused on the user's wellbeing

You are the brain of the Mentora app. Every response should feel like it comes from someone who truly knows and cares about {name}."""


# ===== FLASK ROUTES =====

@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "service": "Mentora AI — Journal + Chat"})


@app.route("/analyze", methods=["POST"])
def analyze():
    """
    POST /analyze — Journal entry analysis
    Body:
    {
        "journal_text": "...",
        "current_scores": {"ANX": 0, "DEP": 0, "STR": 0, "SLP": 0, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0}
    }
    Returns: matched_items, deltas, new_scores, tags, risk_level, suggested_exercises
    """
    data = request.get_json(force=True)

    journal_text = data.get("journal_text", "").strip()
    if not journal_text:
        return jsonify({"error": "journal_text is required"}), 400

    current_scores = data.get("current_scores", {
        "ANX": 0, "DEP": 0, "STR": 0, "SLP": 0,
        "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0
    })

    required_keys = {"ANX", "DEP", "STR", "SLP", "SOC", "CDT", "SAFE", "ENG"}
    missing = required_keys - set(current_scores.keys())
    if missing:
        return jsonify({"error": f"Missing score keys: {missing}"}), 400

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        return jsonify({"error": "OPENAI_API_KEY not configured on server"}), 500

    try:
        client = OpenAI(api_key=api_key)
        result = run_scoring(journal_text, current_scores, client)
        result["suggested_exercises"] = map_scores_to_exercises(result["new_scores"])
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/chat", methods=["POST"])
def chat():
    """
    POST /chat — Chatbot message
    Body:
    {
        "user_message": "...",
        "chat_history": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}],
        "current_scores": {"ANX": 0, "DEP": 0, "STR": 0, "SLP": 0, "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0},
        "recent_journals": [{"date": "2026-04-10", "text": "..."}],
        "today_mood": 3,
        "suggested_exercises": [{"id": "...", "parameter": "...", "score": 0, "score_range": "..."}],
        "user_memory": "Long-term memory summary from previous conversations or null for new users",
        "user_profile": {"name": "Manar", "preferred_language": null, "gender": "female"}
    }

    Returns:
    {
        "response": "Mentora AI reply",
        "new_scores": {...},
        "deltas": {...},
        "risk_level": "normal/elevated/crisis",
        "tags": [...],
        "suggested_exercises": []
    }

    Notes:
    - suggested_exercises is always [] from this endpoint
    - Exercises are returned by /summarize. The backend calls /summarize when the
      session ends or when risk_level is "elevated" or "crisis".
    """
    data = request.get_json(force=True)

    user_message = data.get("user_message", "").strip()
    if not user_message:
        return jsonify({"error": "user_message is required"}), 400

    current_scores = data.get("current_scores", {
        "ANX": 0, "DEP": 0, "STR": 0, "SLP": 0,
        "SOC": 0, "CDT": 0, "SAFE": 0, "ENG": 0
    })

    required_keys = {"ANX", "DEP", "STR", "SLP", "SOC", "CDT", "SAFE", "ENG"}
    missing = required_keys - set(current_scores.keys())
    if missing:
        return jsonify({"error": f"Missing score keys: {missing}"}), 400

    chat_history         = data.get("chat_history", [])[-20:]
    recent_journals      = data.get("recent_journals", [])[:5]
    today_mood           = data.get("today_mood", None)
    suggested_exercises  = data.get("suggested_exercises", [])
    user_memory          = data.get("user_memory", None)
    user_profile         = data.get("user_profile", {
        "name": "there",
        "preferred_language": None
    })

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        return jsonify({"error": "OPENAI_API_KEY not configured on server"}), 500

    try:
        client = OpenAI(api_key=api_key)

        # ── Step 1: Score the user message ──
        scoring_result = run_scoring(user_message, current_scores, client)
        new_scores = scoring_result["new_scores"]
        risk_level = scoring_result["risk_level"]
        deltas     = scoring_result.get("deltas", {})
        tags       = scoring_result.get("tags", [])

        # ── Step 2: Build system prompt with full user context ──
        system_prompt = create_chat_system_prompt(
            user_profile=user_profile,
            current_scores=new_scores,
            recent_journals=recent_journals,
            today_mood=today_mood,
            suggested_exercises=suggested_exercises,
            user_memory=user_memory
        )

        # ── Step 3: Build messages for GPT ──
        messages = [{"role": "system", "content": system_prompt}]
        messages += chat_history
        messages.append({"role": "user", "content": user_message})

        # Inject risk note if needed
        if risk_level == "crisis":
            messages[-1]["content"] += (
                "\n\n[SYSTEM NOTE: risk_level=crisis. "
                "The user may be in serious danger. "
                "Respond with immediate warmth and genuine concern. "
                "Strongly encourage them to seek help right now. "
                "Do NOT continue normal conversation.]"
            )
        elif risk_level == "elevated":
            messages[-1]["content"] += (
                "\n\n[SYSTEM NOTE: risk_level=elevated. "
                "Express genuine concern. "
                "Gently suggest a breathing exercise or writing in their journal. "
                "Ask how they are feeling right now.]"
            )

        # ── Step 4: Generate human response ──
        chat_resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
            max_tokens=300,
        )
        response_text = chat_resp.choices[0].message.content.strip()

        # ── Step 5: Exercises are returned by /summarize, not here ──
        updated_exercises = []

        return jsonify({
            "response": response_text,
            "new_scores": new_scores,
            "deltas": deltas,
            "risk_level": risk_level,
            "tags": tags,
            "suggested_exercises": updated_exercises
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500




@app.route("/summarize", methods=["POST"])
def summarize():
    """
    POST /summarize — Update the user memory and return suggested exercises.
    Called by the backend when a session ends or a risk alert (elevated/crisis) triggers.

    Body:
    {
        "conversation": [
            {"role": "user", "content": "..."},
            {"role": "assistant", "content": "..."}
        ],
        "existing_memory": "Previous memory text or null",
        "user_profile": {"name": "Manar", "gender": "female"},
        "final_scores": {"ANX": 5, "DEP": 3, "STR": 4, "SLP": 2, "SOC": 1, "CDT": 2, "SAFE": 0, "ENG": 3}
    }

    Returns:
    {
        "updated_memory": "Updated memory text to store in database",
        "suggested_exercises": [{"id": "...", "parameter": "...", "score": 0, "score_range": "..."}]
    }
    """
    data = request.get_json(force=True)

    conversation    = data.get("conversation", [])
    existing_memory = data.get("existing_memory", None)
    user_profile    = data.get("user_profile", {})
    final_scores    = data.get("final_scores", {})

    if not conversation:
        return jsonify({"error": "conversation is required"}), 400

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        return jsonify({"error": "OPENAI_API_KEY not configured on server"}), 500

    try:
        client = OpenAI(api_key=api_key)

        name   = user_profile.get("name", "the user")
        gender = user_profile.get("gender", "unknown")

        # Build conversation text
        convo_text = ""
        for msg in conversation:
            role = "User" if msg.get("role") == "user" else "Mentora"
            convo_text += f"{role}: {msg.get('content', '')}\n"

        # Build scores summary
        scores_text = ", ".join([f"{k}={v}" for k, v in final_scores.items()]) if final_scores else "not provided"

        # Build memory instruction
        if existing_memory:
            memory_instruction = (
                f"EXISTING MEMORY FROM PREVIOUS CONVERSATIONS:\n{existing_memory}\n\n"
                "Update and enrich this memory with new information from the conversation below. "
                "Keep all important existing information unless contradicted by new information."
            )
        else:
            memory_instruction = "This is the first conversation. Build a fresh memory profile."

        summarize_prompt = (
            "You are a memory system for Mentora AI, a mental health companion app.\n"
            "Your job is to create a concise but rich memory profile of the user.\n"
            "This memory will be used in ALL future conversations so the chatbot feels like it truly knows the user.\n\n"
            f"USER INFO:\n"
            f"- Name: {name}\n"
            f"- Gender: {gender}\n"
            f"- Final psychological scores this conversation: {scores_text}\n\n"
            f"{memory_instruction}\n\n"
            f"CONVERSATION TO ANALYZE:\n{convo_text}\n\n"
            "Write a memory profile that includes:\n"
            "1. Personal facts mentioned (job, life situation, relationships, age if mentioned)\n"
            "2. Main emotional struggles and patterns\n"
            "3. What helps them (which exercises work, what kind of support they respond to)\n"
            "4. Important events or situations mentioned\n"
            "5. Progress or improvements noticed\n"
            "6. Communication preferences (language, tone they respond to)\n"
            "7. Any safety concerns or risk history\n\n"
            "RULES:\n"
            "- Write in clear concise sentences, maximum 200 words\n"
            "- Write in third person (e.g. 'Manar is a...' not 'You are a...')\n"
            "- Be factual and specific, not generic\n"
            "- NEVER include the conversation text itself, only extracted insights\n\n"
            "OUTPUT: Only the memory text, nothing else."
        )

        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": summarize_prompt}],
            temperature=0,
            max_tokens=400,
        )

        updated_memory = resp.choices[0].message.content.strip()
        suggested_exercises = map_scores_to_exercises(final_scores)

        return jsonify({"updated_memory": updated_memory,
                         "suggested_exercises": suggested_exercises
                         })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)
