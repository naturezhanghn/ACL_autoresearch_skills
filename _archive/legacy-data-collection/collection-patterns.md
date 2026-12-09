# ACL Collection Patterns

Use these patterns to design a bounded source map. Actor IDs are starting points;
always fetch the current schema before running.

## Public Social Discourse

Use for opinion, stance, argument, code-switching, community language, or
public-event corpora.

| Source | Candidate Actor | Useful fields | Main risks |
|---|---|---|---|
| X/Twitter | `apidojo/tweet-scraper` | text, author, time, URL, engagement | API access, deleted posts, bot amplification |
| Reddit | `trudax/reddit-scraper-lite` | title, body, subreddit, time, score, comments | thread dependence, community norms, usernames |
| YouTube | `streamers/youtube-scraper` | title, description, time, channel, URL | comments require a second collection step |
| TikTok | `clockworks/tiktok-scraper` | caption, author, time, metrics, URL | short text, multimodal context, volatile items |
| Instagram | `apify/instagram-post-scraper` | caption, author, time, media URL | login/cookie constraints, limited text |
| Facebook | `apify/facebook-posts-scraper` | post text, time, page, reactions | access variability, mixed languages |

Collection rules:

- define query terms, handles, communities, and a time window;
- collect posts and comments as separate units when they require different
  labels;
- keep author identifiers out of model inputs unless the construct requires
  them;
- sample by time and source rather than taking the platform's default ranking;
- record language and platform metadata before normalization;
- avoid treating engagement as annotation or ground truth.

## Review And Feedback Corpora

Use for opinion summarization, aspect extraction, helpfulness, or public-service
feedback.

| Source | Candidate Actor | Useful fields | Main risks |
|---|---|---|---|
| Google Play | a current Play Store review Actor; otherwise `apify/playwright-scraper` | text, stars, date, app version | rendering failures, rating bias |
| Google Maps reviews | `compass/Google-Maps-Reviews-Scraper` | text, stars, date, business category | personal data, business selection bias |
| Yelp | `tri_angle/yelp-review-scraper` | text, rating, date, URL | terms and redistribution limits |
| App/product reviews | a current dedicated Actor from actor search | text, rating, version, date | fake reviews, near-duplicates |

Collection rules:

- preserve the rating and date before filtering;
- stratify by rating and time rather than taking only negative reviews;
- separate reviews of different business categories or products;
- remove reviewer names and profile URLs from released text;
- declare whether star labels are used as supervision or only as metadata.

## Web And Document Corpora

Use for retrieval corpora, domain-language samples, factual support, or
document-grounded evaluation.

| Need | Candidate Actor | Useful fields | Main risks |
|---|---|---|---|
| Crawl a site | `apify/website-content-crawler` | URL, title, text, markdown, metadata | template boilerplate, navigation text |
| Enumerate a sitemap | `apify/sitemap-extractor` | discovered URLs | pagination and low-value pages |
| Fetch a known page | `apify/rag-web-browser` | clean text, URL, title | one-page scope, truncation |
| Search result discovery | `apify/google-search-scraper` | query, result URL, title, snippet | ranking bias, region/device effects |
| News/article extraction | `lukaskrivka/article-extractor-smart` | title, text, author, date, URL | paywalls and partial text |

Collection rules:

- record the seed URLs, crawl depth, path filters, and language filters;
- remove navigation, cookie banners, and repeated boilerplate;
- preserve document boundaries and canonical URLs;
- deduplicate near-identical templates;
- keep article date and source when temporal claims matter;
- do not use snippets as substitutes for the source document.

## Search And Trend Context

Use for query expansion, temporal context, or sampling frames. These sources
usually define a sampling frame; they are rarely the research corpus by
themselves.

| Source | Candidate Actor | Useful fields | Main risks |
|---|---|---|---|
| Google Search | `apify/google-search-scraper` | query, rank, URL, title, snippet | personalization, ranking changes |
| Google Trends | `apify/google-trends-scraper` | timeline, related queries/topics, geography | relative indices, sampling changes |
| Cross-platform hashtags | `apify/social-media-hashtag-research` | posts count, related tags, top posts | platform-specific popularity |

Record country, device, language, date, and query exactly. Do not treat a trend
index as an absolute count.

## Multi-Actor Pipeline

1. Create one input file per Actor.
2. Run the pilot on the smallest informative sample.
3. Save each run and dataset ID separately.
4. Normalize into a common item schema with a source-specific raw reference.
5. deduplicate within and across sources.
6. Freeze the snapshot before annotating or splitting.
7. Hand the artifact to the parent data gate.

Never join sources on a display name alone. Use canonical URLs or source IDs and
document the join key.
