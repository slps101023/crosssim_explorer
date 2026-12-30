import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    if os.environ.get('ROBOT_SIMULATOR') != 'gazebo':
        raise RuntimeError('Set ROBOT_SIMULATOR=gazebo before launching Gazebo.')

    description_share = get_package_share_directory('robot_description')
    control_share = get_package_share_directory('robot_control')
    gazebo_share = get_package_share_directory('ros_gz_sim')
    robot_xacro = os.path.join(description_share, 'urdf', 'robot.urdf.xacro')
    controllers_yaml = os.path.join(control_share, 'config', 'controllers.yaml')
    robot_description = Command([
        'xacro ', robot_xacro,
        ' control_backend:=gazebo gazebo_controllers_file:=', controllers_yaml,
    ])

    gz_args = LaunchConfiguration('gz_args')
    spawn_z = LaunchConfiguration('spawn_z')

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_share, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': gz_args}.items(),
    )
    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='clock_bridge',
        output='screen',
        parameters=[{
            'bridge_names': ['clock'],
            'bridges.clock.ros_topic_name': '/clock',
            'bridges.clock.gz_topic_name': '/world/empty/clock',
            'bridges.clock.ros_type_name': 'rosgraph_msgs/msg/Clock',
            'bridges.clock.gz_type_name': 'gz.msgs.Clock',
            'bridges.clock.direction': 'GZ_TO_ROS',
            'bridges.clock.qos_profile': 'CLOCK',
        }],
    )
    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
    )
    spawn_robot = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_share, 'launch', 'gz_spawn_model.launch.py')
        ),
        launch_arguments={
            'world': 'empty',
            'topic': '/robot_description',
            'entity_name': 'xlerobot',
            'z': spawn_z,
        }.items(),
    )

    def spawner(name, remappings=None):
        arguments = [
            name,
            '--controller-manager', '/controller_manager',
            '--controller-manager-timeout', '120',
            '--switch-timeout', '120',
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

    return LaunchDescription([
        DeclareLaunchArgument(
            'gz_args', default_value='-r empty.sdf',
            description='Gazebo arguments; use -s -r empty.sdf for server only.',
        ),
        DeclareLaunchArgument(
            'spawn_z', default_value='0.4',
            description='Robot spawn height in metres.',
        ),
        gazebo,
        clock_bridge,
        state_publisher,
        spawn_robot,
        spawner('joint_state_broadcaster'),
        spawner('diff_drive_controller', [
            ('/diff_drive_controller/cmd_vel', '/cmd_vel'),
            ('/diff_drive_controller/odom', '/odom'),
        ]),
        spawner('head_position_controller'),
    ])
