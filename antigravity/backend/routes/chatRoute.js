const express = require("express");
const { FunnelAgent } = require("../../core/FunnelAgent");
const { MultiLLMAdapter } = require("../llmProviders");
const { shouldTriggerHumanHandoff, emitHumanHandoff } = require("../events/humanHandoff");

function createChatRouter({ socketServer, ownerConfig }) {
  const router = express.Router();

  router.post("/chat", async (req, res, next) => {
    try {
      const {
        prompt,
        currentUrl,
        sessionId,
        providerType,
        ownerOverride
      } = req.body;

      const customApiKey = req.header("X-Custom-AI-Key");
      const resolvedProvider = providerType || process.env.USER_PROVIDER || "gemini";

      const agent = new FunnelAgent(ownerOverride || ownerConfig);
      const adapterFactory = new MultiLLMAdapter({
        defaultProvider: resolvedProvider,
        apiKey: customApiKey || process.env.DEFAULT_PROVIDER_KEY,
        model: process.env.DEFAULT_MODEL || "default"
      });

      const providerAdapter = adapterFactory.initializeProvider(resolvedProvider, customApiKey);
      const llmResult = await agent.generateResponse({
        userPrompt: prompt,
        providerAdapter,
        currentUrl
      });

      const confidence = llmResult.confidence ?? 0.5;
      const needsHuman = shouldTriggerHumanHandoff({
        confidenceScore: confidence,
        userPrompt: prompt
      });

      if (needsHuman) {
        emitHumanHandoff({
          socketServer,
          sessionId,
          reason: confidence < 0.7 ? "LOW_CONFIDENCE" : "USER_REQUESTED_HUMAN",
          context: {
            prompt,
            currentUrl,
            confidence
          }
        });
      }

      res.json({
        response: llmResult.text,
        confidence,
        funnelDepth: agent.funnelStep,
        needsHuman
      });
    } catch (error) {
      next(error);
    }
  });

  return router;
}

module.exports = { createChatRouter };
