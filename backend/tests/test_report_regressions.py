import unittest
from unittest.mock import AsyncMock, patch
import httpx
from fastapi.testclient import TestClient

from main import app
from services import openalex
from services.resolver import extract_arxiv_id


def _make_openalex_item(idx: int) -> dict:
    return {
        "id": f"https://openalex.org/W900000{idx}",
        "doi": f"https://doi.org/10.48550/arXiv.2401.0000{idx}",
        "display_name": f"Mock OpenAlex Paper {idx}",
        "publication_year": 2020 + (idx % 5),
        "cited_by_count": 100 - idx,
        "authorships": [{"author": {"display_name": f"Author {idx}"}}],
        "primary_location": {
            "source": {"display_name": "Mock Conference"},
            "landing_page_url": f"https://doi.org/10.48550/arXiv.2401.0000{idx}",
            "pdf_url": f"https://arxiv.org/pdf/2401.0000{idx}.pdf",
        },
        "open_access": {
            "is_oa": True,
            "oa_status": "green",
            "oa_url": f"https://arxiv.org/pdf/2401.0000{idx}.pdf",
        },
        "abstract_inverted_index": {"Transformer": [0], "results": [1], "improve": [2], "accuracy": [3]},
        "concepts": [{"display_name": "Transformer", "score": 0.9}],
        "topics": [{"display_name": "Machine Learning"}],
        "referenced_works": [],
    }


def _make_crossref_response(count: int = 6) -> dict:
    items = []
    for i in range(count):
        items.append({
            "DOI": f"10.5555/cr.{i}",
            "title": [f"Crossref Study {i}"],
            "author": [{"given": "Ada", "family": f"Tester{i}"}],
            "issued": {"date-parts": [[2023]]},
            "container-title": ["Journal of Testing"],
            "is-referenced-by-count": 50 - i,
            "abstract": "These empirical methods demonstrate strong generalization across benchmarks.",
            "subject": ["Computer Science"],
            "reference-count": 10,
        })
    return {"message": {"items": items}}


def _make_arxiv_xml(count: int = 6) -> str:
    entries = []
    for i in range(count):
        entries.append(
            f"""
            <entry>
              <id>http://arxiv.org/abs/2402.0000{i}v1</id>
              <published>2024-02-0{i + 1}T00:00:00Z</published>
              <title>arXiv Study {i}</title>
              <summary>We demonstrate improved sequence modeling accuracy for task {i}.</summary>
              <author><name>Researcher {i}</name></author>
              <category term="cs.CL"/>
              <link title="pdf" type="application/pdf" href="https://arxiv.org/pdf/2402.0000{i}v1.pdf"/>
            </entry>
            """
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        + "".join(entries)
        + "</feed>"
    )


class _MockAsyncClient:
    """Reusable async httpx client double for upstream search APIs."""

    def __init__(self, handler, captured_calls=None, **_kwargs):
        self._handler = handler
        self._captured_calls = captured_calls

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, url, params=None, headers=None):
        if self._captured_calls is not None:
            self._captured_calls.append((url, dict(params or {})))
        return self._handler(url, params or {}, headers or {})


