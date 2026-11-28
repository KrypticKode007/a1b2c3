from core.uart_bridge import build_motor_packet, cobs_encode


def test_cobs_encode_eliminates_zero_bytes():
    raw = b"\x00\x11\x00\x22\x00"
    encoded = cobs_encode(raw)
    assert encoded.endswith(b"\x00")
    assert b"\x00" not in encoded[:-1]


def test_build_motor_packet_zeroes_on_estop():
    active_pkt = build_motor_packet([0.8, -0.8], estop_engaged=False)
    estop_pkt = build_motor_packet([0.8, -0.8], estop_engaged=True)
    assert active_pkt != estop_pkt
    assert estop_pkt.endswith(b"\x00")
