#!/usr/bin/env python3
"""
safety_stop.py
===============
Árbitro de segurança: fica entre os comandos "crus" do operador
(/cmd_vel_raw, /excavator/swing_raw) e os tópicos que realmente movem a
máquina (/cmd_vel, /excavator/swing).

Lê os 3 LIDARs de segurança (lidar_front_left, lidar_rear_right, lidar_front).
Se qualquer um detectar um objeto dentro do raio de parada, bloqueia o
movimento: publica velocidade zero em /cmd_vel e mantém a última posição
conhecida em /excavator/swing, até a área ser liberada.

Uso:
    ros2 run backhoe_gazebo safety_stop.py
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist
from std_msgs.msg import Float64


SCAN_TOPICS = ["/lidar_front_left/scan", "/lidar_rear_right/scan", "/lidar_front/scan"]


class SafetyStop(Node):
    def __init__(self):
        super().__init__("safety_stop")

        self.declare_parameter("stop_radius", 2.5)
        self.declare_parameter("warn_radius", 5.0)
        self.stop_radius = self.get_parameter("stop_radius").value
        self.warn_radius = self.get_parameter("warn_radius").value

        self.min_ranges = {t: float("inf") for t in SCAN_TOPICS}
        self.blocked = False
        self.last_swing = 0.0

        for topic in SCAN_TOPICS:
            self.create_subscription(
                LaserScan, topic,
                lambda msg, t=topic: self.on_scan(t, msg),
                qos_profile_sensor_data,
            )

        self.cmd_vel_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.swing_pub = self.create_publisher(Float64, "/excavator/swing", 10)

        self.last_cmd_vel = Twist()
        self.create_subscription(Twist, "/cmd_vel_raw", self.on_cmd_vel_raw, 10)
        self.create_subscription(Float64, "/excavator/swing_raw", self.on_swing_raw, 10)

        self.create_timer(0.05, self.evaluate_and_publish)

        self.get_logger().info(
            f"safety_stop ativo — stop_radius={self.stop_radius} m, warn_radius={self.warn_radius} m"
        )

    def on_scan(self, topic, msg):
        valid = [r for r in msg.ranges if msg.range_min <= r <= msg.range_max]
        self.min_ranges[topic] = min(valid) if valid else float("inf")

    def on_cmd_vel_raw(self, msg):
        self.last_cmd_vel = msg

    def on_swing_raw(self, msg):
        self.last_swing = msg.data

    def evaluate_and_publish(self):
        closest = min(self.min_ranges.values())
        should_block = closest < self.stop_radius

        if should_block and not self.blocked:
            self.get_logger().warn(f"OBSTÁCULO a {closest:.2f} m — movimento bloqueado")
        elif not should_block and self.blocked:
            self.get_logger().info("Área livre — movimento liberado")
        elif not should_block and closest < self.warn_radius:
            self.get_logger().info(f"Aviso: objeto a {closest:.2f} m", throttle_duration_sec=1.0)

        self.blocked = should_block

        if self.blocked:
            self.cmd_vel_pub.publish(Twist())  # zero
            swing_msg = Float64()
            swing_msg.data = self.last_swing
            self.swing_pub.publish(swing_msg)  # segura posição atual
        else:
            self.cmd_vel_pub.publish(self.last_cmd_vel)
            swing_msg = Float64()
            swing_msg.data = self.last_swing
            self.swing_pub.publish(swing_msg)


def main():
    rclpy.init()
    node = SafetyStop()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
