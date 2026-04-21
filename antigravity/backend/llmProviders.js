class BaseProvider {
  constructor({ apiKey, model }) {
    this.apiKey = apiKey;
    this.model = model;
  }

  async complete() {
    throw new Error("complete() must be implemented by provider adapters.");
  }
}

class OpenAIProvider extends BaseProvider {
  async complete({ prompt, system }) {
    // Replace this stub with the OpenAI SDK call.
    return { text: `[OpenAI:${this.model}] ${system}\n\n${prompt}`, confidence: 0.85 };
  }
}

class GeminiProvider extends BaseProvider {
  async complete({ prompt, system }) {
    // Replace this stub with Google Gemini / Vertex SDK call.
    return { text: `[Gemini:${this.model}] ${system}\n\n${prompt}`, confidence: 0.84 };
  }
}

class ClaudeProvider extends BaseProvider {
  async complete({ prompt, system }) {
    // Replace this stub with Anthropic SDK call.
    return { text: `[Claude:${this.model}] ${system}\n\n${prompt}`, confidence: 0.83 };
  }
}

class MultiLLMAdapter {
  constructor({ defaultProvider = process.env.USER_PROVIDER || "openai", apiKey, model }) {
    this.defaultProvider = defaultProvider.toLowerCase();
    this.apiKey = apiKey;
    this.model = model || "default";
  }

  initializeProvider(providerType = this.defaultProvider, overrideApiKey) {
    const normalized = String(providerType || this.defaultProvider).toLowerCase();
    const effectiveKey = overrideApiKey || this.apiKey;

    if (normalized === "openai") {
      return new OpenAIProvider({ apiKey: effectiveKey, model: this.model });
    }

    if (normalized === "gemini" || normalized === "vertex") {
      return new GeminiProvider({ apiKey: effectiveKey, model: this.model });
    }

    if (normalized === "claude" || normalized === "anthropic") {
      return new ClaudeProvider({ apiKey: effectiveKey, model: this.model });
    }

    throw new Error(`Unsupported provider: ${providerType}`);
  }
}

module.exports = {
  BaseProvider,
  OpenAIProvider,
  GeminiProvider,
  ClaudeProvider,
  MultiLLMAdapter
};
