# Actor index

Curated starting points for research data collection. For input schemas, fetch
dynamically:

```bash
apify actors info "ACTOR_ID" \
  --user-agent apify-agent-skills/apify-ultimate-scraper --input --json
```

Tiers: `apify` = Apify-maintained (prefer when it meets the same need);
`community` = community-maintained (fill gaps). Always verify the current
schema, pricing, and deprecation status. Actor IDs and prices change.

This index intentionally omits contact enrichment, lead generation, advertising
intelligence, real-estate, and SEO tooling. They are outside this skill's
research-data scope.

## Instagram

| Actor | Tier | Best for |
|-------|------|----------|
| apify/instagram-scraper | apify | posts and public profile data |
| apify/instagram-post-scraper | apify | posts and engagement metrics |
| apify/instagram-comment-scraper | apify | post and reel comments |
| apify/instagram-hashtag-scraper | apify | posts by hashtag |
| apify/instagram-reel-scraper | apify | reels and transcripts |
| apify/instagram-api-scraper | apify | API-based collection without login |

## Facebook

| Actor | Tier | Best for |
|-------|------|----------|
| apify/facebook-posts-scraper | apify | public page posts |
| apify/facebook-comments-scraper | apify | comment extraction |
| apify/facebook-groups-scraper | apify | public group content |
| apify/facebook-search-scraper | apify | public page search |
| apify/facebook-reviews-scraper | apify | public page reviews |

## TikTok

| Actor | Tier | Best for |
|-------|------|----------|
| clockworks/tiktok-scraper | apify | public videos and metadata |
| clockworks/tiktok-comments-scraper | apify | video comments |
| clockworks/tiktok-hashtag-scraper | apify | videos by hashtag |
| clockworks/tiktok-trends-scraper | apify | trending content |
| clockworks/tiktok-discover-scraper | apify | discover by hashtag |

## YouTube

| Actor | Tier | Best for |
|-------|------|----------|
| streamers/youtube-scraper | apify | videos and metadata |
| streamers/youtube-comments-scraper | apify | video comments |
| curious_coder/youtube-transcript-scraper | community | transcripts and captions |

## X/Twitter

| Actor | Tier | Best for |
|-------|------|----------|
| apidojo/tweet-scraper | community | tweet search |
| apidojo/twitter-user-scraper | community | public user profiles |
| apidojo/twitter-list-scraper | community | tweets from public lists |

## Reddit and other public forums

| Actor | Tier | Best for |
|-------|------|----------|
| trudax/reddit-scraper-lite | community | posts and comments |
| tri_angle/telegram-scraper | apify | public Telegram messages |
| tri_angle/truth-scraper | apify | public Truth Social posts |

## Google Search and Trends

| Actor | Tier | Best for |
|-------|------|----------|
| apify/google-search-scraper | apify | search-result discovery |
| apify/google-trends-scraper | apify | relative trend indices |
| tri_angle/bing-search-scraper | apify | Bing search results |

## Public reviews

| Actor | Tier | Best for |
|-------|------|----------|
| compass/Google-Maps-Reviews-Scraper | apify | public place reviews |
| tri_angle/yelp-review-scraper | apify | public Yelp reviews |
| tri_angle/get-tripadvisor-urls | apify | TripAdvisor URL discovery |
| tri_angle/airbnb-reviews-scraper | apify | public rental reviews |
| tri_angle/hotel-review-aggregator | apify | multi-platform hotel reviews |

## Content and web crawling

| Actor | Tier | Best for |
|-------|------|----------|
| apify/website-content-crawler | apify | clean text from a site |
| apify/rag-web-browser | apify | one-page retrieval for RAG-style corpora |
| apify/web-scraper | apify | general page extraction |
| apify/cheerio-scraper | apify | fast HTML parsing |
| apify/playwright-scraper | apify | JavaScript-heavy sites |
| apify/sitemap-extractor | apify | URL discovery from sitemaps |
| lukaskrivka/article-extractor-smart | community | article text extraction |

## Selection rule

Choose the narrowest Actor that returns the fields required by the research
construct. Prefer an Apify-maintained Actor when it meets the same collection
need. Record why the selected Actor fits and why the alternatives were rejected.
