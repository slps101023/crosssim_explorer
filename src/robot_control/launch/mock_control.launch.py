import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    description_share = get_package_share_directory('robot_description')
    control_share = get_package_share_directory('robot_control')
    robot_xacro = os.path.join(description_share, 'urdf', 'robot.urdf.xacro')
    controllers_yaml = os.path.join(control_share, 'config', 'controllers.yaml')
    rviz_config = os.path.join(control_share, 'rviz', 'xlerobot.rviz')

    use_sim_time = LaunchConfiguration('use_sim_time')
    use_rviz = LaunchConfiguration('use_rviz')
    robot_description = Command(['xacro ', robot_xacro, ' control_backend:=mock'])

    controller_manager = Node(
        package='controller_manager',
        executable='ros2_control_node',
        name='controller_manager',
        output='screen',
        parameters=[
            controllers_yaml,
            {'robot_description': robot_description, 'use_sim_time': use_sim_time},
        ],
    )
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[
            {'robot_description': robot_description, 'use_sim_time': use_sim_time},
        ],
    )

    def spawner(name, remappings=None):
        arguments = [
            name, '--controller-manager', '/controller_manager',
            '--param-file', controllers_yaml,
        ]
        for source, target in remappings or []:
            arguments.extend([
                '--controller-ros-args', f'--remap {source}:={target}',
            ])
        return Node(
            package='controller_manager',
            executable='spawner',
            arguments=arguments,
            output='screen',
        )

    actions = [
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('use_rviz', default_value='true'),
        controller_manager,
        robot_state_publisher,
        spawner('joint_state_broadcaster'),
        spawner('diff_drive_controller', [
            ('/diff_drive_controller/cmd_vel', '/cmd_vel'),
            ('/diff_drive_controller/odom', '/odom'),
        ]),
        spawner('head_position_controller'),
    ]
    if os.environ.get('ROBOT_CAMERA') == 'd435i':
        actions.append(spawner('camera_imu_broadcaster', [
            ('/camera_imu_broadcaster/imu', '/camera/imu'),
        ]))
    actions.append(Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config],
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(use_rviz),
    ))
    return LaunchDescription(actions)
