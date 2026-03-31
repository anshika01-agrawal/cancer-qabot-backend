"""
Selenium-based doctor and hospital discovery.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
from dataclasses import dataclass
from typing import Dict, List, Optional
from urllib.parse import quote_plus

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager


@dataclass
class SearchResult:
    title: str
    snippet: str
    url: str


class DoctorScraper:
    """Fetch nearby doctor and hospital listings from search engine pages."""

    SYMPTOM_SPECIALTY_MAP = {
        "cough": "Pulmonologist",
        "breath": "Pulmonologist",
        "chest pain": "Cardiologist",
        "heart": "Cardiologist",
        "headache": "Neurologist",
        "migraine": "Neurologist",
        "skin": "Dermatologist",
        "rash": "Dermatologist",
        "stomach": "Gastroenterologist",
        "acidity": "Gastroenterologist",
        "constipation": "Gastroenterologist",
        "diabetes": "Endocrinologist",
        "sugar": "Endocrinologist",
        "fever": "General Physician",
        "fatigue": "General Physician",
        "cancer": "Oncologist",
        "tumor": "Oncologist",
        "anxiety": "Psychiatrist",
        "depression": "Psychiatrist",
        "joint": "Orthopedic",
        "back pain": "Orthopedic",
    }

    SPECIALTY_BUCKET_MAP = {
        "oncologist": "oncologists",
        "endocrinologist": "endocrinologists",
        "general physician": "general_physicians",
        "pulmonologist": "general_physicians",
        "cardiologist": "general_physicians",
        "neurologist": "general_physicians",
        "gastroenterologist": "general_physicians",
        "orthopedic": "general_physicians",
        "psychiatrist": "general_physicians",
        "dermatologist": "general_physicians",
    }

    def __init__(self):
        self._fallback_data = self._load_fallback_data()

    @staticmethod
    def _load_fallback_data() -> Dict:
        data_path = Path(__file__).resolve().parents[1] / "data" / "doctors.json"
        if not data_path.exists():
            return {}

        try:
            with data_path.open("r", encoding="utf-8") as file:
                return json.load(file)
        except Exception:
            return {}

    def _create_driver(self):
        chrome_options = ChromeOptions()
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")

        try:
            chrome_service = ChromeService(ChromeDriverManager().install())
            return webdriver.Chrome(service=chrome_service, options=chrome_options)
        except Exception:
            edge_options = EdgeOptions()
            edge_options.add_argument("--headless=new")
            edge_options.add_argument("--disable-gpu")
            edge_options.add_argument("--window-size=1920,1080")
            edge_service = EdgeService(EdgeChromiumDriverManager().install())
            return webdriver.Edge(service=edge_service, options=edge_options)

    def infer_specialty(self, symptoms: str) -> str:
        lowered = (symptoms or "").lower()
        for keyword, specialty in self.SYMPTOM_SPECIALTY_MAP.items():
            if keyword in lowered:
                return specialty
        return "General Physician"

    def _search_bing(self, query: str, limit: int = 8) -> List[SearchResult]:
        driver = self._create_driver()
        results: List[SearchResult] = []
        try:
            search_url = f"https://www.bing.com/search?q={quote_plus(query)}"
            driver.get(search_url)
            WebDriverWait(driver, 12).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "li.b_algo"))
            )
            items = driver.find_elements(By.CSS_SELECTOR, "li.b_algo")

            for item in items[:limit]:
                anchors = item.find_elements(By.CSS_SELECTOR, "h2 a")
                title = anchors[0].text.strip() if anchors else ""
                url = anchors[0].get_attribute("href") if anchors else ""

                snippet_nodes = item.find_elements(By.CSS_SELECTOR, ".b_caption p")
                snippet = snippet_nodes[0].text.strip() if snippet_nodes else ""

                if title and url:
                    results.append(SearchResult(title=title, snippet=snippet, url=url))

            if results:
                return results

            # Fallback selectors using DuckDuckGo HTML results.
            ddg_url = f"https://duckduckgo.com/html/?q={quote_plus(query)}"
            driver.get(ddg_url)
            WebDriverWait(driver, 12).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.result"))
            )
            ddg_items = driver.find_elements(By.CSS_SELECTOR, "div.result")

            for item in ddg_items[:limit]:
                anchors = item.find_elements(By.CSS_SELECTOR, "a.result__a")
                title = anchors[0].text.strip() if anchors else ""
                url = anchors[0].get_attribute("href") if anchors else ""

                snippet_nodes = item.find_elements(By.CSS_SELECTOR, ".result__snippet")
                snippet = snippet_nodes[0].text.strip() if snippet_nodes else ""

                if title and url:
                    results.append(SearchResult(title=title, snippet=snippet, url=url))

            return results
        finally:
            driver.quit()

    @staticmethod
    def _clean_text(text: str) -> str:
        return re.sub(r"\s+", " ", text or "").strip()

    def _doctor_from_result(self, result: SearchResult, fallback_specialty: str) -> Dict:
        title = self._clean_text(result.title)
        snippet = self._clean_text(result.snippet)

        name_match = re.search(r"(Dr\.?\s+[A-Z][a-zA-Z\s\.-]+)", title)
        doctor_name = name_match.group(1).strip() if name_match else title.split("|")[0].strip()

        specialty = fallback_specialty
        spec_match = re.search(
            r"(Cardiologist|Oncologist|Dermatologist|Neurologist|Pulmonologist|Gastroenterologist|General Physician|Orthopedic|Psychiatrist|Endocrinologist)",
            f"{title} {snippet}",
            flags=re.IGNORECASE,
        )
        if spec_match:
            specialty = spec_match.group(1).title()

        rating_match = re.search(r"([0-5]\.?[0-9]?)\s*(?:/5|stars?)", snippet, flags=re.IGNORECASE)

        return {
            "name": doctor_name,
            "specialty": specialty,
            "experience": "Experience details available on source page",
            "rating": rating_match.group(1) if rating_match else "N/A",
            "hospital": "Refer source listing",
            "location": "See source page",
            "booking_url": result.url,
            "source": "Bing web search",
            "summary": snippet or "Open source page for details.",
        }

    def _hospital_from_result(self, result: SearchResult) -> Dict:
        title = self._clean_text(result.title)
        snippet = self._clean_text(result.snippet)

        return {
            "name": title.split("|")[0].strip(),
            "details": snippet or "Open source page for hospital details.",
            "url": result.url,
            "source": "Bing web search",
        }

    def _fallback_from_dataset(self, specialty: str, location: str, limit: int) -> Dict[str, List[Dict]]:
        if not self._fallback_data:
            return {"doctors": [], "hospitals": []}

        city = (location or "").strip().lower() or "mumbai"
        city_data = self._fallback_data.get(city)
        if not city_data:
            # Pick first available city if requested one is not found.
            first_city = next(iter(self._fallback_data.keys()), None)
            city_data = self._fallback_data.get(first_city, {}) if first_city else {}

        specialty_key = self.SPECIALTY_BUCKET_MAP.get(specialty.lower(), "general_physicians")
        doctors_in_bucket = city_data.get(specialty_key, [])

        if not doctors_in_bucket:
            # Try all specialists in selected city.
            doctors_in_bucket = []
            for _, bucket in city_data.items():
                doctors_in_bucket.extend(bucket)

        doctors = []
        for item in doctors_in_bucket[:limit]:
            booking_url = f"https://www.google.com/search?q={quote_plus(item.get('name', 'doctor') + ' ' + item.get('hospital', ''))}"
            doctors.append({
                "name": item.get("name", "Doctor"),
                "specialty": item.get("specialty", specialty),
                "experience": item.get("experience", "Experience details unavailable"),
                "rating": str(item.get("rating", "N/A")),
                "hospital": item.get("hospital", "Not specified"),
                "location": item.get("address", location or "Not specified"),
                "booking_url": booking_url,
                "source": "Local verified dataset",
                "summary": f"{item.get('hospital', '')} | Fee: {item.get('fee', 'N/A')} | Timings: {item.get('timings', 'N/A')}",
            })

        seen_hospitals = set()
        hospitals = []
        for doctor in doctors:
            hospital_name = doctor.get("hospital", "")
            if hospital_name and hospital_name not in seen_hospitals:
                seen_hospitals.add(hospital_name)
                hospitals.append({
                    "name": hospital_name,
                    "details": doctor.get("location", "Location not specified"),
                    "url": f"https://www.google.com/search?q={quote_plus(hospital_name)}",
                    "source": "Local verified dataset",
                })

        return {"doctors": doctors, "hospitals": hospitals}

    def search(self, symptoms: str = "", specialty: str = "", location: str = "", limit: int = 8) -> Dict:
        resolved_specialty = specialty.strip() if specialty else self.infer_specialty(symptoms)
        location_text = location.strip() if location else "near me"

        doctor_query = f"best {resolved_specialty} doctor {location_text} booking"
        hospital_query = f"best hospitals {location_text} for {resolved_specialty}"

        selenium_error = None
        try:
            doctor_results = self._search_bing(doctor_query, limit=limit)
            hospital_results = self._search_bing(hospital_query, limit=6)
        except WebDriverException as exc:
            selenium_error = str(exc)
            doctor_results = []
            hospital_results = []
        except Exception as exc:
            selenium_error = str(exc)
            doctor_results = []
            hospital_results = []

        doctors = [self._doctor_from_result(item, resolved_specialty) for item in doctor_results]
        hospitals = [self._hospital_from_result(item) for item in hospital_results]

        if not doctors:
            fallback = self._fallback_from_dataset(resolved_specialty, location_text, limit)
            doctors = fallback["doctors"]
            hospitals = fallback["hospitals"]

        return {
            "resolved_specialty": resolved_specialty,
            "query_context": {
                "symptoms": symptoms,
                "specialty": specialty,
                "location": location,
            },
            "doctors": doctors,
            "hospitals": hospitals,
            "selenium_error": selenium_error,
        }


_scraper_instance: Optional[DoctorScraper] = None


def get_doctor_scraper() -> DoctorScraper:
    global _scraper_instance
    if _scraper_instance is None:
        _scraper_instance = DoctorScraper()
    return _scraper_instance
