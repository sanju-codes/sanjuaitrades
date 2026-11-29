# QUBIT AI

**Beyond Classical Intelligence.**

QUBIT AI is a multi-provider AI assistant web app inspired by modern conversational AI products. The frontend is hosted on GitHub Pages and calls a Cloudflare Worker backend. Provider API keys stay on the backend and are never shipped to the browser.

## Current MVP

- Responsive dark quantum-inspired chat interface
- Google Gemini and OpenAI provider selector
- Conversation history saved in the browser
- Multiple model choices
- Voice input where the browser supports Web Speech API
- Secure server-side provider API calls through Cloudflare Workers
- GitHub Pages deployment on pushes to `main`

### Current limitations

This first version supports text conversations. Image understanding, PDF uploads, web search, voice output, account login, cloud-synced chat history and streaming responses are not implemented yet. Chat history is stored locally in the user's browser. QUBIT AI is an application that calls existing AI models; it is not a newly trained foundation model or a quantum computer.

## Architecture

```text
Browser
  └── GitHub Pages (index.html)
        └── HTTPS request to Cloudflare Worker
              ├── Gemini API (GEMINI_API_KEY)
              └── OpenAI API (OPENAI_API_KEY)
```

## 1. Publish the website with GitHub Pages

1. Open this repository: https://github.com/sanju-codes/sanjuaitrades
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, select **GitHub Actions** as the source.
4. The `Deploy QUBIT AI website` workflow will publish the site after a push to `main`.
5. Website URL: https://sanju-codes.github.io/sanjuaitrades/

If Pages has already been enabled for this repository, the next successful workflow run should publish the new QUBIT AI interface.

## 2. Deploy the backend on Cloudflare Workers

The GitHub Pages website cannot safely store provider API keys. Deploy `worker.js` as a Cloudflare Worker.

1. Sign in to https://dash.cloudflare.com/ and open **Workers & Pages**.
2. Choose **Create application → Create Worker**.
3. Name it `qubit-ai-api` and deploy the starter Worker.
4. Open the Worker editor and replace its code with the complete contents of this repository's `worker.js`. Save and deploy.
5. Open the Worker **Settings → Variables and Secrets**.
6. Add at least one provider key as an encrypted secret:
   - `GEMINI_API_KEY` — Google AI Studio API key
   - `OPENAI_API_KEY` — OpenAI API key
7. Copy the Worker URL. It will look similar to `https://qubit-ai-api.<your-subdomain>.workers.dev`.
8. Open QUBIT AI, choose **AI connection settings**, paste the Worker URL and save.
9. Select the provider whose secret you configured and send a test message.

The Worker health endpoint is `https://YOUR-WORKER-URL/health`. It should return JSON with `"ok": true`.

Provider API usage may cost money and is subject to each provider's account, model availability, quotas and pricing. GitHub Pages and Cloudflare Workers may have free tiers, but free quotas and terms can change.

## 3. Model choices

| Provider | Model |
|---|---|
| Google Gemini | `gemini-2.5-flash` |
| Google Gemini | `gemini-2.5-pro` |
| OpenAI | `gpt-4.1-mini` |
| OpenAI | `gpt-4.1` |

Model access depends on the provider account and current API availability. If a model is unavailable to your account, choose another model in the interface or update the allowlist in `worker.js`.

## Security checklist before public launch

- Never put provider API keys in `index.html`, GitHub files, browser storage, screenshots, issues or chat messages.
- Store keys only as encrypted Cloudflare Worker secrets.
- Set up Cloudflare rate limiting / abuse protection for `/api/chat` before sharing the public website. The Worker validates request size and message format but this starter version does not include account authentication or persistent per-user quotas.
- Monitor provider usage and configure billing limits/alerts where available.
- Rotate any key that has ever been committed or exposed.
- Do not use an unrestricted provider key with a public endpoint.

## Repository structure

```text
.
├── index.html                    # QUBIT AI chat interface
├── worker.js                     # Server-side Gemini/OpenAI API proxy
├── README.md
└── .github/
    └── workflows/
        └── pages.yml             # GitHub Pages deployment
```

## Development roadmap

1. Text chat with multiple model providers — **MVP**
2. Streaming responses and improved Markdown rendering
3. Image upload and vision models
4. PDF/document upload and analysis
5. Web search with source citations
6. Voice conversations and text-to-speech
7. Optional accounts and encrypted cloud-synced history

## License

No license has been specified. All rights remain with the repository owner unless a license is added.
