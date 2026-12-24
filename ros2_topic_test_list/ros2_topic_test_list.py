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

        # YAMLからtopic名と期待する周期の一覧を読む
        # [{'topic': '/test', 'expected_hz': 10}, {'topic': '/scan', 'expected_hz': 20}]
        with open(self.get_parameter('config').value) as f:
            data = yaml.safe_load(f)
        self.topics = data['topics']
        self.counts = {t['topic']: 0 for t in self.topics}  # topicごとのmessage受信数

    # message受信時にそのtopicをcountup
    def _count(self, topic):
        self.counts[topic] += 1

    # 指定時間spinonceを繰り返す
    def _spin_for(self, sec):
        end = time.monotonic() + sec
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.05)

    # 全topicの型名を {topic名: 型名} で返す。見つからなかったtopicは入らない
    def _find_types(self):
        # 全部見つかるかwait_sec秒経つまで、グラフから型名を探す
        found = {}
        end = time.monotonic() + float(self.get_parameter('wait_sec').value)
        while time.monotonic() < end:
            for name, types in self.get_topic_names_and_types():
                if name in self.counts:
                    found[name] = types[0]
            if len(found) == len(self.counts):
                break
            rclpy.spin_once(self, timeout_sec=0.1)
        return found

    def run(self):
        types = self._find_types()

        # 見つかったtopicだけ購読する
        # raw=Trueでbyteのまま渡す（点群など重い型でも軽い）
        # lambdaの既定引数t=topicで、そのtopic名を覚えさせる
        for topic, type_name in types.items():
            self.create_subscription(get_message(type_name), topic,
                                     lambda _msg, t=topic: self._count(t),
                                     qos_profile_sensor_data, raw=True)

        measure = float(self.get_parameter('measure_sec').value)
        self._spin_for(1.0)  # discovery待ち。この間の受信は数えない
        self.counts = {topic: 0 for topic in self.counts}
        self._spin_for(measure)

        # YAMLに書いた順に1行ずつ結果を出す
        ok_ratio = float(self.get_parameter('ok_ratio').value)
        verdicts = []
        for t in self.topics:
            topic, expected_hz = t['topic'], float(t['expected_hz'])
            # topicが見つからなければNG
            if topic not in types:
                print(f' {MARK["NG"]}  {topic}: topic not found', flush=True)
                verdicts.append('NG')
                continue
            hz = self.counts[topic] / measure
            verdict = judge(hz, expected_hz, ok_ratio)
            print(f' {MARK[verdict]}  {topic} [{types[topic]}]: '
                  f'{hz:.1f} Hz (expected {expected_hz:.1f})', flush=True)
            verdicts.append(verdict)

        # 何個中何個OKだったかを出す。全部OKなら緑、そうでなければ赤
        n_ok = verdicts.count('OK')
        color = GREEN if n_ok == len(verdicts) else RED
        print(f'{color} {n_ok}/{len(verdicts)} OK{RESET}', flush=True)
        return verdicts


def main():
    rclpy.init()
    node = TopicRateCheck()
    try:
        verdicts = node.run()
    finally:
        node.destroy_node()
        rclpy.shutdown()
    # 全部OKのときだけ0
    return 0 if all(v == 'OK' for v in verdicts) else 1


if __name__ == '__main__':
    main()
