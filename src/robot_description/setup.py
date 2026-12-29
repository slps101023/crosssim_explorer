import os

from setuptools import setup

package_name = 'robot_description'


def package_share_files(directory):
    data_files = []
    for root, _, filenames in os.walk(directory):
        if filenames:
            sources = [os.path.join(root, name) for name in sorted(filenames)]
            destination = os.path.join('share', package_name, root)
            data_files.append((destination, sources))
    return data_files


setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ] + package_share_files('urdf') + package_share_files('meshes'),
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='lihsun',
    maintainer_email='slps101023@gmail.com',
    description='Robot description and RViz display for CrossSim Explorer.',
    license='TODO',
)
