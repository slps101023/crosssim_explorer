from setuptools import find_packages, setup

package_name = 'simulation_bringup'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/gazebo.launch.py', 'launch/mujoco.launch.py']),
        ('share/' + package_name + '/config/mujoco', ['config/mujoco/mujoco_scene.xml', 'config/mujoco/mujoco_inputs.xml.xacro', 'config/mujoco/d435i.xml']),
    ],
    package_data={'': ['py.typed']},
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='lihsun',
    maintainer_email='slps101023@gmail.com',
    description='Gazebo and MuJoCo simulation bringup for CrossSim Explorer.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'd435i_bridge = simulation_bringup.d435i_bridge:main',
        ],
    },
)
