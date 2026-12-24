#!/bin/bash
# SPDX-FileCopyrightText: 2026 Soya Yamamoto
# SPDX-License-Identifier: BSD-3-Clause

dir=~/ros2_ws
[ "$1" != "" ] && dir="$1"   # 引数があったらそこをros2_ws（srcがある場所）にする
cd $dir
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select ros2_topic_test_list
source install/setup.bash

# /testは10Hz、/scanは5Hzで出す。/noneは出さない
ros2 topic pub -r 10 /test std_msgs/msg/Int16 > /dev/null 2>&1 &
ros2 topic pub -r 5 /scan sensor_msgs/msg/LaserScan > /dev/null 2>&1 &

ros2 run ros2_topic_test_list ros2_topic_test_list --ros-args \
    -p config:=$dir/src/ROS2_topic_test_list/test/test_topics.yaml \
    -p measure_sec:=2.0 -p wait_sec:=3.0 > /tmp/ros2_topic_test_list.log
cat /tmp/ros2_topic_test_list.log   # ログを表示（失敗時の原因調査用）
kill $(jobs -p)                     # 裏で動かしたpublisherを止める

# /testはOK、/scanはLOW、/noneはNG、全体で1/3 OKになっていれば成功
grep 'OK.*/test' /tmp/ros2_topic_test_list.log &&
grep 'LOW.*/scan' /tmp/ros2_topic_test_list.log &&
grep 'NG.*/none' /tmp/ros2_topic_test_list.log &&
grep '1/3 OK' /tmp/ros2_topic_test_list.log
