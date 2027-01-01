FROM ros:jazzy-ros-base
WORKDIR /ws
COPY . src/vacuum_cell
RUN . /opt/ros/jazzy/setup.sh && colcon build
EXPOSE 8000
CMD ["bash", "-c", "source install/setup.bash && ros2 launch vacuum_cell cell.launch.py"]
