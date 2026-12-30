import asyncio
import os
import re
import shutil
import socket
import subprocess
import tempfile
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse
import aiohttp
import httpx
from bs4 import BeautifulSoup
from services.chunking import chunker


class _CDPRenderer:
    """
    Lightweight persistent Chrome DevTools Protocol (CDP) renderer over aiohttp.
    Renders JS-heavy SPAs in ~2-4s without hanging on WebGL/requestAnimationFrame
    loops, and supports client-side SPA child route navigation via History API.
    """

    def __init__(self, executable_path: str):
        self.executable = executable_path
        self.proc: Optional[subprocess.Popen] = None
        self.tmp_dir: Optional[str] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self.ws = None
        self._msg_id = 0

    async def __aenter__(self):
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()

        self.tmp_dir = tempfile.mkdtemp(prefix="orvan_cdp_")
        self.proc = subprocess.Popen(
            [
                self.executable,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                f"--remote-debugging-port={port}",
                f"--user-data-dir={self.tmp_dir}",
                "--no-first-run",
                "--no-default-browser-check",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        self.session = aiohttp.ClientSession()
        ws_url = None
        for _ in range(30):
            await asyncio.sleep(0.2)
            try:
                async with self.session.get(f"http://127.0.0.1:{port}/json") as resp:
                    targets = await resp.json()
                    for t in targets:
                        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                            ws_url = t["webSocketDebuggerUrl"]
                            break
                    if ws_url:
                        break
            except Exception:
                continue

        if not ws_url:
            raise RuntimeError("Failed to connect to headless browser CDP endpoint.")

        self.ws = await self.session.ws_connect(ws_url, max_msg_size=50 * 1024 * 1024)
        await self._cdp("Page.enable")
        await self._cdp("Runtime.enable")
        return self

    async def __aexit__(self, exc_type, exc, tb):
        if self.ws is not None:
            try:
                await self.ws.close()
            except Exception:
                pass
        if self.session is not None:
            try:
                await self.session.close()
            except Exception:
                pass
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=3)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
        if self.tmp_dir:
            shutil.rmtree(self.tmp_dir, ignore_errors=True)

    async def _cdp(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._msg_id += 1
        cur_id = self._msg_id
        await self.ws.send_json({"id": cur_id, "method": method, "params": params or {}})
        while True:
            msg = await asyncio.wait_for(self.ws.receive_json(), timeout=15.0)
            if msg.get("id") == cur_id:
                return msg.get("result", {})

    async def _wait_for_stable_dom(self, max_wait_s: float = 8.0, min_wait_s: float = 2.0) -> str:
        last_len = -1
        stable_checks = 0
        scrolled = False
        elapsed = 0.0
        interval = 0.4
        steps = max(1, int(max_wait_s / interval))

        for _ in range(steps):
            await asyncio.sleep(interval)
            elapsed += interval
            res = await self._cdp(
                "Runtime.evaluate",
                {
                    "expression": (
                        "(() => ({ "
                        "ready: document.readyState, "
                        "len: document.body ? document.body.innerText.trim().length : 0 "
                        "}))()"
                    ),
                    "returnByValue": True,
                },
            )
            val = res.get("result", {}).get("value") or {}
            ready = val.get("ready", "")
            cur_len = int(val.get("len") or 0)

            # Scroll once after readyState completes to trigger lazy/intersection-mounted sections
            if not scrolled and (ready == "complete" or elapsed >= min_wait_s):
                scrolled = True
                await self._cdp(
                    "Runtime.evaluate",
                    {"expression": "window.scrollTo(0, document.body ? document.body.scrollHeight : 0);"},
                )
                last_len = cur_len
                stable_checks = 0
                continue

            if ready == "complete" and elapsed >= min_wait_s and cur_len > 150 and cur_len == last_len:
                stable_checks += 1
                if stable_checks >= 3:
                    break
            else:
                stable_checks = 0
            last_len = cur_len

        dom_res = await self._cdp(
            "Runtime.evaluate",
            {"expression": "document.documentElement.outerHTML", "returnByValue": True},
        )
        return str(dom_res.get("result", {}).get("value") or "")

    async def render_url(self, url: str) -> str:
        await self._cdp("Page.navigate", {"url": url})
        return await self._wait_for_stable_dom(max_wait_s=8.0, min_wait_s=2.4)

    async def navigate_spa_route(self, route_path_with_hash: str) -> str:
        """Navigates client-side inside an already-loaded SPA tab (no HTTP 404 roundtrip)."""
        safe_path = route_path_with_hash.replace("'", "\\'")
        if safe_path.startswith("#"):
            expr = f"window.location.hash = '{safe_path}';"
        else:
            expr = (
                f"window.history.pushState({{}}, '', '{safe_path}');"
                "window.dispatchEvent(new PopStateEvent('popstate'));"
            )
        await self._cdp("Runtime.evaluate", {"expression": expr})
        return await self._wait_for_stable_dom(max_wait_s=4.0, min_wait_s=1.2)


class WebCrawlerService:
    """
    Universal Multi-Page & SPA Web Crawler:
    1. Discovers child pages from HTML <a> links, sitemap.xml, and SPA JS router paths.
    2. Renders JavaScript SPAs cleanly via headless Chrome/Edge CDP (including
       client-side routes like React Router /projects that 404 on direct GET).
    3. Includes an enhanced pure-Python JS bundle structured-data fallback for
       browserless cloud containers.
    4. Deduplicates repeated site headers/footers across child pages while
       keeping all unique sections, projects, products, pricing, FAQs, and links.
    """

    BROWSER_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    SKIP_EXTENSIONS = (
        ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
        ".pdf", ".zip", ".tar", ".gz", ".mp4", ".mp3", ".css", ".js", ".woff2"
    )

    PRIORITY_LINK_KEYWORDS = (
        "about", "service", "project", "work", "product", "feature",
        "pricing", "plan", "faq", "help", "policy", "privacy", "terms",
        "return", "refund", "shipping", "support", "contact", "team", "skill", "doc"
    )

    @staticmethod
    def _find_headless_browser() -> Optional[str]:
        """Finds an installed Chromium/Chrome/Edge executable for SPA rendering."""
        env_bin = os.getenv("CHROME_BIN") or os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
        if env_bin and os.path.exists(env_bin):
            return env_bin

        for cmd in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
            found = shutil.which(cmd)
            if found:
                return found

        common_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/usr/bin/google-chrome",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
        ]
        for path in common_paths:
            if os.path.exists(path):
                return path
        return None

    @staticmethod
    def _looks_like_spa_shell(html_content: str, extracted_text: str) -> bool:
        """Detects static HTML shells whose real UI renders via client-side JavaScript."""
        soup = BeautifulSoup(html_content, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        visible_body = soup.body.get_text(" ", strip=True) if soup.body else ""

        lower_html = html_content.lower()
        has_spa_root = any(
            marker in lower_html
            for marker in (
                'id="root"', "id='root'",
                'id="app"', "id='app'",
                'id="__next"', "you need to enable javascript",
                'type="module"',
            )
        )
        return len(visible_body) < 350 and (has_spa_root or len(extracted_text) < 600)

    @staticmethod
    def _same_site_allowed(candidate_url: str, base_url: str) -> bool:
        parsed_base = urlparse(base_url)
        parsed_cand = urlparse(candidate_url)
        if parsed_cand.netloc != parsed_base.netloc or parsed_cand.scheme not in ("http", "https"):
            return False
        if parsed_cand.path.lower().endswith(WebCrawlerService.SKIP_EXTENSIONS):
            return False
        if parsed_base.path.strip("/") and parsed_base.netloc.endswith("github.io"):
            root_prefix = "/" + parsed_base.path.strip("/").split("/")[0]
            if not parsed_cand.path.startswith(root_prefix):
                return False
        return True

    @classmethod
    def _discover_internal_links(cls, base_url: str, html_content: str) -> List[str]:
        """Discovers internal page links and hash-routes from <a> tags."""
        soup = BeautifulSoup(html_content, "html.parser")
        base_clean = base_url.split("#")[0].rstrip("/")
        candidates: List[Tuple[int, str]] = []
        seen: Set[str] = {base_clean}

        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith(("mailto:", "tel:", "javascript:")):
                continue
            # Support hash router URLs (#/projects) while skipping same-page anchors (#contact)
            if href.startswith("#") and not href.startswith("#/"):
                continue

            if href.startswith("#/"):
                abs_url = f"{base_clean}{href}"
            else:
                abs_url = urljoin(base_url, href).split("#")[0].rstrip("/")

            if abs_url in seen or not cls._same_site_allowed(abs_url, base_url):
                continue

            seen.add(abs_url)
            link_text = (a.get_text(" ", strip=True) + " " + abs_url).lower()
            priority = sum(1 for kw in cls.PRIORITY_LINK_KEYWORDS if kw in link_text)
            candidates.append((priority, abs_url))

        candidates.sort(key=lambda item: (-item[0], len(item[1])))
        return [u for _, u in candidates]

    @classmethod
    async def _discover_sitemap_links(cls, client: httpx.AsyncClient, base_url: str) -> List[str]:
        """Fetches sitemap.xml (at site subpath and domain root) to find child URLs."""
        parsed = urlparse(base_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        base_dir = base_url.split("#")[0].rstrip("/")
        sitemap_candidates = [f"{base_dir}/sitemap.xml", f"{origin}/sitemap.xml"]
        found_urls: List[str] = []

        for sm_url in dict.fromkeys(sitemap_candidates):
            try:
                resp = await client.get(sm_url, headers=cls.BROWSER_HEADERS)
                if resp.status_code != 200 or "<loc>" not in resp.text:
                    continue
                for loc in re.findall(r"<loc>\s*(https?://[^<\s]+)\s*</loc>", resp.text, re.IGNORECASE):
                    clean = loc.split("#")[0].rstrip("/")
                    if clean != base_dir and cls._same_site_allowed(clean, base_url) and clean not in found_urls:
                        found_urls.append(clean)
            except Exception:
                continue
        return found_urls

    @classmethod
    async def _extract_spa_bundle_info(
        cls,
        client: httpx.AsyncClient,
        base_url: str,
        html_content: str,
    ) -> Tuple[List[str], str]:
        """
        Inspects same-origin JS bundles for:
        1. Client-side router child routes (e.g. path:"/projects" + basename)
        2. Structured object/text copy fallback for browserless environments
        """
        soup = BeautifulSoup(html_content, "html.parser")
        parsed_base = urlparse(base_url)
        script_urls: List[str] = []

        for script in soup.find_all("script", src=True):
            full_src = urljoin(base_url, script["src"])
            if urlparse(full_src).netloc == parsed_base.netloc and full_src not in script_urls:
                script_urls.append(full_src)

        origin = f"{parsed_base.scheme}://{parsed_base.netloc}"
        discovered_routes: List[str] = []
        structured_lines: List[str] = []
        seen_lines: Set[str] = set()

        def add_line(val: str) -> None:
            clean = re.sub(r"\s+", " ", val).strip()
            if clean and clean.lower() not in seen_lines:
                seen_lines.add(clean.lower())
                structured_lines.append(clean)

        bad_fragments = (
            "{", "}", "=>", ";", "()", "rgba(", "px ", "rem ", "</", "/>",
            "webpack", "react", "function(", "return ", "module", "exports",
            "Expected ", "Cannot ", "Invalid ", "Error", "Warning", "PropTypes",
            "__esModule", "className", "createElement", "mousedown", "pointerdown",
            "useContext", "createContext", "react-router",
        )

        for js_url in script_urls[:4]:
            try:
                js_resp = await client.get(js_url, headers=cls.BROWSER_HEADERS)
                if js_resp.status_code != 200 or len(js_resp.text) > 3_000_000:
                    continue
                js = js_resp.text

                # 1. Discover router basename & child routes
                base_match = re.search(r'basename\s*:\s*["\']([^"\']+)["\']', js)
                router_base = base_match.group(1).rstrip("/") if base_match else parsed_base.path.rstrip("/")
                raw_paths = re.findall(r'(?:path|navigate)\s*(?::|\()\s*["\'](/[a-zA-Z0-9_/-]{1,60})["\']', js)
                for p in raw_paths:
                    if p == "/" or p.startswith(("/static", "/assets", "/api")):
                        continue
                    full_path = f"{router_base}{p}" if router_base and not p.startswith(router_base) else p
                    full_url = f"{origin}{full_path}".rstrip("/")
                    if full_url != base_url.rstrip("/") and full_url not in discovered_routes:
                        discovered_routes.append(full_url)

                # 2. Extract structured cards/items ({head/title/name, desc/para/description, link})
                obj_items = re.findall(
                    r'(?:head|heading|title|name)\s*:\s*"((?:[^"\\]|\\.){2,120})"'
                    r'[^}]{0,260}?(?:desc|para|description|summary|text)\s*:\s*"((?:[^"\\]|\\.){10,900})"'
                    r'(?:[^}]{0,220}?(?:link|url|href)\s*:\s*"(https?://[^"]+)")?',
                    js,
                )
                for heading, desc, link in obj_items:
                    line = f"### {heading}\n{desc}"
                    if link:
                        line += f"\nLink: {link}"
                    add_line(line)

                # 3. Extract standalone natural language sentences
                str_matches = re.findall(
                    r'"((?:[^"\\]|\\.){12,900})"|\'((?:[^\'\\]|\\.){12,900})\'',
                    js,
                )
                for a, b in str_matches:
                    raw_s = a or b
                    try:
                        decoded = bytes(raw_s, "utf-8").decode("unicode_escape", errors="ignore")
                    except Exception:
                        decoded = raw_s
                    s = re.sub(r"\s+", " ", decoded).strip()
                    if not s or any(bad in s for bad in bad_fragments):
                        continue
                    if s.startswith(("http://", "https://", "./", "../", "/static")):
                        continue
                    if re.match(r"^[MLHVCSQTAZmlhvcsqtaz0-9.,\s-]+$", s) or re.match(r"^[a-zA-Z0-9_./:-]+$", s):
                        continue
                    alpha_words = re.findall(r"[A-Za-z]{2,}", s)
                    if " " in s and len(alpha_words) >= 4:
                        add_line(s)
            except Exception:
                continue

        return discovered_routes, "\n\n".join(structured_lines[:180])

    @staticmethod
    def _extract_new_child_content(child_text: str, seen_blocks: Set[str]) -> str:
        """Filters out shared root navbar/footer blocks from child pages to avoid noisy duplication."""
        unique_blocks: List[str] = []
        for block in child_text.split("\n\n"):
            clean = block.strip()
            if not clean:
                continue
            key = clean.lower()
            if key in seen_blocks and not clean.startswith("##"):
                continue
            seen_blocks.add(key)
            unique_blocks.append(clean)
        return "\n\n".join(unique_blocks).strip()

    async def crawl_website(
        self,
        url: str,
        max_pages: int = 12,
        crawl_subpages: bool = True,
    ) -> Dict[str, Any]:
        """
        Crawls root URL + all discovered child pages (HTML links, sitemap.xml,
        and JS SPA router child routes) and merges unique structured content.
        """
        target_url = url.strip()
        if not target_url.startswith(("http://", "https://")):
            target_url = "https://" + target_url

        browser_bin = self._find_headless_browser()
        pages_collected: List[Tuple[str, str, str]] = []
        seen_blocks: Set[str] = set()

        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(target_url, headers=self.BROWSER_HEADERS)
            resp.raise_for_status()
            static_html = resp.text
            static_soup = BeautifulSoup(static_html, "html.parser")
            root_title = static_soup.title.get_text(strip=True) if static_soup.title else target_url
            root_text = chunker.parse_html(static_html)
            best_root_html = static_html
            is_spa = self._looks_like_spa_shell(static_html, root_text)

            spa_routes: List[str] = []
            bundle_fallback_text = ""
            if is_spa or '<script' in static_html.lower():
                spa_routes, bundle_fallback_text = await self._extract_spa_bundle_info(client, target_url, static_html)

            cdp: Optional[_CDPRenderer] = None
            try:
                if is_spa and browser_bin:
                    try:
                        cdp = _CDPRenderer(browser_bin)
                        await cdp.__aenter__()
                        rendered_root = await cdp.render_url(target_url)
                        rendered_text = chunker.parse_html(rendered_root)
                        if len(rendered_text) > len(root_text):
                            root_text = rendered_text
                            best_root_html = rendered_root
                    except Exception as e:
                        print(f"[WebCrawler] CDP session notice: {e}")
                        if cdp:
                            await cdp.__aexit__(None, None, None)
                            cdp = None

                if is_spa and not cdp and bundle_fallback_text:
                    root_text = f"{root_text}\n\n## Website Content\n{bundle_fallback_text}".strip()

                for blk in root_text.split("\n\n"):
                    if blk.strip():
                        seen_blocks.add(blk.strip().lower())
                pages_collected.append((target_url, root_title, root_text))

                # Discover ALL child URLs across HTML links, sitemap.xml, and SPA routes
                if crawl_subpages and max_pages > 1:
                    html_links = self._discover_internal_links(target_url, best_root_html)
                    sitemap_links = await self._discover_sitemap_links(client, target_url)

                    queued_urls: List[str] = []
                    visited: Set[str] = {target_url.split("#")[0].rstrip("/")}
                    for candidate in html_links + sitemap_links + spa_routes:
                        norm = candidate.rstrip("/")
                        if norm not in visited:
                            visited.add(norm)
                            queued_urls.append(candidate)

                    idx = 0
                    while idx < len(queued_urls) and len(pages_collected) < max_pages:
                        sub_url = queued_urls[idx]
                        idx += 1
                        try:
                            sub_title = sub_url
                            sub_text = ""
                            sub_html = ""
                            parsed_sub = urlparse(sub_url)

                            if sub_url.startswith(f"{target_url.rstrip('/')}#/") and cdp:
                                route_frag = "#" + sub_url.split("#", 1)[1]
                                sub_html = await cdp.navigate_spa_route(route_frag)
                                sub_soup = BeautifulSoup(sub_html, "html.parser")
                                sub_title = sub_soup.title.get_text(strip=True) if sub_soup.title else sub_url
                                sub_text = chunker.parse_html(sub_html)
                            else:
                                sub_resp = await client.get(sub_url, headers=self.BROWSER_HEADERS)
                                if sub_resp.status_code == 200:
                                    sub_html = sub_resp.text
                                    sub_soup = BeautifulSoup(sub_html, "html.parser")
                                    sub_title = sub_soup.title.get_text(strip=True) if sub_soup.title else sub_url
                                    sub_text = chunker.parse_html(sub_html)
                                    if self._looks_like_spa_shell(sub_html, sub_text) and cdp:
                                        sub_html = await cdp.render_url(sub_url)
                                        sub_text = chunker.parse_html(sub_html)
                                    # Discover 2nd-level child links cleanly from static subpages
                                    for deeper in self._discover_internal_links(sub_url, sub_html):
                                        if deeper.rstrip("/") not in visited and len(queued_urls) < max_pages * 3:
                                            visited.add(deeper.rstrip("/"))
                                            queued_urls.append(deeper)
                                elif is_spa and cdp:
                                    # Client-side SPA route (e.g. GitHub Pages /PortfolioNew/projects returns 404 on direct GET)
                                    spa_path = parsed_sub.path + (f"?{parsed_sub.query}" if parsed_sub.query else "")
                                    sub_html = await cdp.navigate_spa_route(spa_path)
                                    sub_soup = BeautifulSoup(sub_html, "html.parser")
                                    sub_title = sub_soup.title.get_text(strip=True) if sub_soup.title else sub_url
                                    sub_text = chunker.parse_html(sub_html)

                            if sub_text and sub_text != root_text:
                                delta = self._extract_new_child_content(sub_text, seen_blocks)
                                if delta and len(delta) >= 40:
                                    pages_collected.append((sub_url, sub_title, delta))
                        except Exception:
                            continue
            finally:
                if cdp:
                    await cdp.__aexit__(None, None, None)

        sections: List[str] = []
        for page_url, page_title, page_text in pages_collected:
            if not page_text:
                continue
            sections.append(f"# Page: {page_title} ({page_url})\n\n{page_text}")

        combined_text = chunker.sanitize_text("\n\n---\n\n".join(sections))
        return {
            "url": target_url,
            "title": root_title or target_url,
            "content": combined_text,
            "pages_crawled": len(pages_collected),
        }


web_crawler = WebCrawlerService()
