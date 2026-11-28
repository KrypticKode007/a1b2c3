import glob
import struct
from typing import List, Optional


def cobs_encode(data: bytes) -> bytes:
    """Consistent Overhead Byte Stuffing (COBS) for 921600 bps UART framing."""
    out = bytearray([0])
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


def find_serial_port() -> Optional[str]:
    """Detects attached USB-OTG (/dev/ttyUSB*, /dev/ttyACM*) or Bluetooth (/dev/rfcomm*) ports."""
    for pattern in ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/rfcomm*"):
        matches = sorted(glob.glob(pattern))
        if matches:
            return matches[0]
    return None


def send_uart_frame(packet: bytes, port: Optional[str] = None, baudrate: int = 921600) -> bool:
    """Transmits a COBS packet over hardware UART if connected; returns False safely otherwise."""
    target = port or find_serial_port()
    if not target:
        return False
    try:
        import serial  # type: ignore
        with serial.Serial(target, baudrate=baudrate, timeout=0.05) as ser:
            ser.write(packet)
        return True
    except Exception:
        return False
