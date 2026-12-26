"""PhotoBuddy R22 — 감열 인화기 드라이버 (기본: THOUSTA 라벨 프린터 S1, 2026-12-08 확정).

인화기 모델(PB_PRINTER_MODEL):
- s1   (기본) THOUSTA 라벨 프린터 S1: 83x83x44mm, 150g, USB-C 5V/1A, 내장 1200mAh(3.7V),
       57mm 감열지(57x30 롤). 전용 7.4V 컨버터(D3)가 필요 없다. 12V·7.4V를 USB-C에 넣지 않는다.
- t7us (이전 계획) 58mm 패널형 감열 프린터 T7-US(옵션 2 BLACK-USB TTL), DC 7.4V(D3).

[S1 미확인 사항 — 실물로 먼저 확인]
S1이 USB-C로 데이터를 받는지(USB 프린터 클래스, /dev/usb/lp0), 블루투스 SPP(시리얼, /dev/rfcomm0)로
ESC/POS를 받는지, 휴대폰 전용 앱(BLE 독자 프로토콜)만 쓰는지 아직 모른다. 그래서 백엔드를 셋 다 둔다.
  1) Pi에 USB-C로 꽂고 `lsusb`, `ls /dev/usb/lp*` → lp0가 생기면 PB_PRINTER=usb
  2) 안 생기면 `bluetoothctl`로 페어링 후 `sudo rfcomm bind 0 <MAC> 1` → PB_PRINTER=bt
  3) 둘 다 안 되면(BLE 전용 앱) PB_PRINTER=file: 인쇄용 1-bit 이미지를 스풀 폴더에 저장하고,
     직원이 휴대폰 앱으로 인쇄한다. 손님은 QR로 사진을 받는 흐름이 그대로 동작한다.
인쇄 폭(384점 = 48mm @203dpi)도 S1 실물 값이 아니라 58mm급 감열 프린터의 일반값이다(PB_PRINTER_WIDTH_PX로 바꿈).
라벨지(칼선 있는 57x30 라벨)를 쓰면 4컷 띠가 라벨 사이 틈에서 잘린다. 연속 감열지 롤을 쓴다.

[Gemini R22 Patch]
- PB_PRINTER=auto 모드에서 /dev/serial0로의 무음 폴백 제거 (TTL 사용 시 PB_PRINTER=ttl 명시).
- encode_escpos_raster()의 파이썬 이중 루프를 Pillow C 레벨 tobytes()로 교체해 Pi 4 속도 대폭 개선
  (기존 비트 출력과 100% 바이트 동일).
- 선택적 ESC 7 가열 도트 제한(PB_PRINTER_ESC7=1) 및 흑색 도트 밀도 계산(black_density_ratio) 추가.

환경변수:
  PB_PRINTER=auto|usb|bt|ttl|file|mock  (기본: auto. auto는 USB lp0 → 블루투스 rfcomm 순서로만 찾는다.
                                         TTL과 file은 자동으로 고르지 않는다)
  PB_PRINTER_MODEL=s1|t7us              (기본: s1)
  PB_PRINTER_USB=/dev/usb/lp0
  PB_PRINTER_BT=/dev/rfcomm0
  PB_PRINTER_TTL=/dev/serial0           (T7-US 전용)
  PB_PRINTER_BAUD=9600
  PB_PRINTER_SPOOL=<booth>/print_spool  (file 모드 저장 폴더)
  PB_PRINTER_WIDTH_PX=384
  PB_PRINTER_ESC7=0|1           (기본: 0, 1이면 ESC 7 7 80 2 전송: 실물 명령 지원·발열·전류는 별도 확인)
"""
import os
import queue
import threading
import time
import uuid
from pathlib import Path
from typing import Dict, Optional

from PIL import Image, ImageEnhance, ImageOps

PRINT_WIDTH_PX = 384  # 58mm급 감열지 유효 인쇄 폭 (48mm @ 203 dpi). S1 실물 값은 미확인

PRINTER_MODELS = {
    "s1": dict(name="THOUSTA 라벨 프린터 S1", width_px=384, power="USB-C 5V/1A + 내장 1200mAh",
               backends=("usb", "bt", "file", "mock")),
    "t7us": dict(name="58mm 패널형 감열 프린터 T7-US", width_px=384, power="DC 7.4V (D3, XL4015)",
                 backends=("usb", "ttl", "file", "mock")),
}
# 블루투스 SPP는 USB보다 느리고 버퍼가 작다: 청크를 작게, 간격을 길게
CHUNK_ROWS = {"usb": 48, "ttl": 48, "bt": 24}
CHUNK_GAP_S = {"usb": 0.06, "ttl": 0.12, "bt": 0.15}
ESC = b"\x1b"
GS = b"\x1d"


