import argparse
import json
import socket


def listen_ros2_udp(host: str = "0.0.0.0", port: int = 8766, max_packets: int = 0) -> None:
    """Listens for Auren ROS 2 geometry_msgs/Twist UDP packets over Wi-Fi."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))
    print(f"Listening for Auren /auren/cmd_vel UDP packets on {host}:{port}...")

    count = 0
    while True:
        raw, addr = sock.recvfrom(4096)
        pkt = json.loads(raw.decode("utf-8"))
        twist = pkt.get("twist", {})
        lin_x = twist.get("linear", {}).get("x", 0.0)
        ang_z = twist.get("angular", {}).get("z", 0.0)
        estop = pkt.get("estop_engaged", True)
        print(f"[{addr[0]}] E-Stop={estop} | linear.x={lin_x} | angular.z={ang_z} | IMU={pkt.get('imu')}")
        count += 1
        if max_packets > 0 and count >= max_packets:
            break
    sock.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--count", type=int, default=0, help="Stop after N packets (0 = forever)")
    args = parser.parse_args()
    listen_ros2_udp(host=args.host, port=args.port, max_packets=args.count)
