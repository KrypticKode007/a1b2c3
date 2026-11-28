import time
from core.runtime import AurenRuntime
from core.uart_bridge import find_serial_port

port = find_serial_port()
print(f"Detected UART port: {port or 'None (running frame verification mode)'}")

rt = AurenRuntime(enable_voice=False, enable_vision=False, use_live_sensors=True)
print("Streaming 10 cycles — tilt your phone > 35 degrees to test live hardware E-Stop!\n")

for i in range(10):
    res = rt.process_cycle({
        "text": "Hardware motor test",
        "speak": False,
        "control_error": [0.6, 0.6],
        "control_error_dot": [0.0, 0.0],
    })
    print(
        f"[{i+1}/10] Roll:{res['roll_deg']:>6.1f}° | Pitch:{res['pitch_deg']:>6.1f}° | "
        f"E-Stop:{str(res['estop_engaged']):<5} | Sent:{str(res['uart_transmitted']):<5} | "
        f"COBS:{res['uart_packet_hex']}"
    )
    time.sleep(0.5)
