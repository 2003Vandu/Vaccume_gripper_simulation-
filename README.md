# Smart Vacuum Gripping Cell (ROS 2 Jazzy)

A simulated pick-and-place cell. For each part it chooses the suction cups,
switches the vacuum on, and lifts only when the measured vacuum is high enough.

## simulation demo
## simulation demo
[Watch simulation recording (screen-capture (2).mp4)](https://github.com/2003Vandu/Vaccume_gripper_simulation-/blob/main/screen-capture%20(2).mp4)

## Run (only Docker needed)
    docker build -t vacuum-cell .
    docker run --rm -p 8000:8000 vacuum-cell 
Open http://localhost:8000. Stop with Ctrl+C.

## Design
| Node | Role | Interface |
|---|---|---|
| feeder | simulated camera/conveyor | publishes `/part` |
| gripper | simulated vacuum generator | service `/vacuum`, publishes `/vacuum_pressure` |
| controller | gripper selection and state machine | publishes `/cell_status` |
| dashboard | web view on port 8000 | subscribes `/cell_status` |

Force: F = m * max(g + a, g + a/mu) * S, with S = 1.5 and a = 5 m/s^2.

## Limits
The physics, material values and faults are simulated and illustrative, not
Schmalz product data. There is no robot arm model and no real hardware.

## Next steps
Custom message types, an action server for gripping, MoveIt 2 with a robot arm,
camera-based material detection, predictive maintenance from vacuum curves.
