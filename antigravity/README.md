## Antigravity Sales Funnel Agent Orchestrator

This module implements the requested system:

- **Owner Dashboard (React)** for `Sitemap_Data`, `Money_Pages`, and `The_Goal`.
- **Funnel Depth state (D=0..5)** and URL-aware Nudge Engine.
- **Human hand-off trigger** when confidence `< 0.7` or user asks "Is a human there?".
- **WebSocket event** (`human_required`) for human-agent dashboards.
- **Multi-LLM Adapter** that supports `OpenAI`, `Gemini/Vertex`, and `Claude` via `process.env.USER_PROVIDER`.
- **API key toggle** using request header `X-Custom-AI-Key`.

### Key Files

- `core/FunnelAgent.js` – conversion brain and nudge strategy.
- `backend/llmProviders.js` – modular provider routing.
- `backend/routes/chatRoute.js` – Node/Express route for chat orchestration.
- `backend/events/humanHandoff.js` – hand-off trigger + websocket emitter.
- `frontend/src/components/OwnerDashboard.jsx` – owner funnel configuration UI.
- `frontend/src/components/LiveChatDashboard.jsx` – live alert dashboard with browser notifications.
- `frontend/src/services/sitemapDiscovery.js` – Google query helper for sitemap discovery workflow.

### Express Integration Example

```js
const express = require("express");
const http = require("http");
const { Server } = require("socket.io");
const { createChatRouter } = require("./backend/routes/chatRoute");

const app = express();
const server = http.createServer(app);
const io = new Server(server, { cors: { origin: "*" } });

app.use(express.json());
app.use("/api", createChatRouter({
  socketServer: io,
  ownerConfig: {
    sitemapData: ["/", "/pricing", "/checkout"],
    moneyPages: ["/pricing", "/checkout"],
    goal: "Increase demo-to-paid conversion rate"
  }
}));

server.listen(3001);
```
