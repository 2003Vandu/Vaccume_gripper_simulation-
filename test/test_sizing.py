from vacuum_cell.sizing import holding_force, required_force, select_gripper


def test_holding_force():
    # 40 mm cup at 60 kPa is about 75 N
    assert abs(holding_force(40, 1, 60000) - 75.4) < 0.1


def test_sideways_move_dominates_with_low_friction():
    assert required_force(1.0, 0.5) == (9.81 + 10.0) * 1.5


def test_plan_is_strong_enough():
    plan = select_gripper('steel', 5.0)
    assert plan.available_n >= plan.required_n


def test_impossible_part_is_refused():
    assert select_gripper('fabric', 12.0) is None