class TestSearchPageSizeAndPagination(unittest.TestCase):
    def setUp(self):
        openalex.PAPER_CACHE.clear()
        self.client = TestClient(app)

    def tearDown(self):
        openalex.PAPER_CACHE.clear()

    def test_openalex_respects_per_page_down_to_1_and_caps_oversized_response(self):
        captured_calls = []

        def handler(url, params, _headers):
            request = httpx.Request("GET", url, params=params)
            payload = {
                "meta": {"count": 420},
                # Upstream intentionally returns more rows than requested to verify local slicing.
                "results": [_make_openalex_item(i) for i in range(6)],
            }
            return httpx.Response(200, json=payload, request=request)

        with patch(
            "services.openalex.httpx.AsyncClient",
            side_effect=lambda **kw: _MockAsyncClient(handler, captured_calls, **kw),
        ):
            res3 = self.client.get("/api/search?q=Transformer&per_page=3")
            self.assertEqual(res3.status_code, 200)
            body3 = res3.json()
            self.assertEqual(body3["per_page"], 3)
            self.assertEqual(body3["count"], 3)
            self.assertEqual(len(body3["papers"]), 3)
            self.assertEqual(body3["total_count"], 420)
            self.assertEqual(captured_calls[-1][1]["per-page"], 3)

            res1 = self.client.get("/api/search?q=Transformer&per_page=1")
            self.assertEqual(res1.status_code, 200)
            body1 = res1.json()
            self.assertEqual(body1["per_page"], 1)
            self.assertEqual(body1["count"], 1)
            self.assertEqual(len(body1["papers"]), 1)
            self.assertEqual(body1["total_count"], 420)
            self.assertEqual(captured_calls[-1][1]["per-page"], 1)

    def test_federated_fallback_never_exceeds_requested_page_size(self):
        def handler(url, params, _headers):
            request = httpx.Request("GET", url, params=params)
            if "api.openalex.org" in url:
                return httpx.Response(429, text="rate limited", request=request)
            if "api.crossref.org" in url:
                return httpx.Response(200, json=_make_crossref_response(6), request=request)
            if "export.arxiv.org" in url:
                return httpx.Response(200, text=_make_arxiv_xml(6), request=request)
            raise AssertionError(f"Unexpected URL: {url}")

        with patch(
            "services.openalex.httpx.AsyncClient",
            side_effect=lambda **kw: _MockAsyncClient(handler, **kw),
        ):
            res3 = self.client.get("/api/search?q=Transformer&per_page=3")
            self.assertEqual(res3.status_code, 200)
            body3 = res3.json()
            self.assertEqual(body3["per_page"], 3)
            self.assertEqual(body3["count"], 3)
            self.assertEqual(len(body3["papers"]), 3)
            self.assertGreater(body3["total_count"], body3["count"])

            res1 = self.client.get("/api/search?q=Transformer&per_page=1")
            self.assertEqual(res1.status_code, 200)
            body1 = res1.json()
            self.assertEqual(body1["per_page"], 1)
            self.assertEqual(body1["count"], 1)
            self.assertEqual(len(body1["papers"]), 1)

    def test_offline_fallback_applies_offset_limit_and_keeps_total_count_separate(self):
        def failing_handler(url, params, _headers):
            request = httpx.Request("GET", url, params=params)
            raise httpx.ConnectError("network disabled", request=request)

        with patch(
            "services.openalex.httpx.AsyncClient",
            side_effect=lambda **kw: _MockAsyncClient(failing_handler, **kw),
        ):
            p1 = self.client.get("/api/search?q=Transformer&page=1&per_page=3")
            p2 = self.client.get("/api/search?q=Transformer&page=2&per_page=3")
            p3 = self.client.get("/api/search?q=Transformer&page=3&per_page=3")
            p4 = self.client.get("/api/search?q=Transformer&page=4&per_page=3")
            single = self.client.get("/api/search?q=Transformer&page=1&per_page=1")

        self.assertEqual(p1.status_code, 200)
        self.assertEqual(p2.status_code, 200)
        self.assertEqual(p3.status_code, 200)
        self.assertEqual(p4.status_code, 200)
        self.assertEqual(single.status_code, 200)

        b1, b2, b3, b4 = p1.json(), p2.json(), p3.json(), p4.json()
        expected_total = len(openalex.get_fallback_papers("Transformer"))

        self.assertEqual(b1["count"], 3)
        self.assertEqual(len(b1["papers"]), 3)
        self.assertEqual(b1["total_count"], expected_total)

        self.assertEqual(b2["count"], 3)
        self.assertEqual(len(b2["papers"]), 3)
        self.assertEqual(b2["total_count"], expected_total)

        self.assertEqual(b3["count"], 2)
        self.assertEqual(len(b3["papers"]), 2)
        self.assertEqual(b3["total_count"], expected_total)

        self.assertEqual(b4["count"], 0)
        self.assertEqual(b4["papers"], [])
        self.assertEqual(b4["total_count"], expected_total)

        ids_p1 = {p["id"] for p in b1["papers"]}
        ids_p2 = {p["id"] for p in b2["papers"]}
        ids_p3 = {p["id"] for p in b3["papers"]}
        self.assertTrue(ids_p1.isdisjoint(ids_p2))
        self.assertTrue(ids_p2.isdisjoint(ids_p3))
        self.assertEqual(len(ids_p1 | ids_p2 | ids_p3), expected_total)

        b_single = single.json()
        self.assertEqual(b_single["count"], 1)
        self.assertEqual(len(b_single["papers"]), 1)
        self.assertEqual(b_single["total_count"], expected_total)

    def test_search_per_page_validation_bounds(self):
        oversized = self.client.get("/api/search?q=Transformer&per_page=51")
        self.assertEqual(oversized.status_code, 422)

        zero = self.client.get("/api/search?q=Transformer&per_page=0")
        self.assertEqual(zero.status_code, 422)


