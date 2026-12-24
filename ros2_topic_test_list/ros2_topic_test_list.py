# SPDX-FileCopyrightText: 2026 Soya Yamamoto
# SPDX-License-Identifier: BSD-3-Clause

import os
import time

from ament_index_python.packages import get_package_share_directory
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rosidl_runtime_py.utilities import get_message
import yaml

GREEN, YELLOW, RED, RESET = '\033[32m', '\033[33m', '\033[31m', '\033[0m'
MARK = {'OK': f'{GREEN}✔ OK {RESET}',
        'LOW': f'{YELLOW}▲ LOW{RESET}',
        'NG': f'{RED}✘ NG {RESET}'}


# 期待値のok_ratio倍以上でOK、届いてはいるが足りなければLOW、0ならNG
def judge(hz, expected_hz, ok_ratio):
    if hz >= ok_ratio * expected_hz:
        return 'OK'
    return 'LOW' if hz > 0 else 'NG'


class TopicRateCheck(Node):
    def __init__(self):
        super().__init__('topic_rate_check')
        # 数値はok_ratio:=1のように整数で渡されても受け付ける
        num = ParameterDescriptor(dynamic_typing=True)
        sample = os.path.join(get_package_share_directory('ros2_topic_test_list'),
                              'config', 'topics.yaml')
        self.declare_parameter('config', sample)  # topicを書いたYAML。省略時は同梱のサンプル
        self.declare_parameter('ok_ratio', 0.9, num)  # 期待値の何倍以上でOKとするか
        self.declare_parameter('measure_sec', 4.0, num)  # 測定時間（s）
        self.declare_parameter('wait_sec', 5.0, num)  # topicが見つかるまで待つ時間（s）

        # YAMLからtopic名と期待する周期を読む
        with open(self.get_parameter('config').value) as f:
            data = yaml.safe_load(f)
        self.topic = data['topic']
        self.expected_hz = float(data['expected_hz'])
        self.count = 0  # message受信数

    # message受信時にcountup
    def _count(self, _msg):
        self.count += 1

    # 指定時間spinonceを繰り返す
    def _spin_for(self, sec):
        end = time.monotonic() + sec
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.05)

    # topicの型名を取得する。見つからなければNoneを返す
    def _find_type(self):
        # publisherが見つかるまでwait_sec秒待ち、調べたいtopicが見つかれば型名を返す
        end = time.monotonic() + float(self.get_parameter('wait_sec').value)
        while time.monotonic() < end:
            for name, types in self.get_topic_names_and_types():
                if name == self.topic:
                    return types[0]
            rclpy.spin_once(self, timeout_sec=0.1)
        return None

    def run(self):
        type_name = self._find_type()
        # topicが見つからなければNGを出して終了
        if type_name is None:
            print(f' {MARK["NG"]}  {self.topic}: topic not found', flush=True)
            return 'NG'

        # raw=Trueでbyteのまま渡す（点群など重い型でも軽い）
        self.create_subscription(get_message(type_name), self.topic, self._count,
                                 qos_profile_sensor_data, raw=True)

        measure = float(self.get_parameter('measure_sec').value)
        self._spin_for(1.0)  # discovery待ち。この間の受信は数えない
        self.count = 0
        self._spin_for(measure)
        hz = self.count / measure

        verdict = judge(hz, self.expected_hz, float(self.get_parameter('ok_ratio').value))
        print(f' {MARK[verdict]}  {self.topic} [{type_name}]: '
              f'{hz:.1f} Hz (expected {self.expected_hz:.1f})', flush=True)
        return verdict


def main():
    rclpy.init()
    node = TopicRateCheck()
    try:
        verdict = node.run()
    finally:
        node.destroy_node()
        rclpy.shutdown()
    return 0 if verdict == 'OK' else 1


if __name__ == '__main__':
    main()
