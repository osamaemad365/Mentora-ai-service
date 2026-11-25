# Deployment on PythonAnywhere

## 1. Files

Create `mentora_flask/` in the Files tab, then upload:

```
mentora_flask/
  app.py
  wsgi.py            (copy of wsgi.py.example with your username and key)
  requirements.txt
  data/              (the 8 Excel files)
```

The Excel file names must match `PARAM_FILES` in `app.py`:

```
anxiety.xlsx, Depression.xlsx, (Stress & Pressure).xlsx, Sleep_Energy.xlsx,
(Social Connection).xlsx, CognitiveDistortions2.xlsx, safety.xlsx, engagment.xlsx
```

## 2. Dependencies

Open a Bash console:

```bash
pip3 install --user -r mentora_flask/requirements.txt
```

## 3. Web app

1. Web tab → **Add a new web app** → **Manual configuration** → pick a Python 3 version
2. Set **Source code** to `/home/YOUR_USERNAME/mentora_flask`
3. Open the **WSGI configuration file** link, replace everything with your `wsgi.py`, and save

## 4. OpenAI key

Never commit the key. Either:

- set `OPENAI_API_KEY` in `wsgi.py` on the server only (it is git-ignored), or
- use the environment variables section of the Web tab if your plan offers it

## 5. Reload and test

Press **Reload**, then:

```bash
curl https://YOUR_USERNAME.pythonanywhere.com/
curl -X POST https://YOUR_USERNAME.pythonanywhere.com/analyze \
  -H "Content-Type: application/json" \
  -d '{"journal_text": "I feel so anxious today", "current_scores": {"ANX":0,"DEP":0,"STR":0,"SLP":0,"SOC":0,"CDT":0,"SAFE":0,"ENG":0}}'
```

## Notes

- The Excel sheets load once at startup; reload the web app after changing them
- If the API key leaks, revoke it in the OpenAI dashboard and create a new one
