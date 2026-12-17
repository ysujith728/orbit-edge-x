import json
from datetime import UTC
from types import SimpleNamespace
from unittest.mock import Mock

import psutil
import pytest

from shared.telemetry import ResourceTelemetry
from src.resource_management.resource_monitor import main, sample_resources


@pytest.fixture
def metrics(monkeypatch):
    cpu = Mock(return_value=25.0)
    memory = Mock(return_value=SimpleNamespace(percent=50.0, available=500_000_000))
    cores = Mock(return_value=8)
    disk = Mock(return_value=SimpleNamespace(total=1_000_000, free=250_000))
    for name, reader in (
        ("cpu_percent", cpu),
        ("virtual_memory", memory),
        ("cpu_count", cores),
        ("disk_usage", disk),
    ):
        monkeypatch.setattr(psutil, name, reader)
    return cpu, memory, cores, disk


def test_sample_has_host_metrics_and_round_trips(metrics):
    cpu, _, _, disk = metrics
    sample = sample_resources("worker-1", disk_path="clips", cpu_interval=0.5)
    cpu.assert_called_once_with(interval=0.5)
    disk.assert_called_once_with("clips")
    assert sample.cpu_percent == 25.0
    assert sample.memory_percent == 50.0
    assert sample.available_memory_mb == 500
    assert sample.cpu_cores == 8
    assert sample.disk_total_bytes == 1_000_000
    assert sample.disk_free_bytes == 250_000
    assert sample.resource_score == pytest.approx(0.65)
    assert sample.timestamp.tzinfo is UTC
    assert sample.event_id != sample_resources("worker-1").event_id
    assert ResourceTelemetry.model_validate_json(sample.model_dump_json()) == sample


def test_inaccessible_metrics_are_reported_as_null(metrics):
    cpu, _, cores, disk = metrics
    cpu.side_effect = psutil.AccessDenied
    cores.return_value = None
    disk.side_effect = FileNotFoundError
    sample = sample_resources("worker-1")
    assert sample.cpu_percent is None
    assert sample.cpu_cores is None
    assert sample.disk_total_bytes is None
    assert sample.disk_free_bytes is None
    assert sample.memory_percent == 50
    assert sample.resource_score == pytest.approx(0.2)


@pytest.mark.parametrize("interval", [0, -1, float("inf"), float("nan")])
def test_invalid_interval_is_rejected(interval):
    with pytest.raises(ValueError, match="sampling interval"):
        sample_resources("worker-1", cpu_interval=interval)


def test_cli_prints_json(monkeypatch, capsys, metrics):
    monkeypatch.setattr(
        "sys.argv",
        [
            "resource_monitor",
            "--node-id",
            "worker-1",
            "--cpu-weight",
            "1",
            "--memory-weight",
            "0",
        ],
    )
    main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["node_id"] == "worker-1"
    assert payload["resource_score"] == 0.75
