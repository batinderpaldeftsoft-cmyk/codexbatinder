class FunnelAgent {
  constructor(ownerConfig) {
    this.moneyPages = ownerConfig.moneyPages || [];
    this.businessGoal = ownerConfig.goal || "Drive qualified leads to conversion pages.";
    this.sitemapData = ownerConfig.sitemapData || [];
    this.funnelStep = 0; // D=0 visitor, D=5 lead
    this.maxDepth = 5;
  }

  setFunnelDepth(depth) {
    this.funnelStep = Math.max(0, Math.min(this.maxDepth, depth));
    return this.funnelStep;
  }

  incrementDepth() {
    return this.setFunnelDepth(this.funnelStep + 1);
  }

  calculateNextNudge(currentUrl) {
    if (this.moneyPages.includes(currentUrl)) {
      return "Assist with final friction points (security, pricing, guarantees).";
    }

    const primaryMoneyPage = this.moneyPages[0] || "/";
    return `Answer questions but bridge the conversation toward: ${primaryMoneyPage}`;
  }

  getDepthLabel() {
    const labels = {
      0: "Visitor",
      1: "Aware",
      2: "Interested",
      3: "Considering",
      4: "Intent",
      5: "Lead"
    };

    return labels[this.funnelStep] || "Visitor";
  }

  buildSystemInstruction(currentUrl) {
    const nudge = this.calculateNextNudge(currentUrl);

    return `
You are a conversion-focused sales assistant.
Goal: ${this.businessGoal}.
Current funnel depth (D): ${this.funnelStep} (${this.getDepthLabel()}).
Strategy: If the user is curious, educate. If the user is comparing, prove value.
If the user is stuck, offer a human call.
Nudge policy: ${nudge}
ALWAYS end with a subtle call to action toward the Money Page.
`.trim();
  }

  async generateResponse({ userPrompt, providerAdapter, currentUrl }) {
    if (!providerAdapter) {
      throw new Error("providerAdapter is required to generate a response.");
    }

    return providerAdapter.complete({
      prompt: userPrompt,
      system: this.buildSystemInstruction(currentUrl)
    });
  }
}

module.exports = { FunnelAgent };
