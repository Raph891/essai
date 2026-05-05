# Voice Note AI

App web mobile à la Superflow : tu appuies sur le micro, tu parles, et Claude réécrit proprement le texte.

## Stack

- **Next.js 15** (App Router) + **React 19**
- **Web Speech API** côté navigateur pour la transcription (gratuit, pas d'API tierce)
- **Anthropic SDK** côté serveur pour la réécriture (Claude Haiku 4.5)

## Modes de réécriture

- ✨ **Nettoyer** — corrige ponctuation/grammaire/hésitations sans changer le sens
- ✉️ **Email** — reformule en email pro
- 💬 **Message** — version courte SMS / WhatsApp / Slack
- 📝 **Note** — note markdown structurée
- 📌 **Résumé** — 3 à 6 phrases max

## Configuration

```bash
cp .env.example .env.local
# puis remplis ANTHROPIC_API_KEY=sk-ant-...
```

## Lancement local

```bash
npm install
npm run dev
```

Ouvre [http://localhost:3000](http://localhost:3000).

## Sur ton téléphone

1. Déploie sur Vercel (ou expose ton dev local en HTTPS via `ngrok`).
2. La Web Speech API a besoin de **HTTPS** et fonctionne bien sur **Chrome Android**. Sur iOS, le support est partiel (Safari iOS 14.5+).
3. Ajoute le site à l'écran d'accueil (PWA) pour un effet plein écran.

## Comment ça marche

1. Tu appuies sur le bouton micro → la Web Speech API transcrit en temps réel.
2. Tu choisis un mode (Nettoyer, Email, Message…).
3. Tu appuies sur **Réécrire avec l'IA** → la transcription part vers `/api/rewrite`, qui appelle Claude.
4. Tu reçois le texte propre, modifiable et copiable en un tap.

## Sécurité

- La clé Anthropic ne sort jamais du serveur — l'app frontend appelle uniquement `/api/rewrite`.
- Aucune donnée n'est stockée côté serveur.
