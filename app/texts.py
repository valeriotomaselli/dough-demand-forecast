"""User-interface texts in Italian and English, and number formatting.

Every key must exist in both languages (a test checks it).
"""

TEXTS = {
    "it": {
        "title": "🍕 Quanti panetti faccio per domani?",
        "subtitle": (
            "Previsione delle pizze e panetti da preparare per una pizzeria a Roma. "
            "Dati di esempio sintetici, meteo reale."
        ),
        "settings_hint": (
            "Quando fai l'impasto, cosa fai di quello avanzato e quanto rischio accetti: "
            "si cambiano nella barra laterale (sul telefono: » in alto a sinistra)."
        ),
        "loading": "Preparo un anno di cucina simulata: solo alla prima apertura, qualche secondo…",
        "sidebar_header": "Il tuo locale",
        "timing": "Quando fai l'impasto?",
        "timing_after": "Dopo il servizio",
        "timing_before": "Prima del servizio",
        "timing_help": (
            "Dopo il servizio conti i panetti rimasti. Prima del servizio non sai ancora "
            "quanti ne userai stasera: il frigo per domani è stimato."
        ),
        "mode": "L'impasto avanzato…",
        "mode_bread": "diventa pane o cibo per il personale",
        "mode_bin": "si butta",
        "mode_help": (
            "Pane per il personale: si perde metà del costo del panetto. "
            "Buttato: si perde tutto il costo, più lavoro e smaltimento se li indichi."
        ),
        "extra_cost": "Lavoro e smaltimento per panetto buttato (€)",
        "days": "Giorni senza impasto accettati in un anno",
        "days_help": (
            "Meno giorni senza impasto vuol dire più panetti avanzati. Il valore di "
            "partenza è la scelta della regola, fatta sugli anni precedenti."
        ),
        "coverage_caption": "Margine di sicurezza: impasto sufficiente nel {coverage} dei giorni.",
        "tab_tonight": "Stasera",
        "tab_year": "Un anno in euro",
        "tab_risk": "Quanto rischio?",
        "view": "Cosa vuoi vedere?",
        "view_real": "Domani vero",
        "view_relive": "Rivivi una sera dell'anno di prova",
        "real_intro": (
            "Oggi e domani veri per la pizzeria di esempio a Roma: calendario vero, meteo "
            "previsto. I numeri sono quelli del locale di esempio: per il tuo servono i "
            "tuoi dati."
        ),
        "weather_forecast": "Meteo previsto: {mm} mm di pioggia, minima {temp} °C.",
        "weather_missing": (
            "Previsione meteo non disponibile in questo momento: indica tu pioggia e freddo."
        ),
        "weather_credit": "Meteo: Open-Meteo.com (CC BY 4.0).",
        "ask_rain": "Pioggia (almeno 2 mm)",
        "ask_very_cold": "Molto freddo (minima fino a 2 °C)",
        "ask_evening_match": "Partita importante la sera (dalle 20)",
        "ask_city_event": "Evento che blocca la città",
        "calendar_knows": "Calendario: {notes}.",
        "fridge_good_input": "Panetti buoni per domani, contati dopo il servizio",
        "fridge_now_input": "Panetti in frigo adesso",
        "fridge_last_input": "di cui fatti 2 giorni fa (stasera è il loro ultimo servizio)",
        "relive": "La sera da rivivere",
        "relive_help": "Dicembre 2025 – novembre 2026: l'anno su cui la regola è valutata.",
        "step_tonight": "1. Stasera, {date}",
        "step_tomorrow": "2. Domani, {date}",
        "step_fridge": "3. Il frigo",
        "step_todo": "4. Cosa fare",
        "pizzas_expected": "Pizze previste",
        "takeaway_part": "di cui circa {n} da asporto",
        "model_knows": "Il modello sa che domani: {notes}",
        "model_knows_nothing": "Domani: nessun evento particolare, nessuna pioggia prevista.",
        "note_is_holiday": "è festivo",
        "note_is_bridge_day": "è un ponte",
        "note_evening_match": "c'è una partita importante la sera",
        "note_city_event": "c'è un evento che blocca la città",
        "note_new_years_eve": "è San Silvestro",
        "note_ferragosto": "è Ferragosto",
        "note_valentines_day": "è San Valentino",
        "note_rain": "è prevista pioggia",
        "note_very_cold": "è previsto molto freddo",
        "fridge_after": (
            "Dopo il servizio restano **{left} panetti buoni** per domani (fatti ieri: "
            "domani sono a 48 ore, ultimo giorno buono)."
        ),
        "fridge_to_bread": (
            "Panetti di 2 giorni fa non usati stasera: **{n}** → pane o cibo per il personale."
        ),
        "fridge_to_bin": "Panetti di 2 giorni fa non usati stasera: **{n}** → da buttare.",
        "fridge_now": (
            "Adesso in frigo: **{now} panetti**, di cui {last} fatti 2 giorni fa "
            "(stasera è il loro ultimo servizio)."
        ),
        "fridge_tonight": "Per stasera conto **{n} pizze**: una serata piena, per sicurezza.",
        "fridge_estimated": "Restano stimati per domani: **{left} panetti buoni**.",
        "fridge_estimated_note": (
            "Frigo stimato: se stasera lavori più del previsto, per domani ne servono di più."
        ),
        "make": "Fai **{n} panetti** per domani.",
        "make_none": "Non fare impasto: per domani bastano quelli in frigo.",
        "make_why": (
            "Obiettivo per domani: {target} panetti buoni (previsione {forecast} pizze "
            "più il margine di sicurezza) − {left} in frigo = {n}."
        ),
        "what_happened": "Com'è andata davvero",
        "happened_ok": (
            "Domani sono arrivate **{demand} richieste di pizza** e c'erano **{available} "
            "panetti**: l'impasto è bastato."
        ),
        "happened_short": (
            "Domani sono arrivate **{demand} richieste di pizza** ma c'erano solo "
            "**{available} panetti**: impasto finito, {missing} pizze mancate."
        ),
        "year_caption": (
            "Anno di prova dicembre 2025 – novembre 2026, stessa domanda per entrambi i metodi. "
            "Metodo tradizionale: il massimo venduto nello stesso giorno delle ultime 3 "
            "settimane + 20 panetti."
        ),
        "rule": "Regola",
        "traditional": "Metodo tradizionale",
        "kpi_sold_out_days": "Giorni senza impasto",
        "kpi_missing": "Pizze mancate",
        "kpi_leftover": "Panetti avanzati",
        "kpi_cost": "Costo totale",
        "kpi_cost_help": "Margine perso per le pizze mancate + costo dei panetti avanzati.",
        "vs_traditional": "{delta} rispetto al metodo tradizionale",
        "month": "Mese",
        "cost_eur": "Costo (€)",
        "monthly_title": "Costo mese per mese",
        "risk_intro": (
            "Ogni punto è un margine di sicurezza diverso. Più a sinistra: meno giorni senza "
            "impasto, ma più panetti avanzati. Il punto più basso costa meno."
        ),
        "risk_x": "Giorni senza impasto in un anno",
        "risk_y": "Costo in un anno (€)",
        "risk_choice": "La tua scelta",
        "risk_points": "Margini di sicurezza",
        "risk_caption": (
            "La curva è calcolata sull'anno di prova, per farti vedere il compromesso. "
            "Il valore di partenza del cursore è scelto sugli anni precedenti, senza "
            "guardare l'anno di prova."
        ),
        "coverage": "Copertura",
    },
    "en": {
        "title": "🍕 How many dough balls for tomorrow?",
        "subtitle": (
            "Pizza forecast and dough balls to make for a pizzeria in Rome. "
            "Synthetic sample data, real weather."
        ),
        "settings_hint": (
            "When you make the dough, what happens to the leftovers and how much risk you "
            "accept: change them in the sidebar (on a phone: » at the top left)."
        ),
        "loading": "Simulating one year of kitchen: only at the first visit, a few seconds…",
        "sidebar_header": "Your restaurant",
        "timing": "When do you make the dough?",
        "timing_after": "After the service",
        "timing_before": "Before the service",
        "timing_help": (
            "After the service you count the dough left. Before the service you do not know "
            "yet how much tonight will use: tomorrow's fridge is an estimate."
        ),
        "mode": "Leftover dough…",
        "mode_bread": "becomes bread/staff food",
        "mode_bin": "is thrown away",
        "mode_help": (
            "Staff bread: half the cost of the dough ball is lost. Thrown away: all of it, "
            "plus work and disposal if you enter them."
        ),
        "extra_cost": "Work and disposal per dough ball thrown away (€)",
        "days": "Days without dough accepted in a year",
        "days_help": (
            "Fewer days without dough means more leftover dough. The starting value is the "
            "rule's choice, made on the previous years."
        ),
        "coverage_caption": "Safety margin: enough dough on {coverage} of the days.",
        "tab_tonight": "Tonight",
        "tab_year": "One year in euros",
        "tab_risk": "How much risk?",
        "view": "What do you want to see?",
        "view_real": "Tomorrow for real",
        "view_relive": "Relive an evening of the test year",
        "real_intro": (
            "Today and tomorrow for real for the example pizzeria in Rome: real calendar, "
            "forecast weather. The numbers are the example restaurant's: yours need your "
            "own data."
        ),
        "weather_forecast": "Weather forecast: {mm} mm of rain, minimum {temp} °C.",
        "weather_missing": "No weather forecast right now: tell the model about rain and cold.",
        "weather_credit": "Weather: Open-Meteo.com (CC BY 4.0).",
        "ask_rain": "Rain (at least 2 mm)",
        "ask_very_cold": "Very cold (minimum 2 °C or less)",
        "ask_evening_match": "Big evening match (from 20:00)",
        "ask_city_event": "An event blocks the city",
        "calendar_knows": "Calendar: {notes}.",
        "fridge_good_input": "Good dough balls for tomorrow, counted after the service",
        "fridge_now_input": "Dough balls in the fridge now",
        "fridge_last_input": "of which made 2 days ago (tonight is their last service)",
        "relive": "The evening to relive",
        "relive_help": "December 2025 – November 2026: the year the rule is evaluated on.",
        "step_tonight": "1. Tonight, {date}",
        "step_tomorrow": "2. Tomorrow, {date}",
        "step_fridge": "3. The fridge",
        "step_todo": "4. What to do",
        "pizzas_expected": "Pizzas expected",
        "takeaway_part": "about {n} of them takeaway",
        "model_knows": "The model knows that tomorrow: {notes}",
        "model_knows_nothing": "Tomorrow: nothing special, no rain forecast.",
        "note_is_holiday": "it is a public holiday",
        "note_is_bridge_day": "it is a bridge day",
        "note_evening_match": "there is a big evening match",
        "note_city_event": "an event blocks the city",
        "note_new_years_eve": "it is New Year's Eve",
        "note_ferragosto": "it is Ferragosto",
        "note_valentines_day": "it is Valentine's Day",
        "note_rain": "rain is forecast",
        "note_very_cold": "a very cold evening is forecast",
        "fridge_after": (
            "After the service there are **{left} good dough balls** left for tomorrow "
            "(made yesterday: tomorrow they are 48 hours old, their last good day)."
        ),
        "fridge_to_bread": (
            "Dough made 2 days ago and not used tonight: **{n}** → bread/staff food."
        ),
        "fridge_to_bin": "Dough made 2 days ago and not used tonight: **{n}** → thrown away.",
        "fridge_now": (
            "In the fridge now: **{now} dough balls**, {last} of them made 2 days ago "
            "(tonight is their last service)."
        ),
        "fridge_tonight": "For tonight I count **{n} pizzas**: a busy evening, to be safe.",
        "fridge_estimated": "Estimated left for tomorrow: **{left} good dough balls**.",
        "fridge_estimated_note": (
            "Estimated fridge: if tonight is busier than expected, tomorrow needs more."
        ),
        "make": "Make **{n} dough balls** for tomorrow.",
        "make_none": "Make no dough: the fridge is enough for tomorrow.",
        "make_why": (
            "Target for tomorrow: {target} good dough balls (forecast {forecast} pizzas plus "
            "the safety margin) − {left} in the fridge = {n}."
        ),
        "what_happened": "What really happened",
        "happened_ok": (
            "Tomorrow **{demand} pizzas were asked for** and there were **{available} dough "
            "balls**: the dough was enough."
        ),
        "happened_short": (
            "Tomorrow **{demand} pizzas were asked for** but there were only **{available} "
            "dough balls**: the dough ran out, {missing} pizzas missed."
        ),
        "year_caption": (
            "Test year December 2025 – November 2026, the same demand for both methods. "
            "Traditional method: the most sold on the same weekday in the last 3 weeks "
            "+ 20 dough balls."
        ),
        "rule": "Rule",
        "traditional": "Traditional method",
        "kpi_sold_out_days": "Days without dough",
        "kpi_missing": "Pizzas missed",
        "kpi_leftover": "Leftover dough balls",
        "kpi_cost": "Total cost",
        "kpi_cost_help": "Margin lost on missed pizzas + cost of the leftover dough.",
        "vs_traditional": "{delta} vs the traditional method",
        "month": "Month",
        "cost_eur": "Cost (€)",
        "monthly_title": "Cost month by month",
        "risk_intro": (
            "Each point is a different safety margin. Further left: fewer days without dough, "
            "but more leftover dough. The lowest point costs the least."
        ),
        "risk_x": "Days without dough in a year",
        "risk_y": "Cost in a year (€)",
        "risk_choice": "Your choice",
        "risk_points": "Safety margins",
        "risk_caption": (
            "The curve is computed on the test year, to show the trade-off. The slider's "
            "starting value is chosen on the previous years, without looking at the test year."
        ),
        "coverage": "Coverage",
    },
}

