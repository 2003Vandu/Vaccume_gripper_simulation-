"""Simulated camera/conveyor: publishes one part at a time on /part."""
import json
import random

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

from .sizing import MATERIALS


class Feeder(Node):
    def __init__(self):
        super().__init__('feeder')
        self.declare_parameter('period', 5.0)
        self.pub = self.create_publisher(String, 'part', 10)
        self.count = 0
        self.create_timer(self.get_parameter('period').value, self.tick)

    def tick(self):
        self.count += 1
        part = {'id': self.count,
                'material': random.choice(list(MATERIALS)),
                'mass': round(random.uniform(0.2, 12.0), 1),
                # now and then a damaged seal, which the controller must catch
                'bad_seal': random.random() < 0.15}
        self.pub.publish(String(data=json.dumps(part)))


def main():
    rclpy.init()
    try:
        rclpy.spin(Feeder())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
