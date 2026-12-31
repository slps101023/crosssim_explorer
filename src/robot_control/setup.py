from setuptools import setup

package_name = 'robot_control'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', [
            'config/controllers.yaml',
            'config/mujoco_camera.yaml',
            'config/d435i_calibration.yaml',
        ]),
        ('share/' + package_name + '/launch', ['launch/mock_control.launch.py']),
        ('share/' + package_name + '/rviz', ['rviz/xlerobot.rviz']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='lihsun',
    maintainer_email='slps101023@gmail.com',
    description='Robot control for CrossSim Explorer.',
    license='Apache-2.0',
)
