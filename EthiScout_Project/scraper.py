"""
EthiScout Scraper — Public API data fetchers (no OAuth required)
"""
import requests, os, time

HEADERS = {"User-Agent": "EthiScout/1.0 (academic-project)"}
GH_TOKEN = os.getenv("GITHUB_TOKEN", "")

def _gh_headers():
    h = dict(HEADERS)
    if GH_TOKEN:
        h["Authorization"] = f"token {GH_TOKEN}"
    return h

# ── GitHub ──────────────────────────────────
def fetch_github(username: str) -> dict:
    base = "https://api.github.com"
    try:
        user_r = requests.get(f"{base}/users/{username}", headers=_gh_headers(), timeout=10)
        if user_r.status_code != 200:
            return {"error": f"GitHub user not found ({user_r.status_code})"}
        user = user_r.json()

        repos_r = requests.get(f"{base}/users/{username}/repos?per_page=10&sort=updated",
                               headers=_gh_headers(), timeout=10)
        repos = repos_r.json() if repos_r.ok else []

        # Collect commit messages from top 3 repos
        texts = []
        for repo in repos[:3]:
            rname = repo.get("name", "")
            commits_r = requests.get(f"{base}/repos/{username}/{rname}/commits?per_page=10",
                                     headers=_gh_headers(), timeout=10)
            if commits_r.ok:
                for c in commits_r.json():
                    msg = c.get("commit", {}).get("message", "")
                    if msg:
                        texts.append(msg)
            time.sleep(0.3)

        return {
            "username": username,
            "name": user.get("name", username),
            "public_repos": user.get("public_repos", 0),
            "followers": user.get("followers", 0),
            "bio": user.get("bio", ""),
            "texts": texts[:30],
            "repos": [{"name": r.get("name"), "stars": r.get("stargazers_count", 0),
                       "language": r.get("language", "N/A")} for r in repos[:6]],
        }
    except Exception as e:
        return {"error": str(e)}

# ── Reddit ───────────────────────────────────
def fetch_reddit(username: str) -> dict:
    url = f"https://www.reddit.com/user/{username}/comments.json?limit=50"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            return {"error": f"Reddit fetch failed ({r.status_code})"}
        data = r.json()
        children = data.get("data", {}).get("children", [])
        texts, subreddits = [], []
        for c in children:
            body = c["data"].get("body", "")
            sr   = c["data"].get("subreddit", "")
            if body and body != "[deleted]":
                texts.append(body)
                subreddits.append(sr)
        # Basic account karma
        about_r = requests.get(f"https://www.reddit.com/user/{username}/about.json",
                               headers=HEADERS, timeout=10)
        karma = 0
        if about_r.ok:
            karma = about_r.json().get("data", {}).get("comment_karma", 0)
        return {"username": username, "texts": texts[:30],
                "comment_karma": karma, "top_subreddits": list(set(subreddits))[:8]}
    except Exception as e:
        return {"error": str(e)}

# ── YouTube ──────────────────────────────────
def fetch_youtube(channel_id: str, api_key: str = "") -> dict:
    if not api_key:
        # Fallback: return placeholder so app still works without key
        return {
            "channel_id": channel_id,
            "title": "YouTube (API key not provided)",
            "subscribers": "N/A",
            "total_views": "N/A",
            "video_count": "N/A",
            "texts": [],
            "note": "Add YOUTUBE_API_KEY env var for real data."
        }
    base = "https://www.googleapis.com/youtube/v3"
    try:
        ch = requests.get(f"{base}/channels?part=snippet,statistics&id={channel_id}&key={api_key}",
                          timeout=10)
        if not ch.ok or not ch.json().get("items"):
            return {"error": "Channel not found"}
        item  = ch.json()["items"][0]
        stats = item.get("statistics", {})
        snip  = item.get("snippet", {})
        # Grab recent video titles/descriptions for sentiment
        search = requests.get(
            f"{base}/search?part=snippet&channelId={channel_id}&maxResults=10"
            f"&order=date&type=video&key={api_key}", timeout=10)
        texts = []
        if search.ok:
            for v in search.json().get("items", []):
                s = v.get("snippet", {})
                texts.append(s.get("title", "") + " " + s.get("description", ""))
        return {
            "channel_id": channel_id,
            "title": snip.get("title", channel_id),
            "subscribers": stats.get("subscriberCount", "N/A"),
            "total_views": stats.get("viewCount", "N/A"),
            "video_count": stats.get("videoCount", "N/A"),
            "texts": texts,
        }
    except Exception as e:
        return {"error": str(e)}

# ── Kaggle ────────────────────────────────────
def fetch_kaggle(username: str) -> dict:
    """Uses Kaggle public JSON endpoint (no auth needed for public profiles)."""
    url = f"https://www.kaggle.com/{username}.json"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            d = r.json()
            return {
                "username": username,
                "displayName": d.get("displayName", username),
                "tier": d.get("currentRankingTier", "N/A"),
                "totalVotes": d.get("totalVotes", 0),
                "notebooksCount": d.get("notebooksCount", 0),
                "datasetsCount": d.get("datasetsCount", 0),
                "discussionsCount": d.get("discussionsCount", 0),
                "texts": [d.get("bio", "")],
            }
        # Fallback scrape from meta tags
        page = requests.get(f"https://www.kaggle.com/{username}", headers=HEADERS, timeout=10)
        return {
            "username": username,
            "tier": "N/A",
            "totalVotes": 0,
            "notebooksCount": 0,
            "texts": [],
            "note": "Profile may be private or Kaggle blocked the request."
        }
    except Exception as e:
        return {"error": str(e)}