def prepare_thermal_bitmap(img: Image.Image, width: int = PRINT_WIDTH_PX,
                           contrast: float = 1.25, brightness: float = 1.05) -> Image.Image:
    """컬러 이미지를 384px 폭 1-bit Floyd-Steinberg 디더링 비트맵으로 변환."""
    gray = ImageOps.grayscale(img)
    new_h = max(1, round(gray.height * width / gray.width))
    gray = gray.resize((width, new_h), Image.Resampling.LANCZOS)
    gray = ImageOps.autocontrast(gray, cutoff=2)
    gray = ImageEnhance.Contrast(gray).enhance(contrast)
    gray = ImageEnhance.Brightness(gray).enhance(brightness)
    # mode '1'은 기본적으로 Floyd-Steinberg 디더링 적용 (0=검정, 255=흰색)
    return gray.convert("1")


def black_density_ratio(bw_img: Image.Image) -> float:
    """1-bit 이미지에서 실제 발열되는 검정 도트 비율(0.0~1.0)을 반환."""
    total = bw_img.width * bw_img.height
    if total <= 0:
        return 0.0
    hist = bw_img.convert("L").histogram()
    return hist[0] / total


def encode_escpos_raster(bw_img: Image.Image, chunk_rows: int = 48,
                         heat_limit_esc7: Optional[bool] = None) -> list:
    """1-bit 이미지를 ESC/POS GS v 0 래스터 명령어 청크 리스트로 인코딩.

    청크 전송과 선택 ESC 7 명령은 과전류 보호를 보장하지 않는다. 실물 전원·버퍼·명령 지원을 확인한다.
    Pillow C 레벨 패킹(tobytes)으로 기존 비트 연산과 동일한 바이트를 고속 생성한다.
    """
    w, h = bw_img.size
    pad_w = ((w + 7) // 8) * 8
    if pad_w != w:
        canvas = Image.new("1", (pad_w, h), 1)
        canvas.paste(bw_img, (0, 0))
        bw_img = canvas
        w = pad_w
    bytes_per_row = w // 8
    # PIL '1': 0=black(dot=1), 255=white(dot=0) -> invert so black becomes bit 1 (MSB-first).
    raw = ImageOps.invert(bw_img.convert("L")).convert("1", dither=Image.Dither.NONE).tobytes()

    if heat_limit_esc7 is None:
        heat_limit_esc7 = os.environ.get("PB_PRINTER_ESC7", "0") == "1"

    chunks = []
    init_cmd = ESC + b"@" + ESC + b"a\x01"
    if heat_limit_esc7:
        # ESC 7 n1 n2 n3: max heating dots=(7+1)*8=64, heat time=80*10us, heat interval=2*10us
        init_cmd += ESC + b"7\x07\x50\x02"
    chunks.append(init_cmd)

    for y0 in range(0, h, chunk_rows):
        bh = min(chunk_rows, h - y0)
        header = GS + b"v0\x00" + bytes([
            bytes_per_row & 0xFF, (bytes_per_row >> 8) & 0xFF,
            bh & 0xFF, (bh >> 8) & 0xFF,
        ])
        start = y0 * bytes_per_row
        end = (y0 + bh) * bytes_per_row
        chunks.append(header + raw[start:end])
    # 용지 절취선까지 4줄 피드
    chunks.append(b"\n\n\n\n")
    return chunks


class ThermalPrinterManager:
    """비동기 백그라운드 큐를 사용하는 감열 프린터 매니저."""

    def __init__(self, mode: Optional[str] = None, model: Optional[str] = None):
        self.mode = (mode or os.environ.get("PB_PRINTER", "auto")).strip().lower()
        self.model = (model or os.environ.get("PB_PRINTER_MODEL", "s1")).strip().lower()
        if self.model not in PRINTER_MODELS:
            raise ValueError(f"알 수 없는 인화기 모델: {self.model!r} (s1 또는 t7us)")
        self.width_px = int(os.environ.get("PB_PRINTER_WIDTH_PX", PRINTER_MODELS[self.model]["width_px"]))
        self.usb_dev = os.environ.get("PB_PRINTER_USB", "/dev/usb/lp0")
        self.bt_dev = os.environ.get("PB_PRINTER_BT", "/dev/rfcomm0")
        self.spool_dir = Path(os.environ.get("PB_PRINTER_SPOOL", str(Path(__file__).resolve().parent / "print_spool")))
        self.ttl_dev = os.environ.get("PB_PRINTER_TTL", "/dev/serial0")
        self.ttl_baud = int(os.environ.get("PB_PRINTER_BAUD", "9600"))
        self.active_backend = self._detect_backend()
        self._q: "queue.Queue[tuple]" = queue.Queue(maxsize=2)
        self._jobs: Dict[str, dict] = {}
        self._lock = threading.Lock()
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()
        print(f"[printer] {PRINTER_MODELS[self.model]['name']} · 백엔드: {self.active_backend}")

    def _detect_backend(self) -> str:
        if self.mode == "mock":
            return "mock"
        if self.mode == "file":
            return "file"
        if self.mode in ("auto", "usb") and os.path.exists(self.usb_dev):
            return "usb"
        # Bluetooth SPP exists only after `rfcomm bind`, so auto may use it after USB.
        if self.mode in ("auto", "bt") and os.path.exists(self.bt_dev):
            return "bt"
        # TTL UART is enabled only when explicitly requested (PB_PRINTER=ttl),
        # never as a silent fallback from auto when /dev/serial0 exists without a printer.
        if self.mode == "ttl" and os.path.exists(self.ttl_dev):
            return "ttl"
        if self.mode not in ("auto", "usb", "bt", "ttl", "file", "mock"):
            raise ValueError(f"알 수 없는 프린터 모드: {self.mode!r}")
        raise RuntimeError("실물 프린터 없음(USB lp0·블루투스 rfcomm 둘 다 없음) — "
                           "mock·ttl·file 모드는 명시적으로 선택하세요")

    def submit(self, img: Image.Image, save_preview_path: Optional[Path] = None) -> dict:
        job_id = uuid.uuid4().hex[:10]
        job = {"job_id": job_id, "status": "queued", "backend": self.active_backend, "message": "인쇄 대기 중"}
        with self._lock:
            for old in list(self._jobs):
                if len(self._jobs)<100: break
                if self._jobs[old]["status"] in ("done","error"): self._jobs.pop(old)
            self._jobs[job_id] = job
        try:
            self._q.put_nowait((job_id, img.copy(), save_preview_path))
        except queue.Full:
            with self._lock: self._jobs.pop(job_id, None)
            raise RuntimeError("인쇄 대기열이 가득 찼습니다")
        return dict(job)

    def get_job(self, job_id: str) -> Optional[dict]:
        with self._lock:
            j = self._jobs.get(job_id)
            return dict(j) if j else None

    def _update(self, job_id: str, status: str, message: str, **extra):
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id]["status"] = status
                self._jobs[job_id]["message"] = message
                self._jobs[job_id].update(extra)

    def _send_usb(self, chunks: list):
        with open(self.usb_dev, "wb") as fp:
            for ch in chunks:
                fp.write(ch)
                fp.flush()
                time.sleep(CHUNK_GAP_S["usb"])

    def _send_bt(self, chunks: list):
        import serial
        # rfcomm 장치는 보율을 무시하지만 pyserial이 값을 요구한다
        with serial.Serial(self.bt_dev, 115200, timeout=2.0, write_timeout=5.0) as ser:
            for ch in chunks:
                ser.write(ch)
                ser.flush()
                time.sleep(CHUNK_GAP_S["bt"])

    def _save_spool(self, job_id: str, bw: Image.Image) -> Path:
        self.spool_dir.mkdir(parents=True, exist_ok=True)
        path = self.spool_dir / f"print_{time.strftime('%Y%m%d_%H%M%S')}_{job_id}.png"
        bw.save(path)
        return path

    def _send_ttl(self, chunks: list):
        import serial
        with serial.Serial(self.ttl_dev, self.ttl_baud, timeout=2.0, write_timeout=3.0) as ser:
            for ch in chunks:
                ser.write(ch)
                ser.flush()
                time.sleep(0.12)  # 9600 bps 버퍼 안정화

    def _run(self):
        while True:
            job_id, img, preview_path = self._q.get()
            try:
                self._update(job_id, "printing", "이미지 디더링 및 출력 중...")
                bw = prepare_thermal_bitmap(img, width=self.width_px)
                density = round(black_density_ratio(bw), 3)
                if preview_path is not None:
                    bw.save(preview_path)
                if self.active_backend == "file":
                    path = self._save_spool(job_id, bw)
                    self._update(job_id, "done", f"자동 인쇄 없음 — 저장된 이미지를 S1 휴대폰 앱으로 인쇄: {path.name}",
                                 black_density=density, spool_file=str(path))
                    continue
                chunks = encode_escpos_raster(bw, chunk_rows=CHUNK_ROWS.get(self.active_backend, 48))

                if self.active_backend == "usb":
                    self._send_usb(chunks)
                elif self.active_backend == "bt":
                    self._send_bt(chunks)
                elif self.active_backend == "ttl":
                    self._send_ttl(chunks)
                else:
                    time.sleep(0.35)  # mock 인쇄 시뮬레이션

                msg = "모의 출력 완료" if self.active_backend == "mock" else "데이터 전송 완료 — 실제 용지 확인"
                self._update(job_id, "done", msg, black_density=density)
            except Exception as e:
                self._update(job_id, "error", f"인쇄 오류: {e}")
            finally:
                self._q.task_done()
