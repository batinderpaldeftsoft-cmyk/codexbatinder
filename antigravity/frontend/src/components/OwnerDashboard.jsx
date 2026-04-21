import { useMemo, useState } from "react";
import { discoverSitemapFromGoogle } from "../services/sitemapDiscovery";

export function OwnerDashboard({ onSave }) {
  const [domain, setDomain] = useState("");
  const [sitemapData, setSitemapData] = useState("");
  const [moneyPages, setMoneyPages] = useState("");
  const [goal, setGoal] = useState("");

  const parsedConfig = useMemo(() => {
    const parseLines = (value) =>
      value
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean);

    return {
      sitemapData: parseLines(sitemapData),
      moneyPages: parseLines(moneyPages),
      goal
    };
  }, [goal, moneyPages, sitemapData]);

  async function handleAutoDiscover() {
    if (!domain) {
      return;
    }

    const result = await discoverSitemapFromGoogle(domain);
    window.alert(result.instructions);
  }

  function handleSubmit(event) {
    event.preventDefault();
    onSave(parsedConfig);
  }

  return (
    <form onSubmit={handleSubmit} className="owner-dashboard">
      <h2>Funnel Hierarchy Setup</h2>

      <label>
        Website Domain
        <input
          placeholder="yourwebsite.com"
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
        />
      </label>

      <button type="button" onClick={handleAutoDiscover}>
        Auto-Discover Sitemap
      </button>

      <label>
        Sitemap_Data (one URL per line)
        <textarea
          rows={6}
          value={sitemapData}
          onChange={(e) => setSitemapData(e.target.value)}
        />
      </label>

      <label>
        Money_Pages (one URL per line)
        <textarea
          rows={4}
          value={moneyPages}
          onChange={(e) => setMoneyPages(e.target.value)}
        />
      </label>

      <label>
        The_Goal
        <input
          placeholder="Convert pricing page visitors into demo bookings"
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
        />
      </label>

      <button type="submit">Save Funnel Config</button>
    </form>
  );
}
