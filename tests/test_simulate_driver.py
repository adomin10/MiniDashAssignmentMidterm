"""The driver simulator, run against the real app through TestClient with a fake sleep (Slice 9)."""

import pytest

from scripts.simulate_driver import main, run

ORDER = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}], "address": "1 A St"}


class Recorder:
    """A send backed by the test client, and a fake sleep; both log to one list of events."""

    def __init__(self, client) -> None:
        self.client = client
        self.events: list[tuple] = []

    def send(self, method: str, path: str, body: dict | None) -> tuple[int, dict]:
        self.events.append((method, path, body))
        response = self.client.request(method, path, json=body)
        return response.status_code, response.json()

    def sleep(self, seconds: float) -> None:
        self.events.append(("sleep", seconds))

    def patches(self) -> list[dict]:
        return [event[2] for event in self.events if event[0] == "PATCH"]


def place_and_move(client, *statuses: str) -> None:
    assert client.post("/orders", json=ORDER).status_code == 201
    for status in statuses:
        assert client.patch("/orders/1/status", json={"status": status}).status_code == 200


def test_trk21_advances_placed_order_to_delivered(client, capsys):
    place_and_move(client)
    recorder = Recorder(client)

    exit_code = run(1, 1.5, recorder.send, recorder.sleep)

    assert exit_code == 0
    # The fixed test clock is 12:00 for every step; prep 20, default 3.0 km = 9 travel minutes.
    assert capsys.readouterr().out.splitlines() == [
        "Order 1: PLACED, ETA 2026-10-30T12:29:00Z",
        "Order 1: PREPARING, ETA 2026-10-30T12:29:00Z",  # 20 prep + 9 travel
        "Order 1: READY, ETA 2026-10-30T12:14:00Z",  # 5 pickup wait + 9 travel
        "Order 1: PICKED_UP, ETA 2026-10-30T12:09:00Z",  # 9 travel
        "Order 1: DELIVERED, ETA none",
    ]
    # It reads the order first, then waits the delay before every step.
    assert recorder.events == [
        ("GET", "/orders/1/tracking", None),
        ("sleep", 1.5),
        ("PATCH", "/orders/1/status", {"status": "PREPARING"}),
        ("sleep", 1.5),
        ("PATCH", "/orders/1/status", {"status": "READY"}),
        ("sleep", 1.5),
        ("PATCH", "/orders/1/status", {"status": "PICKED_UP"}),
        ("sleep", 1.5),
        ("PATCH", "/orders/1/status", {"status": "DELIVERED"}),
    ]
    assert client.get("/orders/1/tracking").json()["status"] == "DELIVERED"


def test_trk21_starts_from_the_current_status(client):
    place_and_move(client, "PREPARING", "READY")
    recorder = Recorder(client)

    assert run(1, 0, recorder.send, recorder.sleep) == 0
    assert recorder.patches() == [{"status": "PICKED_UP"}, {"status": "DELIVERED"}]


def test_trk22_api_error_stops_with_nonzero_exit(client, capsys):
    place_and_move(client)
    recorder = Recorder(client)

    def sleep_while_restaurant_acts(seconds: float) -> None:
        recorder.sleep(seconds)
        if len(recorder.patches()) == 1:  # after PREPARING, someone else marks it READY first
            client.patch("/orders/1/status", json={"status": "READY"})

    exit_code = run(1, 0, recorder.send, sleep_while_restaurant_acts)

    assert exit_code != 0
    assert "INVALID_TRANSITION" in capsys.readouterr().err
    # The rejected READY was its last call: nothing was sent after the error.
    assert recorder.patches() == [{"status": "PREPARING"}, {"status": "READY"}]
    assert recorder.events[-1] == ("PATCH", "/orders/1/status", {"status": "READY"})


def test_trk22_unknown_order_stops_with_nonzero_exit(client, capsys):
    recorder = Recorder(client)

    exit_code = run(999, 0, recorder.send, recorder.sleep)

    assert exit_code != 0
    assert "ORDER_NOT_FOUND" in capsys.readouterr().err
    assert recorder.patches() == []


@pytest.mark.parametrize(
    "moves",
    [("PREPARING", "READY", "PICKED_UP", "DELIVERED"), ("CANCELLED",)],
    ids=["DELIVERED", "CANCELLED"],
)
def test_trk23_terminal_order_sends_nothing(client, capsys, moves):
    place_and_move(client, *moves)
    recorder = Recorder(client)

    exit_code = run(1, 1.5, recorder.send, recorder.sleep)

    assert exit_code == 0
    assert capsys.readouterr().out == f"Order 1 is already {moves[-1]}: nothing to advance.\n"
    assert recorder.events == [("GET", "/orders/1/tracking", None)]  # no PATCH, no sleep


@pytest.mark.parametrize("moves", [(), ("PREPARING",), ("PREPARING", "READY")])
def test_trk24_never_sends_cancelled(client, moves):
    place_and_move(client, *moves)
    recorder = Recorder(client)

    run(1, 0, recorder.send, recorder.sleep)

    sent = [body["status"] for body in recorder.patches()]
    assert sent  # it did send something
    assert "CANCELLED" not in sent


def test_unreachable_api_exits_nonzero(capsys):
    # Nothing listens on port 9 (the "discard" port) on a development machine.
    exit_code = main(["1", "--delay", "0", "--base-url", "http://127.0.0.1:9"])

    assert exit_code != 0
    assert "cannot reach the API" in capsys.readouterr().err


def test_negative_delay_is_rejected():
    with pytest.raises(SystemExit) as stop:
        main(["1", "--delay", "-1"])

    assert stop.value.code == 2  # argparse's usage-error exit code
