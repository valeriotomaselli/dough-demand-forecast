"""Tests for the Streamlit app (M7): it runs in both languages, and its numbers are the
simulated kitchen's."""

import subprocess
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app" / "streamlit_app.py"

sys.path.insert(0, str(APP.parent))  # so that "import texts" works here too
from texts import TEXTS  # noqa: E402


def run_app(lang: str = "it") -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=120).run()
    if lang != "it":
        app.sidebar.radio[0].set_value(lang).run()
    return app


def year_metrics(app: AppTest) -> dict[str, str]:
    return {m.label: m.value for m in app.tabs[1].metric}


@pytest.mark.parametrize("lang", ["it", "en"])
def test_app_runs_without_errors(lang):
    app = run_app(lang)
    assert not app.exception
    assert len(app.tabs) == 3
    assert app.title[0].value == TEXTS[lang]["title"]


def test_friday_evening_matches_the_simulated_kitchen():
    # 13/03/2026, dough made after the service, rule at 99.5% (see test_dashboard.py)
    app = run_app()
    assert "**105 panetti**" in app.success[0].value
    assert "148 panetti buoni" in app.tabs[0].caption[-1].value
    assert app.sidebar.caption[0].value.endswith("99,5% dei giorni.")


def test_the_mode_changes_the_euros_not_the_dough():
    app = run_app()
    euros, dough = year_metrics(app)["Costo totale"], app.success[0].value
    app.sidebar.radio[2].set_value("bin").run()  # leftover dough thrown away
    assert year_metrics(app)["Costo totale"] != euros
    assert app.success[0].value == dough


def test_zero_days_without_dough_at_the_lowest_price():
    app = run_app()
    app.sidebar.slider[0].set_value(0).run()
    assert year_metrics(app)["Giorni senza impasto"] == "0"
    # 99.8% already ran out on no day of the test year, and costs less than 100%
    assert app.sidebar.caption[0].value.endswith("99,8% dei giorni.")


def test_dough_made_before_the_service_shows_an_estimated_fridge():
    app = run_app()
    app.sidebar.radio[1].set_value("before").run()
    assert not app.exception
    assert app.tabs[0].info[0].value == TEXTS["it"]["fridge_estimated_note"]


def test_every_text_exists_in_both_languages():
    assert set(TEXTS["it"]) == set(TEXTS["en"])


def test_the_app_does_not_load_the_models():
    # ADR 0012: no model fitting online, so statsmodels and scikit-learn stay unloaded
    code = (
        "import sys\n"
        "from streamlit.testing.v1 import AppTest\n"
        f"app = AppTest.from_file({str(APP)!r}, default_timeout=120).run()\n"
        "assert not app.exception, app.exception\n"
        "print(sorted(m for m in ('statsmodels', 'sklearn') if m in sys.modules))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, check=True
    )
    assert result.stdout.strip().splitlines()[-1] == "[]"
