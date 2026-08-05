#!/usr/bin/env python3
"""
Controle por teclado — Escavadeira com meshes reais

  W/S     → frente / ré
  A/D     → girar esquerda / direita
  I/K     → boom (Lanca1): sobe / desce
  J/L     → dipper (Lanca2): estende / retrai
  U/O     → concha (bucket): fecha / abre
  N/M     → swing (cabine): gira esq / dir
  ESPAÇO  → parar movimento
  Q       → sair
"""
import sys, threading, termios, tty
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Float64

# Publica em tópicos "_raw": o nó safety_stop.py arbitra e repassa para
# /cmd_vel e /excavator/swing de fato, bloqueando se houver obstáculo perto.
JOINTS = {
    "swing":  {"topic": "/excavator/swing_raw",  "val": 0.0,  "min": -2.618, "max": 2.618, "step": 0.06},
    "boom":   {"topic": "/excavator/boom",   "val": 0.0,  "min": -0.3,   "max": 1.3,   "step": 0.04},
    "dipper": {"topic": "/excavator/dipper", "val": -0.8, "min": -2.2,   "max": 0.3,   "step": 0.05},
    "bucket": {"topic": "/excavator/bucket", "val": 0.0,  "min": -2.0,   "max": 0.8,   "step": 0.06},
}

class ExcavatorKeyControl(Node):
    def __init__(self):
        super().__init__("excavator_keyboard_control")
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel_raw", 10)
        self.pubs = {k: self.create_publisher(Float64, v["topic"], 10) for k, v in JOINTS.items()}
        self.linear = 0.0
        self.angular = 0.0
        self.create_timer(0.05, self.publish_all)
        print("""
╔═══════════════════════════════════════════╗
║   ESCAVADEIRA (meshes reais) — Teclado    ║
╠═══════════════════════════════════════════╣
║  W/S   → Frente / Ré                     ║
║  A/D   → Girar esq / dir                 ║
║  I/K   → Boom (Lanca1): sobe / desce     ║
║  J/L   → Dipper (Lanca2): ext / ret      ║
║  U/O   → Concha: fecha / abre            ║
║  N/M   → Swing (cabine): esq / dir       ║
║  SPC   → Para                            ║
║  Q     → Sair                            ║
╚═══════════════════════════════════════════╝
""")

    def clamp(self, name, val):
        return max(JOINTS[name]["min"], min(JOINTS[name]["max"], val))

    def move(self, name, d):
        JOINTS[name]["val"] = self.clamp(name, JOINTS[name]["val"] + d * JOINTS[name]["step"])

    def key(self, k):
        if   k == "w": self.linear  =  2.0
        elif k == "s": self.linear  = -2.0
        elif k == "a": self.angular =  0.6
        elif k == "d": self.angular = -0.6
        elif k == " ": self.linear = 0.0; self.angular = 0.0
        elif k == "i": self.move("boom",   +1)
        elif k == "k": self.move("boom",   -1)
        elif k == "l": self.move("dipper", -1)
        elif k == "j": self.move("dipper", +1)
        elif k == "u": self.move("bucket", -1)
        elif k == "o": self.move("bucket", +1)
        elif k == "n": self.move("swing",  +1)
        elif k == "m": self.move("swing",  -1)
        print(f"\r sw={JOINTS['swing']['val']:+.2f} "
              f"bm={JOINTS['boom']['val']:+.2f} "
              f"dp={JOINTS['dipper']['val']:+.2f} "
              f"bk={JOINTS['bucket']['val']:+.2f} "
              f"v=({self.linear:.1f},{self.angular:.1f})  ",
              end="", flush=True)

    def publish_all(self):
        t = Twist()
        t.linear.x = self.linear
        t.angular.z = self.angular
        self.cmd_pub.publish(t)
        self.linear  *= 0.88
        self.angular *= 0.88
        for name, pub in self.pubs.items():
            msg = Float64(); msg.data = JOINTS[name]["val"]; pub.publish(msg)

def get_key():
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

def main():
    rclpy.init()
    node = ExcavatorKeyControl()
    threading.Thread(target=rclpy.spin, args=(node,), daemon=True).start()
    try:
        while rclpy.ok():
            k = get_key().lower()
            if k == "q": break
            node.key(k)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()
    print("\nEncerrando.")

if __name__ == "__main__":
    main()
