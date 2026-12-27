"""پیدا کردن منبع واقعی از Wikipedia و OpenAlex (مقاله‌های علمی)."""
import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict

from app.llm import get_structured_llm


class SearchQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    english_query: str


def _get_json(url: str, params: dict) -> dict:
    request = Request(f"{url}?{urlencode(params)}",
                      headers={"User-Agent": "student-assistant/1.0"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def search_wikipedia(query: str) -> list:
    data = _get_json("https://en.wikipedia.org/w/api.php", {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": query, "gsrlimit": 3, "prop": "extracts|info",
        "exintro": 1, "explaintext": 1, "exlimit": "max", "inprop": "url"})
    pages = data.get("query", {}).get("pages", {}).values()
    return [{"title": p["title"], "url": p["fullurl"], "text": p.get("extract", "")}
            for p in sorted(pages, key=lambda p: p["index"])]


def search_openalex(query: str) -> list:
    params = {"search": query, "per_page": 4, "filter": "has_abstract:true"}
    if key := os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = key
    results = []
    for work in _get_json("https://api.openalex.org/works", params).get("results", []):
        # چکیده به شکل «کلمه: جایگاه‌ها» می‌آید و باید دوباره مرتب شود
        index = work.get("abstract_inverted_index") or {}
        words = sorted((pos, word) for word, places in index.items() for pos in places)
        results.append({
            "title": f"{work.get('display_name')} ({work.get('publication_year')})",
            "url": work.get("doi") or work.get("id"),
            "text": " ".join(word for _, word in words)})
    return results


def find_sources(topic: str, reference: str) -> list:
    query = get_structured_llm(SearchQuery).invoke(
        "Write a short English search query (2-6 words) for this study topic.\n"
        f"Topic: {topic}\nBook or article: {reference}").english_query
    sources = []
    for search in (search_wikipedia, search_openalex):
        try:
            sources += search(query)
        except Exception as error:  # اگر یکی در دسترس نبود، دیگری استفاده شود
            print(f"{search.__name__}: {error}")
    return [{**s, "text": s["text"][:1500]} for s in sources if len(s["text"]) > 200][:6]
