import sys
from pathlib import Path
from dataclasses import dataclass, field

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from alerting import send_alert, _build_slack_payload  # noqa: E402


@dataclass
class FakeCheckResult:
    table: str
    column: str
    expectation_type: str
    severity: str = "critical"
    success: bool = False


@dataclass
class FakeReport:
    critical_failures: list = field(default_factory=list)


def test_send_alert_modo_simulado_sin_webhook_configurado(monkeypatch, capsys):
    monkeypatch.delenv("QUALITY_ALERT_WEBHOOK_URL", raising=False)
    report = FakeReport(
        critical_failures=[
            FakeCheckResult("dim_film", "rental_rate", "ExpectColumnValuesToBeBetween")
        ]
    )
    result = send_alert(report)
    captured = capsys.readouterr()
    assert result is True
    assert "SIMULACIÓN" in captured.out
    assert "dim_film.rental_rate" in captured.out


def test_build_slack_payload_incluye_todas_las_fallas_criticas():
    report = FakeReport(
        critical_failures=[
            FakeCheckResult("dim_film", "rental_rate", "ExpectColumnValuesToBeBetween"),
            FakeCheckResult("fct_rentals", "rental_id", "ExpectColumnValuesToBeUnique"),
        ]
    )
    payload = _build_slack_payload(report)
    assert "2" in payload["text"] or "dim_film.rental_rate" in payload["text"]
    assert "fct_rentals.rental_id" in payload["text"]
    assert "blocks" in payload


def test_build_slack_payload_trunca_a_10_fallas_y_avisa_el_resto():
    report = FakeReport(
        critical_failures=[
            FakeCheckResult("t", f"col_{i}", "SomeExpectation") for i in range(15)
        ]
    )
    payload = _build_slack_payload(report)
    assert "5 más" in payload["text"]
