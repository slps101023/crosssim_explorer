import os
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction, Shutdown
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def launch_setup(context, *args, **kwargs):
    if os.environ.get('ROBOT_SIMULATOR') != 'mujoco':
        raise RuntimeError('Set ROBOT_SIMULATOR=mujoco before launching MuJoCo.')

    scene_file = Path(LaunchConfiguration('scene_file').perform(context)).resolve()
    if not scene_file.is_file() or not (scene_file.parent / 'xlerobot.xml').is_file():
        raise RuntimeError(f'Generate the MuJoCo scene and robot first: {scene_file}')

    config_file = scene_file.parent / 'robot_config.txt'
    expected = {
        name: os.environ.get(name)
        for name in ('ROBOT_SIMULATOR', 'ROBOT_LEFT_ARM', 'ROBOT_RIGHT_ARM', 'ROBOT_CAMERA')
    }
    if not config_file.is_file():
        raise RuntimeError(f'Missing generated configuration: {config_file}')
    actual = dict(line.strip().split('=', 1) for line in config_file.read_text().splitlines())
    if actual != expected:
        raise RuntimeError(f'Generated model configuration {actual} differs from current environment {expected}')

    description_share = get_package_share_directory('robot_description')
    control_share = get_package_share_directory('robot_control')
    robot_xacro = os.path.join(description_share, 'urdf', 'robot.urdf.xacro')
    controllers_yaml = os.path.join(control_share, 'config', 'controllers.yaml')
    camera_yaml = os.path.join(control_share, 'config', 'mujoco_camera.yaml')
    calibration_yaml = os.path.join(control_share, 'config', 'd435i_calibration.yaml')
    robot_description = ParameterValue(
        Command(['xacro ', robot_xacro, ' control_backend:=mujoco mujoco_scene_file:=', str(scene_file)]),
        value_type=str,
    )

    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
    )
    control_parameters = [
        {'use_sim_time': True, 'headless': ParameterValue(LaunchConfiguration('headless'), value_type=bool)},
        controllers_yaml,
    ]
    if expected['ROBOT_CAMERA'] == 'd435i':
        control_parameters.append(camera_yaml)
    control_node = Node(
        package='mujoco_ros2_control',
        executable='ros2_control_node',
        output='screen',
        emulate_tty=True,
        parameters=control_parameters,
        on_exit=Shutdown(),
    )

    def spawner(name, remappings=None):
        arguments = [name, '--controller-manager', '/controller_manager', '--controller-manager-timeout', '120', '--param-file', controllers_yaml]
        for source, target in remappings or []:
            arguments.extend(['--controller-ros-args', f'--remap {source}:={target}'])
        return Node(package='controller_manager', executable='spawner', arguments=arguments, output='screen')

    actions = [
        state_publisher,
        control_node,
        spawner('joint_state_broadcaster'),
        spawner('diff_drive_controller', [
            ('/diff_drive_controller/cmd_vel', '/cmd_vel'),
            ('/diff_drive_controller/odom', '/odom'),
        ]),
        spawner('head_position_controller'),
    ]
    if expected['ROBOT_CAMERA'] == 'd435i':
        actions.extend([
            spawner('camera_imu_broadcaster', [
                ('/camera_imu_broadcaster/imu', '/camera/_sim/imu'),
            ]),
            Node(
                package='simulation_bringup',
                executable='d435i_bridge',
                output='screen',
                parameters=[camera_yaml, calibration_yaml, {'use_sim_time': True}],
            ),
        ])
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'scene_file',
            default_value=os.path.abspath('generated/mujoco/scene.xml'),
            description='Path to the generated MuJoCo scene.xml.',
        ),
        DeclareLaunchArgument('headless', default_value='true', description='Run MuJoCo without a window.'),
        OpaqueFunction(function=launch_setup),
    ])
