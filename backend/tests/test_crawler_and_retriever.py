import asyncio
import uuid
import httpx
from database.connection import db
from orchestrator.engine import pipeline_engine
from services.chunking import chunker
from services.crawler import WebCrawlerService
from services.vector_store import vector_store


def test_chunk_text_bounds_headers_and_tokens():
    """Verify multi-page markdown text produces bounded chunks without bloated headers."""
    pages = []
    for p in range(1, 6):
        body = " ".join(f"policyword{p}_{i}" for i in range(180))
        pages.append(f"## Page {p}\nSection {p} Policy Title\n{body}")
    full_text = "\n\n".join(pages)

    chunks = chunker.chunk_text(full_text, document_title="Employee Handbook")
    assert len(chunks) >= 3
    for c in chunks:
        # Must never explode to 1500+ tokens with giant headers
        assert c["token_count"] <= 550
        first_line = c["text_content"].splitlines()[0]
        assert len(first_line) <= 100


def test_parse_html_preserves_hero_jsonld_and_cards():
    """Verify parse_html captures <header> hero copy, JSON-LD, and structured cards."""
    html = """
    <html>
      <head>
        <title>Acme Robotics | AI Warehousing</title>
        <meta name="description" content="Automated fulfillment robots for modern warehouses." />
        <script type="application/ld+json">
          {"@context": "https://schema.org", "@type": "Organization", "name": "Acme Robotics", "location": "Austin, TX"}
        </script>
      </head>
      <body>
        <header>
          <h1>Ship 10x Faster with Acme Bots</h1>
          <p>Trusted by 400 distribution centers worldwide.</p>
        </header>
        <section>
          <h2>Core Products</h2>
          <div>
            <h3>Picker X1</h3>
            <span>Autonomous pallet mover with 48-hour battery life.</span>
            <a href="https://github.com/acme/picker-x1">Explore</a>
          </div>
        </section>
      </body>
    </html>
    """
    parsed = chunker.parse_html(html)
    assert "Acme Robotics" in parsed
    assert "Ship 10x Faster with Acme Bots" in parsed
    assert "Trusted by 400 distribution centers worldwide." in parsed
    assert "Picker X1" in parsed
    assert "48-hour battery life" in parsed
    assert "https://github.com/acme/picker-x1" in parsed
    assert "Austin, TX" in parsed


def test_crawler_spa_fallback_and_subpage_discovery(monkeypatch):
    """Verify SPA JS bundle fallback, sitemap discovery, and multi-page crawling."""
    root_html = """
    <html>
      <head><title>Orvan Showcase</title></head>
      <body>
        <noscript>You need to enable JavaScript to run this app.</noscript>
        <div id="root"></div>
        <script src="/static/js/app.js"></script>
      </body>
    </html>
    """
    about_html = """
    <html>
      <head><title>About Us | Orvan Showcase</title></head>
      <body>
        <main>
          <h1>About Our Engineering Team</h1>
          <p>Founded in 2024 to build zero-hallucination AI customer support workers.</p>
        </main>
      </body>
    </html>
    """
    sitemap_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset><url><loc>https://example.com/about</loc></url><url><loc>https://example.com/projects</loc></url></urlset>
    """
    bundle_js = (
        'const r={path:"/projects",head:"Weather App",desc:"Responsive React weather dashboard using OpenWeather API.",link:"https://github.com/example/weather"};'
        'const bio="Hello, I build scalable AI customer support assistants using React and FastAPI.";'
    )

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get(self, url, headers=None):
            if url.endswith(".js"):
                return httpx.Response(200, text=bundle_js, request=httpx.Request("GET", url))
            if url.endswith("sitemap.xml"):
                return httpx.Response(200, text=sitemap_xml, request=httpx.Request("GET", url))
            if url.endswith("/about"):
                return httpx.Response(200, text=about_html, request=httpx.Request("GET", url))
            if url.endswith("/projects"):
                return httpx.Response(404, text="Not Found", request=httpx.Request("GET", url))
            return httpx.Response(200, text=root_html, request=httpx.Request("GET", url))

    monkeypatch.setattr("services.crawler.httpx.AsyncClient", _FakeAsyncClient)
    crawler = WebCrawlerService()
    monkeypatch.setattr(crawler, "_find_headless_browser", lambda: None)

    result = asyncio.run(crawler.crawl_website("https://example.com", max_pages=5, crawl_subpages=True))
    assert result["pages_crawled"] >= 2
    assert "Weather App" in result["content"]
    assert "OpenWeather API" in result["content"]
    assert "About Our Engineering Team" in result["content"]
    assert "zero-hallucination AI customer support workers" in result["content"]


def test_hybrid_retriever_typo_and_keyword_isolation():
    """Verify lexical + typo-resilient hybrid retrieval with strict tenant isolation."""
    ten_a = f"ten_hyb_a_{uuid.uuid4().hex[:8]}"
    ten_b = f"ten_hyb_b_{uuid.uuid4().hex[:8]}"
    emp_a = f"emp_a_{uuid.uuid4().hex[:8]}"
    doc_a = f"doc_a_{uuid.uuid4().hex[:8]}"
    chk_a = f"chk_a_{uuid.uuid4().hex[:8]}"

    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, 'Portfolio Org');", (ten_a,))
    db.execute("INSERT INTO tenants (id, business_name) VALUES (?, 'Other Org');", (ten_b,))
    db.execute("INSERT INTO ai_employees (id, tenant_id, name) VALUES (?, ?, 'Portfolio Bot');", (emp_a, ten_a))
    db.execute(
        "INSERT INTO documents (id, tenant_id, ai_employee_id, source_type, title, content_hash) "
        "VALUES (?, ?, ?, 'website_crawler', 'Dev Portfolio', 'h1');",
        (doc_a, ten_a, emp_a),
    )

    text_a = "[Dev Portfolio]\nMy Projects include BookRecky mobile app, RAG PDF Chatbot, and MERN ChatApp."
    db.execute(
        "INSERT INTO document_chunks (id, tenant_id, document_id, vector_id, chunk_index, token_count, text_content) "
        "VALUES (?, ?, ?, 'v1', 0, 20, ?);",
        (chk_a, ten_a, doc_a, text_a),
    )
    vector_store.index_chunks(ten_a, emp_a, doc_a, [{"chunk_id": chk_a, "vector_id": "v1", "text_content": text_a}])

    # Query with typo 'poprtfolio' and specific project keyword
    matches_a = vector_store.search_similar_chunks("what are all projects in poprtfolio?", tenant_id=ten_a, top_k=4)
    assert len(matches_a) >= 1
    assert "BookRecky" in matches_a[0]["text_content"]
    assert matches_a[0]["similarity_score"] >= 0.45

    # Tenant B must never see Tenant A's portfolio chunks
    matches_b = vector_store.search_similar_chunks("BookRecky portfolio projects", tenant_id=ten_b, top_k=4)
    assert matches_b == []


def test_observe_intent_word_boundaries_and_identity():
    """Verify 'which' does not trigger greeting and 'where is' does not hijack RAG to order lookup."""
    obs_which = pipeline_engine.stage_1_observe("Which social networking platform is allowed on our network?")
    assert obs_which["intent"] != "greeting"

    obs_where = pipeline_engine.stage_1_observe("Where is Kandiah studying and what projects did he build?")
    assert obs_where["intent"] != "order_status"

    obs_identity = pipeline_engine.stage_1_observe("What is your name?")
    assert obs_identity["intent"] == "identity"
