import requests
from bs4 import BeautifulSoup
import time
import re
import wikipediaapi
from urllib.parse import urlparse


class WebScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "DenIA/1.0 (Professional AI Assistant; +https://github.com/denia-ai)"
        })
        self.session.timeout = 15
        self.wiki = wikipediaapi.Wikipedia(
            language="es",
            user_agent="DenIA/1.0 (learning assistant)"
        )

    def fetch_html(self, url, timeout=15):
        try:
            resp = self.session.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as e:
            return None

    def extract_text(self, html, max_length=None):
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"\n+", "\n", text)

        if max_length and len(text) > max_length:
            text = text[:max_length]

        return text.strip()

    def extract_links(self, html, base_url, domain_only=False):
        soup = BeautifulSoup(html, "html.parser")
        links = set()
        parsed_base = urlparse(base_url)

        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith("#") or href.startswith("javascript:"):
                continue
            if href.startswith("/"):
                href = f"{parsed_base.scheme}://{parsed_base.netloc}{href}"
            elif not href.startswith("http"):
                href = f"{parsed_base.scheme}://{parsed_base.netloc}/{href}"

            if domain_only:
                parsed_href = urlparse(href)
                if parsed_href.netloc != parsed_base.netloc:
                    continue

            links.add(href)

        return list(links)

    def fetch_page_text(self, url):
        html = self.fetch_html(url)
        if html:
            return self.extract_text(html)
        return ""

    def crawl(self, start_url, max_pages=5, delay=0.3, domain_only=True):
        visited = set()
        to_visit = [start_url]
        results = {}

        while to_visit and len(visited) < max_pages:
            url = to_visit.pop(0)
            if url in visited:
                continue

            html = self.fetch_html(url)
            if html is None:
                visited.add(url)
                continue

            text = self.extract_text(html)
            if len(text) > 200:
                results[url] = text

            links = self.extract_links(html, url, domain_only=domain_only)
            for link in links:
                if link not in visited and link not in to_visit:
                    to_visit.append(link)

            visited.add(url)
            time.sleep(delay)

        return results

    def learn_wikipedia(self, topic, depth=0):
        page = self.wiki.page(topic)
        if not page.exists():
            similar = self._search_wiki(topic)
            if similar:
                page = self.wiki.page(similar[0])
            if not page or not page.exists():
                return {}

        results = {page.fullurl: page.text[:10000]}

        if depth > 0:
            links = list(page.links.keys())[:depth * 5]
            for link_title in links:
                try:
                    sub = self.wiki.page(link_title)
                    if sub.exists():
                        results[sub.fullurl] = sub.text[:5000]
                except Exception:
                    continue
                time.sleep(0.1)

        return results

    def _search_wiki(self, query):
        try:
            search_url = f"https://es.wikipedia.org/w/api.php?action=opensearch&search={requests.utils.quote(query)}&limit=5&format=json"
            resp = self.session.get(search_url, timeout=10)
            if resp.ok:
                data = resp.json()
                if len(data) > 1 and data[1]:
                    return data[1]
        except Exception:
            pass
        return []

    def discover_topics(self, seed_url):
        html = self.fetch_html(seed_url)
        if not html:
            return []
        text = self.extract_text(html)
        words = re.findall(r'\b[A-Z][a-záéíóúñ]{2,}\b', text)
        freq = {}
        for w in words:
            if len(w) > 3:
                freq[w] = freq.get(w, 0) + 1
        topics = [w for w, c in sorted(freq.items(), key=lambda x: -x[1]) if c >= 2]
        return topics[:30]

    def search_web(self, query, num_results=5):
        try:
            from googlesearch import search
            return list(search(query, num_results=num_results))
        except ImportError:
            pass
        except Exception:
            pass

        try:
            search_url = (
                f"https://es.wikipedia.org/w/api.php?"
                f"action=opensearch&search={requests.utils.quote(query)}"
                f"&limit={num_results}&format=json"
            )
            resp = self.session.get(search_url, timeout=10)
            if resp.ok:
                data = resp.json()
                if len(data) > 3 and data[3]:
                    return data[3]
                elif len(data) > 1 and data[1]:
                    base = "https://es.wikipedia.org/wiki/"
                    return [f"{base}{requests.utils.quote(t)}" for t in data[1]]
        except Exception:
            pass

        return [f"https://es.wikipedia.org/wiki/{requests.utils.quote(query)}"]
