"""Cell state machine: IDLE -> GRIPPING -> MOVING -> IDLE, rejecting unsafe parts."""
import json
from dataclasses import asdict

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Float32, String
from std_srvs.srv import SetBool

from .sizing import select_gripper

GRIP_TIMEOUT = 1.5
MOVE_TIME = 2.0


class Controller(Node):
    def __init__(self):
        super().__init__('controller')
        self.state, self.part, self.plan = 'IDLE', None, None
        self.pressure, self.since = 0.0, 0.0
        self.stats = {'placed': 0, 'rejected': 0}
        self.create_subscription(String, 'part', self.on_part, 10)
        self.create_subscription(Float32, 'vacuum_pressure', self.on_pressure, 10)
        self.vacuum = self.create_client(SetBool, 'vacuum')
        self.pub = self.create_publisher(String, 'cell_status', 10)
        self.create_timer(0.1, self.tick)

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def on_pressure(self, msg):
        self.pressure = msg.data

    def on_part(self, msg):
        if self.state != 'IDLE':
            return
        self.part = json.loads(msg.data)
        self.plan = select_gripper(self.part['material'], self.part['mass'])
        if self.plan is None:
            self.finish('rejected', 'no cup set can hold it safely')
            return
        self.set_vacuum(True)
        self.enter('GRIPPING')

    def set_vacuum(self, on):
        self.vacuum.call_async(SetBool.Request(data=on))

    def enter(self, state):
        self.state, self.since = state, self.now()

    def tick(self):
        elapsed = self.now() - self.since
        if self.state == 'GRIPPING':
            # never lift until the measured vacuum is high enough
            if self.pressure >= self.plan.min_vacuum_pa * 1.02:
                self.enter('MOVING')
            elif elapsed > GRIP_TIMEOUT:
                self.finish('rejected', 'vacuum too low (seal or leak fault)')
        elif self.state == 'MOVING':
            if self.pressure < self.plan.min_vacuum_pa:
                self.finish('rejected', 'vacuum lost while moving')
            elif elapsed > MOVE_TIME:
                self.finish('placed', 'ok')
        self.publish()

    def finish(self, result, reason):
        self.set_vacuum(False)
        self.stats[result] += 1
        self.get_logger().info(
            f"part {self.part['id']} {self.part['material']} "
            f"{self.part['mass']} kg: {result.upper()} ({reason})")
        self.state = 'IDLE'
        self.publish(f'{result}: {reason}')

    def publish(self, event=''):
        status = {'state': self.state, 'part': self.part, 'event': event,
                  'plan': asdict(self.plan) if self.plan else None,
                  'vacuum_kpa': round(self.pressure / 1000, 1), **self.stats}
        self.pub.publish(String(data=json.dumps(status)))


def main():
    rclpy.init()
    try:
        rclpy.spin(Controller())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
