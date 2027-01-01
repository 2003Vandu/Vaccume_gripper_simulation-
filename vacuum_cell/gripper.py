"""Simulated vacuum generator: service /vacuum on/off, topic /vacuum_pressure."""
import json

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Float32, String
from std_srvs.srv import SetBool

from .sizing import expected_vacuum


class Gripper(Node):
    def __init__(self):
        super().__init__('gripper')
        self.on = False
        self.pressure = 0.0
        self.target = 0.0
        self.create_subscription(String, 'part', self.on_part, 10)
        self.create_service(SetBool, 'vacuum', self.on_vacuum)
        self.pub = self.create_publisher(Float32, 'vacuum_pressure', 10)
        self.create_timer(0.05, self.tick)

    def on_part(self, msg):
        part = json.loads(msg.data)
        self.target = expected_vacuum(part['material'])
        if part['bad_seal']:
            self.target *= 0.2

    def on_vacuum(self, request, response):
        self.on = request.data
        response.success = True
        return response

    def tick(self):
        goal = self.target if self.on else 0.0
        self.pressure += (goal - self.pressure) * 0.3  # first-order build-up
        self.pub.publish(Float32(data=float(self.pressure)))


def main():
    rclpy.init()
    try:
        rclpy.spin(Gripper())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
