from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(package='vacuum_cell', executable=name, output='screen')
        for name in ('gripper', 'controller', 'dashboard', 'feeder')])
