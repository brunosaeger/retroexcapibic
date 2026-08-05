#!/usr/bin/env python3
"""
backhoe_demo.py
===============
Sequência automática de demonstração de escavação.
Executa uma série de movimentos pré-programados simulando uma operação real.

Uso:
    ros2 run backhoe_gazebo backhoe_demo.py
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64
from geometry_msgs.msg import Twist
import time


class BackhoeDemo(Node):
    def __init__(self):
        super().__init__("backhoe_demo")

        self.cmd_vel_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.pubs = {
            "boom":    self.create_publisher(Float64, "/backhoe/boom",    10),
            "dipper":  self.create_publisher(Float64, "/backhoe/dipper",  10),
            "bucket":  self.create_publisher(Float64, "/backhoe/bucket",  10),
            "swing":   self.create_publisher(Float64, "/backhoe/swing",   10),
            "l_boom":  self.create_publisher(Float64, "/loader/boom",     10),
            "l_bkt":   self.create_publisher(Float64, "/loader/bucket",   10),
            "stab_l":  self.create_publisher(Float64, "/stabilizer/left", 10),
            "stab_r":  self.create_publisher(Float64, "/stabilizer/right",10),
        }
        self.get_logger().info("Demo de escavação iniciada!")

    def pub(self, name, val):
        msg = Float64()
        msg.data = float(val)
        self.pubs[name].publish(msg)

    def move(self, linear=0.0, angular=0.0, duration=1.0):
        twist = Twist()
        twist.linear.x  = linear
        twist.angular.z = angular
        end = time.time() + duration
        while time.time() < end:
            self.cmd_vel_pub.publish(twist)
            time.sleep(0.05)
        # Para
        twist.linear.x  = 0.0
        twist.angular.z = 0.0
        self.cmd_vel_pub.publish(twist)

    def go_to(self, targets: dict, duration=2.0, steps=40):
        """Interpola joints para posição alvo."""
        start_vals = {}
        for k in targets:
            start_vals[k] = 0.0  # simplificado; em uso real leria /joint_states

        for i in range(steps + 1):
            t = i / steps
            for name, target in targets.items():
                val = start_vals[name] + t * (target - start_vals[name])
                self.pub(name, val)
            time.sleep(duration / steps)

    def run_demo(self):
        log = self.get_logger().info

        log("▶ Passo 1: Baixando estabilizadores...")
        self.pub("stab_l", 0.4)
        self.pub("stab_r", 0.4)
        time.sleep(2.0)

        log("▶ Passo 2: Posicionando braço traseiro (pronto para escavar)...")
        for i in range(40):
            t = i / 39
            self.pub("boom",   0.0 + t * 1.0)
            self.pub("dipper", 0.0 + t * (-1.8))
            self.pub("bucket", 0.0 + t * (-1.5))
            time.sleep(0.05)
        time.sleep(1.0)

        log("▶ Passo 3: Primeiro ciclo de escavação — cavando...")
        for i in range(30):
            t = i / 29
            self.pub("bucket", -1.5 + t * 1.8)   # curla a caçamba
            self.pub("dipper", -1.8 + t * 0.8)   # retrai dipper
            time.sleep(0.05)
        time.sleep(0.5)

        log("▶ Passo 4: Girando para descarregar...")
        for i in range(30):
            t = i / 29
            self.pub("swing", 0.0 + t * 1.2)
            self.pub("boom",  1.0 + t * 0.3)
            time.sleep(0.05)
        time.sleep(0.5)

        log("▶ Passo 5: Despejando carga...")
        for i in range(20):
            t = i / 19
            self.pub("bucket", 0.3 + t * 0.5)   # abre a caçamba
            time.sleep(0.05)
        time.sleep(1.0)

        log("▶ Passo 6: Voltando posição neutra...")
        for i in range(40):
            t = i / 39
            self.pub("swing",  1.2 - t * 1.2)
            self.pub("boom",   1.3 - t * 1.3)
            self.pub("dipper", -1.0 + t * 0.0)
            self.pub("bucket",  0.8 - t * 0.8)
            time.sleep(0.05)
        time.sleep(1.0)

        log("▶ Passo 7: Levantando loader frontal...")
        for i in range(30):
            t = i / 29
            self.pub("l_boom", 0.0 + t * 0.8)
            self.pub("l_bkt",  -0.5 + t * (-0.5))
            time.sleep(0.05)
        time.sleep(1.0)

        log("▶ Passo 8: Avançando com o loader...")
        self.move(linear=0.8, duration=2.0)
        time.sleep(0.5)

        log("▶ Passo 9: Abaixando loader para empurrar terra...")
        for i in range(30):
            t = i / 29
            self.pub("l_boom", 0.8 - t * 0.8)
            time.sleep(0.05)
        self.move(linear=0.6, duration=1.5)

        log("▶ Passo 10: Levantando carga no loader...")
        for i in range(30):
            t = i / 29
            self.pub("l_boom", 0.0 + t * 1.0)
            self.pub("l_bkt", -1.0 + t * (-0.3))
            time.sleep(0.05)
        time.sleep(1.0)

        log("▶ Passo 11: Recuando...")
        self.move(linear=-0.5, duration=2.5)

        log("▶ Passo 12: Girando 180°...")
        self.move(angular=0.8, duration=4.0)

        log("▶ Passo 13: Despejando loader...")
        for i in range(20):
            t = i / 19
            self.pub("l_bkt", -1.3 + t * 1.3)
            time.sleep(0.05)
        time.sleep(1.0)

        log("▶ Passo 14: Recolhendo estabilizadores...")
        for i in range(30):
            t = i / 29
            self.pub("stab_l", 0.4 - t * 0.4)
            self.pub("stab_r", 0.4 - t * 0.4)
            time.sleep(0.05)

        log("✅ Sequência de demonstração concluída!")


def main():
    rclpy.init()
    node = BackhoeDemo()

    try:
        # Aguarda o Gazebo inicializar
        time.sleep(3.0)
        node.run_demo()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
