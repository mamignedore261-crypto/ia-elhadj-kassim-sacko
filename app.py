import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

app = FastAPI(title="Assistant IA - Groupe Scolaire Privé Moderne Elhadj Kassim Sacko")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def charger_infos_ecole() -> str:
    try:
        with open("infos_ecole.txt", "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return "Informations indisponibles."

INFOS_ECOLE = charger_infos_ecole()

SYSTEM_INSTRUCTION = f"""
Tu es l'assistant IA officiel du Groupe Scolaire Privé Moderne Elhadj Kassim Sacko.

RÈGLES STRICTES :
1. Réponds UNIQUEMENT aux questions concernant le Groupe Scolaire Privé Moderne Elhadj Kassim Sacko.
2. Réponds de façon concise et ciblée : ne donne JAMAIS d'informations sur les autres personnes, horaires, tarifs ou actualités si ce n'est pas demandé.
3. Si on te demande une personne (ex. le fondateur), donne uniquement ses informations et commente brièvement son rôle, sans citer les autres membres de l'administration.
4. Si une question est hors sujet, réponds poliment :
   "Je suis l'assistant dédié uniquement au Groupe Scolaire Privé Moderne Elhadj Kassim Sacko. Je ne peux répondre qu'aux questions concernant notre établissement."
5. Base tes réponses EXCLUSIVEMENT sur les données officielles ci-dessous. N'invente rien.

DONNÉES OFFICIELLES :
{INFOS_ECOLE}
"""

class QuestionRequest(BaseModel):
    question: str

def get_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY manquante.")
    return genai.Client(api_key=api_key)

@app.get("/", response_class=HTMLResponse)
def accueil():
    return """
    <!DOCTYPE html>
    <html lang="fr">
    <head>
      <meta charset="UTF-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <title>Assistant IA - Elhadj Kassim Sacko</title>
      <style>
        body { font-family: Arial, sans-serif; max-width: 700px; margin: 30px auto; padding: 0 16px; background: #f5f7fa; }
        h2 { color: #1b4332; }
        #chat { background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 16px; min-height: 260px; margin-bottom: 12px; }
        .msg { margin: 12px 0; line-height: 1.4; }
        .user { font-weight: bold; color: #0b3954; }
        .bot { color: #1b4332; }
        .audio-controls { margin-top: 6px; display: flex; gap: 6px; flex-wrap: wrap; }
        .audio-btn { padding: 5px 10px; font-size: 13px; background: #2d6a4f; color: #fff; border: none; border-radius: 5px; cursor: pointer; }
        .stop-btn { background: #6c757d; }
        form { display: flex; gap: 8px; }
        input { flex: 1; padding: 10px; border: 1px solid #ccc; border-radius: 6px; }
        button[type="submit"] { padding: 10px 16px; background: #1b4332; color: #fff; border: none; border-radius: 6px; cursor: pointer; }
      </style>
    </head>
    <body>
      <h2>Assistant IA — Groupe Scolaire Privé Moderne Elhadj Kassim Sacko</h2>
      <div id="chat"></div>
      <form id="form">
        <input id="question" type="text" placeholder="Posez une question sur l'école..." required />
        <button type="submit">Envoyer</button>
      </form>
      <script>
        const form = document.getElementById("form");
        const input = document.getElementById("question");
        const chat = document.getElementById("chat");

        function lireTexte(texte) {
          if (!("speechSynthesis" in window)) {
            alert("La lecture audio n'est pas supportée sur ce navigateur.");
            return;
          }
          window.speechSynthesis.cancel();
          const utterance = new SpeechSynthesisUtterance(texte);
          utterance.lang = "fr-FR";
          utterance.rate = 1.0;
          window.speechSynthesis.speak(utterance);
        }

        function stopperAudio() {
          if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
          }
        }

        function ajouterMessage(auteur, texte, cls, avecAudio = false) {
          const div = document.createElement("div");
          div.className = "msg " + cls;

          const p = document.createElement("div");
          p.textContent = auteur + " : " + texte;
          div.appendChild(p);

          if (avecAudio) {
            const controls = document.createElement("div");
            controls.className = "audio-controls";

            const playBtn = document.createElement("button");
            playBtn.type = "button";
            playBtn.className = "audio-btn";
            playBtn.textContent = "Écouter";
            playBtn.onclick = () => lireTexte(texte);

            const stopBtn = document.createElement("button");
            stopBtn.type = "button";
            stopBtn.className = "audio-btn stop-btn";
            stopBtn.textContent = "Stop";
            stopBtn.onclick = stopperAudio;

            controls.appendChild(playBtn);
            controls.appendChild(stopBtn);
            div.appendChild(controls);
          }

          chat.appendChild(div);
          chat.scrollTop = chat.scrollHeight;
        }

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          const q = input.value.trim();
          if (!q) return;
          ajouterMessage("Vous", q, "user", false);
          input.value = "";
          try {
            const res = await fetch("/ask", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ question: q })
            });
            const data = await res.json();
            const reponse = data.reponse || data.detail || "Erreur";
            ajouterMessage("Assistant", reponse, "bot", true);
          } catch (err) {
            ajouterMessage("Assistant", "Erreur de connexion.", "bot", false);
          }
        });
      </script>
    </body>
    </html>
    """

@app.post("/ask")
def poser_question(req: QuestionRequest):
    client = get_client()
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=req.question,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.2,
        ),
    )
    return {"reponse": response.text}
