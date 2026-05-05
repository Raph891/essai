import Anthropic from "@anthropic-ai/sdk";
import { NextRequest } from "next/server";

export const runtime = "nodejs";

type Mode = "clean" | "email" | "message" | "note" | "summary";

const SYSTEM_PROMPTS: Record<Mode, string> = {
  clean:
    "Tu reçois la transcription brute d'une dictée vocale en français. Réécris-la pour qu'elle soit propre, fluide et naturelle à l'écrit : corrige la ponctuation, l'orthographe, la grammaire, retire les hésitations (euh, du coup, voilà, en fait inutiles, répétitions). Ne change PAS le sens, ne rajoute PAS de contenu. Garde le ton et le style de la personne. Réponds uniquement avec le texte réécrit, sans préambule ni guillemets.",
  email:
    "Tu reçois la transcription brute d'une dictée vocale en français. Reformule-la sous forme d'un email professionnel et clair en français : ajoute une formule d'appel adaptée si pertinent, structure le corps en paragraphes courts, ajoute une formule de politesse à la fin. Ne signe pas (laisse l'utilisateur le faire). Conserve toutes les informations. Réponds uniquement avec l'email, sans préambule.",
  message:
    "Tu reçois la transcription brute d'une dictée vocale en français. Reformule-la comme un message court et naturel (SMS / WhatsApp / Slack) en français : ton décontracté mais correct, phrases courtes, sans formalisme excessif. Pas d'emoji sauf si utile. Réponds uniquement avec le message, sans préambule.",
  note:
    "Tu reçois la transcription brute d'une dictée vocale en français. Transforme-la en note structurée en français : titre court en gras (markdown ##), puis bullet points clairs et concis regroupant les idées. Conserve toutes les informations importantes. Réponds uniquement avec la note en markdown, sans préambule.",
  summary:
    "Tu reçois la transcription brute d'une dictée vocale en français. Fais-en un résumé clair et concis en français (3 à 6 phrases max) qui capture les points essentiels. Réponds uniquement avec le résumé, sans préambule.",
};

export async function POST(req: NextRequest) {
  const apiKey = process.env.ANTHROPIC_API_KEY;
  if (!apiKey) {
    return Response.json(
      { error: "ANTHROPIC_API_KEY manquante côté serveur." },
      { status: 500 }
    );
  }

  let body: { text?: string; mode?: Mode };
  try {
    body = await req.json();
  } catch {
    return Response.json({ error: "JSON invalide." }, { status: 400 });
  }

  const text = (body.text ?? "").trim();
  if (!text) {
    return Response.json({ error: "Texte vide." }, { status: 400 });
  }
  if (text.length > 8000) {
    return Response.json({ error: "Texte trop long." }, { status: 400 });
  }

  const mode: Mode =
    body.mode && body.mode in SYSTEM_PROMPTS ? body.mode : "clean";

  const client = new Anthropic({ apiKey });

  try {
    const msg = await client.messages.create({
      model: "claude-haiku-4-5-20251001",
      max_tokens: 1500,
      system: SYSTEM_PROMPTS[mode],
      messages: [{ role: "user", content: text }],
    });

    const out = msg.content
      .filter((b): b is Anthropic.TextBlock => b.type === "text")
      .map((b) => b.text)
      .join("\n")
      .trim();

    return Response.json({ text: out });
  } catch (e: any) {
    return Response.json(
      { error: e?.message ?? "Erreur Anthropic." },
      { status: 500 }
    );
  }
}
