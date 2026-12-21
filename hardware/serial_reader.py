import csv
import queue
import random
import threading
import time
from datetime import datetime
from typing import Any, Optional

ARDUINO_SOURCE = "arduino"
DEMO_SOURCE = "demo_real_format"
REPLAY_SOURCE = "csv_replay"

SERIAL_FIELDS = ["timestamp", "heart_rate", "hrv", "temperature", "uv", "activity", "alert"]


def _to_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


def _to_int(value: Any, default: Optional[int] = None) -> Optional[int]:
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return default


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _parse_timestamp(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).strip())
    except (TypeError, ValueError):
        return datetime.now()


def parse_serial_line(line: str) -> Optional[dict]:
    text = str(line).strip()
    if not text or text.lower().startswith("timestamp,"):
        return None
    try:
        parts = next(csv.reader([text]))
    except (csv.Error, StopIteration):
        return None
    if len(parts) < 5:
        return None
    parts = (parts + [""] * 7)[:7]
    heart_rate = _to_float(parts[1])
    temperature = _to_float(parts[3])
    if heart_rate is None or temperature is None:
        return None
    return {
        "timestamp": _parse_timestamp(parts[0]),
        "heart_rate": heart_rate,
        "hrv": _to_float(parts[2], 0.0) or 0.0,
        "temperature": temperature,
        "uv": _to_float(parts[4], 0.0) or 0.0,
        "activity": _to_int(parts[5], 0) or 0,
        "alert": _to_int(parts[6]),
    }


def parse_csv_text(text: str) -> list[dict]:
    rows = []
    for line in str(text).splitlines():
        row = parse_serial_line(line)
        if row is not None:
            rows.append(row)
    return rows


def reading_to_app_row(row: dict, source: str = ARDUINO_SOURCE) -> dict:
    return {
        "Time": _parse_timestamp(row.get("timestamp")),
        "Heart Rate": float(row.get("heart_rate") or 0.0),
        "HRV": float(row.get("hrv") or 0.0),
        "Temperature": float(row.get("temperature") or 0.0),
        "UV": float(row.get("uv") or 0.0),
        "Activity": int(row.get("activity") or 0),
        "source": source,
        "device_alert": row.get("alert"),
    }


def simulate_real_reading(previous: Optional[dict] = None, source: str = DEMO_SOURCE) -> dict:
    previous_activity = int(previous.get("Activity", 0)) if previous else random.randint(1200, 4200)
    activity = previous_activity + random.randint(4, 40)
    return {
        "Time": datetime.now(),
        "Heart Rate": round(_clamp(random.gauss(76, 5), 55, 112), 1),
        "HRV": round(_clamp(random.gauss(46, 7), 18, 82), 1),
        "Temperature": round(_clamp(random.gauss(36.8, 0.25), 35.8, 38.1), 2),
        "UV": round(_clamp(random.uniform(0, 9), 0, 11), 1),
        "Activity": activity,
        "source": source,
        "device_alert": None,
    }


def list_serial_ports() -> list[str]:
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    return [port.device for port in list_ports.comports()]


def read_single_line(port: str, baudrate: int = 115200, timeout: float = 2.0) -> Optional[dict]:
    if not port:
        return None
    try:
        import serial
    except ImportError:
        return None
    deadline = time.time() + timeout
    try:
        with serial.Serial(port, baudrate=baudrate, timeout=0.5) as connection:
            connection.reset_input_buffer()
            while time.time() < deadline:
                line = connection.readline().decode("utf-8", errors="ignore").strip()
                row = parse_serial_line(line)
                if row is not None:
                    return row
    except Exception:
        return None
    return None


class SerialReader:
    def __init__(self, port: str, baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.status = "disconnected"
        self.last_error = ""
        self.queue: queue.Queue = queue.Queue()
        self._connection = None
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()

    def start(self) -> bool:
        try:
            import serial
        except ImportError:
            self.status = "error"
            self.last_error = "pyserial is not installed"
            return False
        if self._thread is not None and self._thread.is_alive():
            return True
        try:
            self._connection = serial.Serial(self.port, baudrate=self.baudrate, timeout=1)
            self._stop.clear()
            self.status = "connected"
            self.last_error = ""
            self._thread = threading.Thread(target=self._read_loop, daemon=True)
            self._thread.start()
            return True
        except Exception as exc:
            self.status = "error"
            self.last_error = str(exc)
            return False

    def _read_loop(self) -> None:
        while not self._stop.is_set() and self._connection is not None:
            try:
                line = self._connection.readline().decode("utf-8", errors="ignore").strip()
            except Exception as exc:
                self.status = "error"
                self.last_error = str(exc)
                break
            if not line:
                continue
            row = parse_serial_line(line)
            if row is not None:
                self.queue.put(row)

    def drain(self, limit: int = 200) -> list[dict]:
        rows = []
        while len(rows) < limit:
            try:
                rows.append(self.queue.get_nowait())
            except queue.Empty:
                break
        return rows

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
        if self._connection is not None:
            try:
                self._connection.close()
            except Exception:
                pass
        self._connection = None
        self._thread = None
        self.status = "disconnected"