WEEKDAYS = {
    "it": ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}

MONTHS = {
    "it": ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
}


def t(lang: str, key: str, **values) -> str:
    return TEXTS[lang][key].format(**values)


def day_label(day, lang: str) -> str:
    """ "venerdì 13/03/2026" or "Friday 2026-03-13"."""
    weekday = WEEKDAYS[lang][day.weekday()]
    date = day.strftime("%d/%m/%Y") if lang == "it" else day.strftime("%Y-%m-%d")
    return f"{weekday} {date}"


def month_label(month: str, lang: str) -> str:
    """ "2026-03" -> "mar 2026" / "Mar 2026"."""
    year, number = month.split("-")
    return f"{MONTHS[lang][int(number) - 1]} {year}"


def _number(value: float, decimals: int, lang: str) -> str:
    text = f"{value:,.{decimals}f}"  # 1,234.5
    if lang == "it":  # 1.234,5
        text = text.replace(",", "_").replace(".", ",").replace("_", ".")
    return text


def decimal(value: float, lang: str, decimals: int = 1) -> str:
    return _number(value, decimals, lang)


def integer(value: float, lang: str) -> str:
    return _number(round(value), 0, lang)


def eur(value: float, lang: str, decimals: int = 0) -> str:
    number = _number(value, decimals, lang)
    return f"{number} €" if lang == "it" else f"€{number}"


def signed(value: float, lang: str, money: bool = False) -> str:
    """A change that always STARTS with its sign ("-46 €", "+3"): st.metric reads the
    direction of a text delta from its first character."""
    sign = "-" if value < 0 else "+"
    return sign + (eur(abs(value), lang) if money else integer(abs(value), lang))


def pct(fraction: float, lang: str, decimals: int = 1) -> str:
    return f"{_number(fraction * 100, decimals, lang)}%"
