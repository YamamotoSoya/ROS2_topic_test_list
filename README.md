# ROS2_topic_test_list

[![test](https://github.com/YamamotoSoya/ROS2_topic_test_list/actions/workflows/test.yml/badge.svg)](https://github.com/YamamotoSoya/ROS2_topic_test_list/actions/workflows/test.yml)

## Description
YAMLに列挙したROS 2のtopicを数秒間購読して受信周波数（Hz）を測り、期待した周期で出ているかを1回だけ判定して終了するパッケージ。

- 判定は次の3段階。
  - **OK**：期待値の90%以上（`ok_ratio` で変更可）
  - **LOW**：届いているが期待値に足りない
  - **NG**：1つも届いていない、またはtopicが存在しない
- topicの型はROS 2のグラフから自動で取得するので、YAMLにはtopic名と期待する周期を書くだけで済む。点群などの重い型も、デシリアライズせずに数えるので軽く測れる。
- 全topicがOKのときだけ終了コード0を返すので、シェルスクリプトやCIから結果を判定できる。

センサやノードを起動した直後に「全部のtopicが正しい周期で出ているか」を一度に確認する用途を想定している。

このパッケージは、同作者の自律移動ロボットプロジェクト "reRoBot" で使っていた起動確認用のコードから、topicの周期を判定する部分を抜き出して汎用化したものである。

## Requirements
- ROS 2 Jazzy（Ubuntu 24.04）で動作確認している。

## Installation
```bash
cd ~/ros2_ws/src
git clone https://github.com/YamamotoSoya/ROS2_topic_test_list.git
cd ~/ros2_ws
colcon build --packages-select ros2_topic_test_list
source install/setup.bash
```

## Usage
### 1. チェックしたいtopicをYAMLに書く
```yaml
topics:
  - topic: /scan        # topic名
    expected_hz: 20     # 期待する周期（Hz）
  - topic: /imu/data
    expected_hz: 200
```

### 2. 実行する
```bash
ros2 run ros2_topic_test_list ros2_topic_test_list --ros-args -p config:=my_topics.yaml
```

出力例：
```
 ✔ OK   /scan [sensor_msgs/msg/LaserScan]: 20.0 Hz (expected 20.0)
 ▲ LOW  /imu/data [sensor_msgs/msg/Imu]: 98.5 Hz (expected 200.0)
 1/2 OK
```

`config` を省略すると、同梱のサンプル `config/topics.yaml`（`/test` 10Hz、`/scan` 20Hz）を使う。

### Parameters
| 名前 | 既定値 | 説明 |
|---|---|---|
| `config` | 同梱の `config/topics.yaml` | topicを書いたYAMLのパス |
| `measure_sec` | `4.0` | 計測する時間（秒） |
| `ok_ratio` | `0.9` | 期待値の何倍以上でOKとするか |
| `wait_sec` | `5.0` | topicが見つかるまで待つ時間（秒） |

## Test
`test/test.bash` で、OK・LOW・NGの判定が正しく出るかを確認する。GitHub Actionsでもpushのたびに実行している。
```bash
bash ~/ros2_ws/src/ROS2_topic_test_list/test/test.bash ~/ros2_ws
```

## License
- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可される。
- `test/` 以下の `test_copyright.py`, `test_flake8.py`, `test_pep257.py` は ROS 2 のパッケージテンプレート由来のもので、Apache License 2.0 で提供されている（著作権: Open Source Robotics Foundation, Inc.）。
- © 2026 Soya Yamamoto
