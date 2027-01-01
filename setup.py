from setuptools import setup

name = 'vacuum_cell'
setup(
    name=name, version='0.1.0', packages=[name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + name]),
        ('share/' + name, ['package.xml']),
        ('share/' + name + '/launch', ['launch/cell.launch.py'])],
    install_requires=['setuptools'],
    entry_points={'console_scripts': [
        f'{n} = {name}.{n}:main' for n in ('feeder', 'gripper', 'controller', 'dashboard')]},
)
