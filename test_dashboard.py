"""Playwright tests for the zorgkosten dashboard."""
import re
import pytest
from playwright.sync_api import Page, expect


BASE_URL = "http://localhost:8501"


def test_page_loads(page: Page):
    """Dashboard loads and shows the title."""
    page.goto(BASE_URL)
    page.wait_for_selector("h1", timeout=60000)
    expect(page.locator("h1")).to_contain_text("Zorgkosten")


def test_gemeente_count_visible(page: Page):
    """A gemeente count summary line is visible after data loads."""
    page.goto(BASE_URL)
    # Wait for data to load (spinner disappears, count appears)
    page.wait_for_selector("text=gemeenten", timeout=120000)
    count_text = page.locator("text=gemeenten").first.text_content()
    assert count_text is not None
    assert "gemeenten" in count_text


def test_naam_filter_reduces_results(page: Page):
    """Filtering by name reduces the visible gemeente count."""
    page.goto(BASE_URL)
    page.wait_for_selector("text=gemeenten", timeout=120000)

    # Read initial count
    initial_text = page.locator("text=gemeenten").first.text_content()
    initial_count = int(re.search(r"(\d+)", initial_text).group(1))

    # Type in the name filter
    page.get_by_label("Zoek op gemeentenaam").fill("Amsterdam")
    page.wait_for_timeout(1500)

    filtered_text = page.locator("text=gemeenten").first.text_content()
    filtered_count = int(re.search(r"(\d+)", filtered_text).group(1))

    assert filtered_count < initial_count, (
        f"Expected fewer than {initial_count} gemeenten after filter, got {filtered_count}"
    )


def test_provincie_filter(page: Page):
    """Selecting a province reduces the gemeente count."""
    page.goto(BASE_URL)
    page.wait_for_selector("text=gemeenten", timeout=120000)

    initial_text = page.locator("text=gemeenten").first.text_content()
    initial_count = int(re.search(r"(\d+)", initial_text).group(1))

    # Select Noord-Holland from the province dropdown
    page.get_by_label("Provincie").select_option("NOORD-HOLLAND")
    page.wait_for_timeout(1500)

    filtered_text = page.locator("text=gemeenten").first.text_content()
    filtered_count = int(re.search(r"(\d+)", filtered_text).group(1))

    assert 0 < filtered_count < initial_count


def test_radius_filter(page: Page):
    """Radius filter with a gemeente name and non-zero radius reduces count."""
    page.goto(BASE_URL)
    page.wait_for_selector("text=gemeenten", timeout=120000)

    initial_text = page.locator("text=gemeenten").first.text_content()
    initial_count = int(re.search(r"(\d+)", initial_text).group(1))

    page.get_by_label("Middelpunt (gemeente)").fill("AMSTERDAM")

    # Move slider to 50 km
    slider = page.locator('input[type="range"]')
    slider.evaluate("el => { el.value = 50; el.dispatchEvent(new Event('change', {bubbles:true})); }")
    page.wait_for_timeout(2000)

    filtered_text = page.locator("text=gemeenten").first.text_content()
    filtered_count = int(re.search(r"(\d+)", filtered_text).group(1))

    assert 0 < filtered_count < initial_count


def test_map_is_rendered(page: Page):
    """The choropleth map (plotly chart) is present on the page."""
    page.goto(BASE_URL)
    page.wait_for_selector(".js-plotly-plot", timeout=120000)
    assert page.locator(".js-plotly-plot").count() >= 1


def test_download_button_present(page: Page):
    """A download button for CSV export is present."""
    page.goto(BASE_URL)
    page.wait_for_selector("text=gemeenten", timeout=120000)
    download_btn = page.get_by_text("Download gefilterde data (CSV)")
    expect(download_btn).to_be_visible()


def test_csv_download(page: Page):
    """Clicking the download button triggers a CSV file download."""
    page.goto(BASE_URL)
    page.wait_for_selector("text=gemeenten", timeout=120000)

    with page.expect_download() as dl_info:
        page.get_by_text("Download gefilterde data (CSV)").click()

    download = dl_info.value
    assert download.suggested_filename.endswith(".csv")