class TestArxivExtractionAndResolution(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_extract_arxiv_id_modern_inputs(self):
        cases = [
            ("1706.03762", "1706.03762"),
            ("1706.03762v5", "1706.03762v5"),
            ("arXiv:1706.03762", "1706.03762"),
            ("arXiv:1706.03762v5", "1706.03762v5"),
            ("10.48550/arXiv.1706.03762", "1706.03762"),
            ("10.48550/arXiv.1706.03762v5", "1706.03762v5"),
            ("https://doi.org/10.48550/arXiv.1706.03762v5", "1706.03762v5"),
            ("https://arxiv.org/abs/1706.03762", "1706.03762"),
            ("https://arxiv.org/abs/1706.03762v5", "1706.03762v5"),
            ("https://arxiv.org/pdf/1706.03762.pdf", "1706.03762"),
            ("https://arxiv.org/pdf/1706.03762v5.pdf", "1706.03762v5"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(extract_arxiv_id(raw), expected)

    def test_extract_arxiv_id_legacy_inputs(self):
        cases = [
            ("math/0211159", "math/0211159"),
            ("hep-th/9901001v2", "hep-th/9901001v2"),
            ("math.GT/0309136", "math.GT/0309136"),
            ("arXiv:math/0211159", "math/0211159"),
            ("arXiv:hep-th/9901001v2", "hep-th/9901001v2"),
            ("10.48550/arXiv.math/0211159", "math/0211159"),
            ("10.48550/arXiv.hep-th/9901001v2", "hep-th/9901001v2"),
            ("https://doi.org/10.48550/arXiv.math/0211159", "math/0211159"),
            ("https://doi.org/10.48550/arXiv.hep-th/9901001v2", "hep-th/9901001v2"),
            ("https://arxiv.org/abs/math/0211159", "math/0211159"),
            ("https://arxiv.org/pdf/math/0211159", "math/0211159"),
            ("https://arxiv.org/pdf/math/0211159.pdf", "math/0211159"),
            ("https://arxiv.org/abs/hep-th/9901001v2", "hep-th/9901001v2"),
            ("https://arxiv.org/pdf/hep-th/9901001v2.pdf", "hep-th/9901001v2"),
            ("http://export.arxiv.org/abs/hep-th/9901001v2", "hep-th/9901001v2"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(extract_arxiv_id(raw), expected)

    def test_extract_arxiv_id_rejects_unrelated_dois_and_urls(self):
        unrelated = [
            "",
            "10.1038/s41586-026-09142-x",
            "10.1016/j.comp.2020.12345",
            "10.1000/1706.03762",
            "10.1234/math/0211159",
            "10.48550/zenodo.1234567",
            "https://doi.org/10.1016/math/0211159",
            "https://doi.org/10.1000/1706.03762",
            "https://example.com/abs/1706.03762",
            "https://example.com/pdf/math/0211159.pdf",
            "https://notarxiv.org/abs/math/0211159",
            "https://notarxiv.org/pdf/1706.03762.pdf",
            "https://example.com/?next=https://arxiv.org/abs/1706.03762",
            "notarxiv.org/abs/1706.03762",
            "example.com/math/0211159",
            "https://arxiv.org/help/policies",
        ]
        for raw in unrelated:
            with self.subTest(raw=raw):
                self.assertIsNone(extract_arxiv_id(raw))

    def test_resolve_endpoint_legacy_arxiv_and_unrelated_inputs(self):
        res_legacy = self.client.get("/api/resolve?doi=10.48550%2FarXiv.math%2F0211159")
        self.assertEqual(res_legacy.status_code, 200)
        body_legacy = res_legacy.json()
        self.assertTrue(body_legacy["is_oa"])
        self.assertEqual(body_legacy["pdf_url"], "https://arxiv.org/pdf/math/0211159.pdf")
        self.assertEqual(body_legacy["landing_page_url"], "https://arxiv.org/abs/math/0211159")

        res_versioned = self.client.get("/api/resolve?doi=10.48550%2FarXiv.hep-th%2F9901001v2")
        self.assertEqual(res_versioned.status_code, 200)
        body_versioned = res_versioned.json()
        self.assertTrue(body_versioned["is_oa"])
        self.assertEqual(body_versioned["pdf_url"], "https://arxiv.org/pdf/hep-th/9901001v2.pdf")

        with (
            patch("services.resolver.resolve_unpaywall", new=AsyncMock(return_value=None)),
            patch("services.resolver.resolve_europe_pmc", new=AsyncMock(return_value=None)),
        ):
            for unrelated_doi in [
                "10.1234%2Fmath%2F0211159",
                "https%3A%2F%2Fexample.com%2Fpdf%2Fmath%2F0211159.pdf",
                "10.1038%2Fs41586-026-09142-x",
            ]:
                with self.subTest(unrelated_doi=unrelated_doi):
                    res = self.client.get(f"/api/resolve?doi={unrelated_doi}")
                    self.assertEqual(res.status_code, 200)
                    body = res.json()
                    self.assertFalse(body["is_oa"])
                    self.assertIsNone(body["pdf_url"])


if __name__ == "__main__":
    unittest.main()
