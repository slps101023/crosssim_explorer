#!/usr/bin/env bash
set -eo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
output_dir="$project_root/generated/mujoco"
scene_source="$project_root/src/simulation_bringup/config/mujoco/mujoco_scene.xml"
inputs_source="$project_root/src/simulation_bringup/config/mujoco/mujoco_inputs.xml.xacro"
camera_source="$project_root/src/simulation_bringup/config/mujoco/d435i.xml"
robot_xacro="$project_root/src/robot_description/urdf/robot.urdf.xacro"

: "${ROBOT_SIMULATOR:?Set ROBOT_SIMULATOR=mujoco}"
: "${ROBOT_LEFT_ARM:?Set ROBOT_LEFT_ARM=none or so101}"
: "${ROBOT_RIGHT_ARM:?Set ROBOT_RIGHT_ARM=none or so101}"
: "${ROBOT_CAMERA:?Set ROBOT_CAMERA=none or d435i}"
if [[ "$ROBOT_SIMULATOR" != mujoco ]]; then
  echo 'ROBOT_SIMULATOR must be mujoco' >&2
  exit 1
fi
if [[ ! -f "$project_root/install/setup.bash" ]]; then
  echo "Build the ROS packages before generating: colcon build --packages-select robot_description robot_control simulation_bringup" >&2
  exit 1
fi

source /opt/ros/lyrical/setup.bash
source "$project_root/install/setup.bash"
set -u
conda_env_prefix="$(conda info --base)/envs/crosssim_mujoco"
if [[ ! -x "$conda_env_prefix/bin/python" ]]; then
  echo "Missing conda environment: $conda_env_prefix" >&2
  exit 1
fi
mkdir -p "$output_dir"
xacro "$robot_xacro" control_backend:=mujoco "mujoco_scene_file:=$output_dir/scene.xml" -o "$output_dir/xlerobot.urdf"
xacro "$inputs_source" -o "$output_dir/mujoco_inputs.xml"
PYTHONPATH="$conda_env_prefix/lib/python3.14/site-packages:$PYTHONPATH" \
PATH="$conda_env_prefix/bin:$PATH" \
/usr/bin/python3 /opt/ros/lyrical/lib/mujoco_ros2_control/make_mjcf_from_robot_description.py \
  --save_only --add_free_joint --use_collision_tags \
  --urdf "$output_dir/xlerobot.urdf" \
  --mujoco_inputs "$output_dir/mujoco_inputs.xml" \
  --scene "$scene_source" \
  --output "$output_dir"
cp "$output_dir/mujoco_description_formatted.xml" "$output_dir/xlerobot.xml"
if [[ "$ROBOT_CAMERA" == d435i ]]; then
  cp "$camera_source" "$output_dir/d435i.xml"
  /usr/bin/python3 - "$output_dir/xlerobot.xml" <<'PY_MOUNT'
import sys
from xml.etree import ElementTree as ET

model_path = sys.argv[1]
tree = ET.parse(model_path)
root = tree.getroot()
mounts = root.findall(".//body[@name='head_tilt_link']")
if len(mounts) != 1:
    raise RuntimeError('Expected exactly one head_tilt_link body in generated MJCF')
if root.findall(".//camera[@name='head_d435i_color']"):
    raise RuntimeError('D435i color camera is already defined in generated MJCF')
ET.SubElement(mounts[0], 'include', {'file': 'd435i.xml'})
tree.write(model_path, encoding='unicode')
PY_MOUNT
else
  rm -f "$output_dir/d435i.xml"
fi
cp "$scene_source" "$output_dir/scene.xml"
{
  printf 'ROBOT_SIMULATOR=%s\n' "$ROBOT_SIMULATOR"
  printf 'ROBOT_LEFT_ARM=%s\n' "$ROBOT_LEFT_ARM"
  printf 'ROBOT_RIGHT_ARM=%s\n' "$ROBOT_RIGHT_ARM"
  printf 'ROBOT_CAMERA=%s\n' "$ROBOT_CAMERA"
} > "$output_dir/robot_config.txt"
"$conda_env_prefix/bin/python" -c 'import mujoco, sys; model = mujoco.MjModel.from_xml_path(sys.argv[1]); print(f"MuJoCo model loaded: {model.njnt} joints, {model.nu} actuators, {model.ncam} cameras")' "$output_dir/scene.xml"
