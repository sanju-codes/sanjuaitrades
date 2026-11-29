const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Access-Control-Max-Age": "86400"
};

const json = (data, status = 200) => new Response(JSON.stringify(data), {
  status,
  headers: { ...corsHeaders, "Content-Type": "application/json; charset=utf-8" }
});

const allowedModels = {
  gemini: new Set(["gemini-2.5-flash", "gemini-2.5-pro"]),
  openai: new Set(["gpt-4.1-mini", "gpt-4.1"])
};

const recentRequests = new Map();\n\nfunction isRateLimited(request) {\n  const ip = request.headers.get("CF-Connecting-IP") || "unknown";\n  const now = Date.now();\n  const recent = (recentRequests.get(ip) || []).filter(time => now - time < 60_000);\n  if (recent.length >= 10) { recentRequests.set(ip, recent); return true; }\n  recent.push(now);\n  recentRequests.set(ip, recent);\n  if (recentRequests.size > 2000) {\n    for (const [key, times] of recentRequests) if (!times.some(time => now - time < 60_000)) recentRequests.delete(key);\n  }\n  return false;\n}\n\nconst systemPrompt = `You are QUBIT AI, a helpful, accurate and thoughtful AI assistant. Answer clearly and directly. Match the user's language when practical. Be honest about uncertainty and never claim to have performed actions you did not perform. For medical, legal, financial or safety topics, provide careful general information and encourage qualified professional advice when appropriate.`;

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders });

    const url = new URL(request.url);
    if (url.pathname === "/health" && request.method === "GET") {
      return json({ ok: true, service: "QUBIT AI API", version: "1.0.0" });
    }
    if (url.pathname !== "/api/chat") return json({ error: "Not found" }, 404);
    if (request.method !== "POST") return json({ error: "Method not allowed" }, 405);

    let body;
    try {
      const raw = await request.text();
      if (raw.length > 120_000) return json({ error: "Request is too large. Keep messages under 120 KB." }, 413);
      body = JSON.parse(raw);
    } catch {
      return json({ error: "Invalid JSON request." }, 400);
    }

    const provider = body.provider;
    const model = body.model;
    const messages = body.messages;
    if (!Object.hasOwn(allowedModels, provider)) return json({ error: "Choose Gemini or OpenAI." }, 400);
    if (!allowedModels[provider].has(model)) return json({ error: "This model is not allowed by the API." }, 400);
    if (!Array.isArray(messages) || messages.length < 1 || messages.length > 30) {
      return json({ error: "Send between 1 and 30 conversation messages." }, 400);
    }

    const clean = [];
    for (const message of messages) {
      if (!message || !["user", "assistant"].includes(message.role) || typeof message.content !== "string") {
        return json({ error: "Invalid message format." }, 400);
      }
      const content = message.content.trim();
      if (!content || content.length > 20_000) return json({ error: "Each message must contain 1–20,000 characters." }, 400);
      clean.push({ role: message.role, content });
    }
    if (clean[clean.length - 1].role !== "user") return json({ error: "The latest message must be from the user." }, 400);

    try {
      let reply;
      if (provider === "gemini") {
        if (!env.GEMINI_API_KEY) return json({ error: "Gemini is not configured. Add GEMINI_API_KEY to your Cloudflare Worker secrets." }, 503);
        const contents = clean.map(m => ({
          role: m.role === "assistant" ? "model" : "user",
          parts: [{ text: m.content }]
        }));
        const upstream = await fetch(
          `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
            body: JSON.stringify({
              systemInstruction: { parts: [{ text: systemPrompt }] },
              contents,
              generationConfig: { temperature: 0.7, maxOutputTokens: 4096 }
            })
          }
        );
        const data = await upstream.json();
        if (!upstream.ok) return json({ error: data.error?.message || "Gemini API request failed." }, upstream.status);
        reply = data.candidates?.[0]?.content?.parts?.map(p => p.text || "").join("").trim();
      } else {
        if (!env.OPENAI_API_KEY) return json({ error: "OpenAI is not configured. Add OPENAI_API_KEY to your Cloudflare Worker secrets." }, 503);
        const upstream = await fetch("https://api.openai.com/v1/chat/completions", {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${env.OPENAI_API_KEY}`,
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            model,
            messages: [{ role: "system", content: systemPrompt }, ...clean],
            temperature: 0.7,
            max_tokens: 4096
          })
        });
        const data = await upstream.json();
        if (!upstream.ok) return json({ error: data.error?.message || "OpenAI API request failed." }, upstream.status);
        reply = data.choices?.[0]?.message?.content?.trim();
      }
      if (!reply) return json({ error: "The AI provider returned an empty response. Try again." }, 502);
      return json({ reply, provider, model });
    } catch (error) {
      return json({ error: "Unable to reach the AI provider. Please retry shortly." }, 502);
    }
  }
};