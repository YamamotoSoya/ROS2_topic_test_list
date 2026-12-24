from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'ros2_topic_test_list'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Soya Yamamoto',
    maintainer_email='arukahole137@gmail.com',
    description=('Check that ROS 2 topics listed in a YAML file '
                 'are published at their expected rates'),
    license='BSD-3-Clause',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'ros2_topic_test_list = ros2_topic_test_list.ros2_topic_test_list:main'
        ],
    },
)
