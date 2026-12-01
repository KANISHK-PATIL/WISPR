from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation

from ..schemas import AnalysisEvent, AnalysisTerm, ExtractionPayload

_DIGIT_TRANSLATION = str.maketrans(
    "०१२३४५६७८९০১২৩৪৫৬৭৮৯௦௧௨௩௪௫௬௭௮௯౦౧౨౩౪౫౬౭౮౯",
    "0123456789012345678901234567890123456789",
)
_NUMBER_PATTERN = re.compile(r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)")
MAX_REASONABLE_AMOUNT = Decimal("1000000000000")
_UNIT_ALIASES = {
    "kg": ("kg", "kilogram", "kilograms", "kilo", "किलो", "किलोग्राम", "কেজি", "கிலோ", "కిలో"),
    "quintal": ("quintal", "क्विंटल", "কুইন্টাল", "குவிண்டால்", "క్వింటాల్"),
    "tonne": ("tonne", "ton", "टन", "টন", "டன்", "టన్ను"),
    "piece": ("piece", "pieces", "पीस", "টুকরা", "துண்டு", "ముక్క"),
    "dozen": ("dozen", "दर्जन", "ডজন", "டஜன்", "డజను"),
    "litre": ("litre", "liter", "लीटर", "লিটার", "லிட்டர்", "లీటర్"),
    "bag": ("bag", "बोरी", "ব্যাগ", "பை", "సంచి"),
}
_CURRENCY_MARKERS = ("₹", "rs", "rupee", "रुपये", "रुपया", "টাকা", "ரூபாய்", "రూపాయలు", "రూపాయి")


def normalize_evidence(value: str) -> str:
    normalized = unicodedata.normalize("NFC", value)
    return " ".join(normalized.split())


def _number_values(text: str) -> set[Decimal]:
    ascii_text = unicodedata.normalize("NFC", text).translate(_DIGIT_TRANSLATION)
    results: set[Decimal] = set()
    for token in _NUMBER_PATTERN.findall(ascii_text):
        candidates = {token.replace(",", "")}
        if token.count(",") == 1 and "." not in token:
            candidates.add(token.replace(",", "."))
        for candidate in candidates:
            try:
                results.add(Decimal(candidate))
            except InvalidOperation:
                continue
    return results


def _amount_has_currency_marker(text: str, amount: Decimal) -> bool:
    ascii_text = unicodedata.normalize("NFC", text).translate(_DIGIT_TRANSLATION).casefold()
    for match in _NUMBER_PATTERN.finditer(ascii_text):
        try:
            token_value = Decimal(match.group().replace(",", ""))
        except InvalidOperation:
            continue
        if token_value.normalize() != amount.normalize():
            continue
        before = ascii_text[max(0, match.start() - 20):match.start()].rstrip()
        after = ascii_text[match.end():match.end() + 20].lstrip()
        if any(before.endswith(marker) for marker in _CURRENCY_MARKERS) or any(after.startswith(marker) for marker in _CURRENCY_MARKERS):
            return True
    return False


def _unit_aliases(session_unit: str) -> tuple[str, ...]:
    return _UNIT_ALIASES.get(session_unit.casefold(), (session_unit.casefold(),))


def _canonical_unit(unit: str) -> str:
    folded = unit.casefold()
    for canonical, aliases in _UNIT_ALIASES.items():
        if folded in aliases:
            return canonical
    return folded


def _evidence_has_unit(evidence: str, session_unit: str) -> bool:
    normalized = normalize_evidence(evidence).casefold()
    return any(alias.casefold() in normalized for alias in _unit_aliases(session_unit) if alias)


def _amount_has_unit_marker(text: str, amount: Decimal, session_unit: str | None) -> bool:
    ascii_text = unicodedata.normalize("NFC", text).translate(_DIGIT_TRANSLATION)
    for match in _NUMBER_PATTERN.finditer(ascii_text):
        try:
            token_value = Decimal(match.group().replace(",", ""))
        except InvalidOperation:
            continue
        if token_value.normalize() != amount.normalize():
            continue
        nearby = ascii_text[max(0, match.start() - 12):match.end() + 32]
        if session_unit is not None and _evidence_has_unit(nearby, session_unit):
            return True
        if session_unit is None and any(alias.casefold() in normalize_evidence(nearby).casefold() for aliases in _UNIT_ALIASES.values() for alias in aliases):
            return True
    return False


def _verified_evidence(evidence: str, original_text: str) -> bool:
    return bool(evidence.strip()) and normalize_evidence(evidence) in normalize_evidence(original_text)


def verify_extraction(payload: ExtractionPayload, original_text: str, session_unit: str | None) -> ExtractionPayload:
    checked_events: list[AnalysisEvent] = []
    clarifications = list(payload.clarifications)
    source_numbers = _number_values(original_text)
    for event in payload.events:
        if event.amount is not None:
            try:
                amount = Decimal(str(event.amount))
            except InvalidOperation:
                continue
            if not amount.is_finite() or amount < 0 or amount > MAX_REASONABLE_AMOUNT:
                continue
        verified = _verified_evidence(event.evidence, original_text)
        if event.amount is not None:
            amount_value = Decimal(str(event.amount))
            evidence_numbers = _number_values(event.evidence)
            verified = verified and amount_value.normalize() in {number.normalize() for number in source_numbers}
            verified = verified and amount_value.normalize() in {number.normalize() for number in evidence_numbers}
        if event.type == "price_proposal":
            if event.amount is None:
                verified = False
            elif not _amount_has_currency_marker(original_text, Decimal(str(event.amount))):
                verified = False
            source_states_unit = event.amount is not None and _amount_has_unit_marker(original_text, Decimal(str(event.amount)), session_unit)
            evidence_unit = event.unit
            if session_unit is None and event.amount is not None:
                evidence_unit = next((code for code in _UNIT_ALIASES if _amount_has_unit_marker(original_text, Decimal(str(event.amount)), code)), None)
            event_unit_matches = (session_unit is None and (event.unit is None or (evidence_unit is not None and _canonical_unit(event.unit) == evidence_unit))) or (session_unit is not None and (event.unit is None or _canonical_unit(event.unit) == _canonical_unit(session_unit)))
            if event.unit and not event_unit_matches:
                if "unit_mismatch" not in clarifications:
                    clarifications.append("unit_mismatch")
            elif not source_states_unit:
                if "ambiguous_price_basis" not in clarifications:
                    clarifications.append("ambiguous_price_basis")
            verified = verified and event_unit_matches and source_states_unit and (session_unit is not None or evidence_unit is not None)
            if source_states_unit and event_unit_matches and event.unit is None and (session_unit is not None or evidence_unit is not None):
                event = event.model_copy(update={"unit": session_unit or evidence_unit})
        elif event.unit and session_unit is not None and event.unit.casefold() != session_unit.casefold():
            if "unit_mismatch" not in clarifications:
                clarifications.append("unit_mismatch")
            verified = False
        checked_events.append(event.model_copy(update={"verified": verified}))

    checked_terms = [
        term.model_copy(update={"verified": _verified_evidence(term.evidence, original_text)})
        for term in payload.terms
    ]
    return ExtractionPayload(events=checked_events, terms=checked_terms, clarifications=clarifications)
