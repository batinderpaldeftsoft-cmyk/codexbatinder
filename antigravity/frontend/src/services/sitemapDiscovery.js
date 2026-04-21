export async function discoverSitemapFromGoogle(domain) {
  const queryUrl = `https://www.google.com/search?q=${encodeURIComponent(`site:${domain}`)}`;

  return {
    queryUrl,
    instructions:
      `Browse ${queryUrl} and map discovered URLs into Sitemap_Data for owner approval.`
  };
}
