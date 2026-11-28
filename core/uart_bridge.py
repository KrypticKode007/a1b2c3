import glob
import json
import os
import shutil
import struct
import subprocess
from typing import List, Optional


def cobs_encode(data: bytes) -> bytes:
    """Consistent Overhead Byte Stuffing (COBS) for 921600 bps UART framing."""
    out = bytearray(1)
    code_idx = 0
    code = 1
    for byte in data:
        if byte == 0:
            out[code_idx] = code
            code_idx = len(out)
            out.append(0)
            code = 1
        else:
            out.append(byte)
            code += 1
            if code == 0xFF:
                out[code_idx] = code
                code_idx = len(out)
                out.append(0)
                code = 1
    out[code_idx] = code
    out.append(0x00)
    return bytes(out)


def build_motor_packet(actuator_cmd: List[float], estop_engaged: bool) -> bytes:
    """Packs up to 4 float32 motor channels + E-Stop flag into a COBS UART frame."""
    safe_cmds = [0.0, 0.0, 0.0, 0.0] if estop_engaged else (actuator_cmd + [0.0, 0.0, 0.0, 0.0])[:4]
    header = b"AU" + (b"\x01" if estop_engaged else b"\x00")
    payload = header + struct.pack("<4f", *safe_cmds)
    return cobs_encode(payload)


def find_termux_usb_device() -> Optional[str]:
    """Queries Android Termux:API (`termux-usb -l`) for unrooted USB-OTG devices."""
    if shutil.which("termux-usb") is None:
        return None
    try:
        proc = subprocess.run(["termux-usb", "-l"], capture_output=True, text=True, timeout=1.5, check=False)
        devices = json.loads(proc.stdout or "[]")
        if isinstance(devices, list) and devices:
            return str(next(iter(devices)))
    except Exception:
        pass
    return None


def find_serial_port() -> Optional[str]:
    """Detects standard serial ports (/dev/ttyUSB*, /dev/ttyACM*, /dev/rfcomm*) or Termux USB-OTG."""
    for pattern in ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/rfcomm*"):
        matches = sorted(glob.glob(pattern))
        if matches:
            return next(iter(matches))
    return find_termux_usb_device()


def send_via_termux_usb_fd(device_path: str, packet: bytes) -> bool:
    """Writes raw COBS packet bytes through a `termux-usb -e` file descriptor."""
    if shutil.which("termux-usb") is None:
        return False
    hex_payload = packet.hex()
    helper = (
        "import os, sys; "
        "fd = int(sys.argv); "
        f"os.write(fd, bytes.fromhex('{hex_payload}'))"
    )
    try:
        proc = subprocess.run(
            ["termux-usb", "-e", f"python3 -c \"{helper}\"", device_path],
            capture_output=True,
            text=True,
            timeout=2.0,
            check=False,
        )
        return proc.returncode == 0
    except Exception:
        return False


def send_uart_frame(packet: bytes, port: Optional[str] = None, baudrate: int = 921600) -> bool:
    """Transmits a COBS packet over standard UART or unrooted Android `termux-usb` FD."""
    target = port or find_serial_port()
    if not target:
        return False
    if target.startswith("/dev/bus/usb/"):
        return send_via_termux_usb_fd(target, packet)
    try:
        import serial  # type: ignore
        with serial.Serial(target, baudrate=baudrate, timeout=0.05) as ser:
            ser.write(packet)
        return True
    except Exception:
        return False
