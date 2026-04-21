function shouldTriggerHumanHandoff({ confidenceScore, userPrompt }) {
  const lowConfidence = typeof confidenceScore === "number" && confidenceScore < 0.7;
  const humanRequested = /is a human there\??/i.test(userPrompt || "");

  return lowConfidence || humanRequested;
}

function emitHumanHandoff({ socketServer, sessionId, reason, context }) {
  if (!socketServer) {
    return;
  }

  socketServer.emit("human_required", {
    sessionId,
    reason,
    context,
    createdAt: new Date().toISOString()
  });
}

module.exports = {
  shouldTriggerHumanHandoff,
  emitHumanHandoff
};
