# CrossSim Explorer

CrossSim Explorer 使用同一份 Xacro 機器人描述，組裝 XLeRobot 的底盤、左右 SO101 手臂與 D435i 頭部相機，並在 RViz mock、Gazebo Sim 或 MuJoCo 測試控制與感測介面。**目前可控制差速輪與頭部 pan／tilt；手臂只有模型與關節狀態，尚無手臂控制器。**

## 目前支援狀態

| 模式 | 底盤與頭部 | 手臂 | D435i | 用途 |
| --- | --- | --- | --- | --- |
| RViz mock | 指令與關節狀態測試 | 顯示及關節狀態 | IMU 固定初始值；沒有影像 | 不啟動物理模擬器，先確認 ROS 控制流程 |
| Gazebo Sim | 差速輪、頭部、里程計、模擬時鐘 | 模型及關節狀態 | 只有模型外觀，尚無影像與 IMU 感測資料 | 測試物理運動與控制 |
| MuJoCo | 差速輪、頭部、里程計、模擬時鐘 | 模型及被動關節狀態 | 彩色、深度、紅外線影像及 IMU，經橋接發布 | 測試物理運動與相機資料 |
| Isaac Sim | 規劃中 | 規劃中 | 規劃中 | 尚無可用啟動流程 |

下列指令以 ROS 2 Lyrical 安裝在 `/opt/ros/lyrical` 為前提。需要 `colcon`；Gazebo 流程需要 Gazebo Sim 與 `gz_ros2_control`，MuJoCo 流程需要 `mujoco_ros2_control`。ROS 套件使用系統的 ROS 安裝，**不要安裝到 conda 環境**。

## 五分鐘啟動：RViz mock

先取得專案並建置。已經有原始碼時，從 `cd crosssim_explorer` 開始：

```bash
git clone https://github.com/slps101023/crosssim_explorer.git
cd crosssim_explorer
source /opt/ros/lyrical/setup.bash
colcon build --packages-select robot_description robot_control simulation_bringup
source install/setup.bash

export ROBOT_SIMULATOR=gazebo
export ROBOT_LEFT_ARM=so101
export ROBOT_RIGHT_ARM=so101
export ROBOT_CAMERA=d435i
ros2 launch robot_control mock_control.launch.py
```

這裡的 `ROBOT_SIMULATOR=gazebo` 用來選擇 Xacro 模型；`mock_control.launch.py` **不會啟動 Gazebo**。正常情況會開啟 RViz，並在終端機看到控制器啟用。若只測 ROS topic，不需要 RViz，把最後一行改成 `ros2 launch robot_control mock_control.launch.py use_rviz:=false`。

另一個終端機先進入同一個專案根目錄、載入環境，然後檢查：

```bash
source /opt/ros/lyrical/setup.bash
source install/setup.bash
ros2 control list_controllers
ros2 topic echo /joint_states --once
ros2 topic pub --once /head_position_controller/commands std_msgs/msg/Float64MultiArray '{data: [0.2, 0.1]}'
```

頭部指令依序是 pan、tilt，單位為 rad。mock 的相機 IMU 只提供固定測試值，不代表真實感測資料。

## 選擇機器人配置

四個 `ROBOT_*` 環境變數都**必須明確設定**；不安裝配件時也要填 `none`。

| 變數 | 可選值 | 用途 |
| --- | --- | --- |
| `ROBOT_SIMULATOR` | `gazebo`、`mujoco`、`isaac_sim` | 選擇模型路線；目前只有前兩者有模擬器啟動流程 |
| `ROBOT_LEFT_ARM` | `none`、`so101` | 左側手臂 |
| `ROBOT_RIGHT_ARM` | `none`、`so101` | 右側手臂 |
| `ROBOT_CAMERA` | `none`、`d435i` | 頭部相機 |

頭部 pan／tilt 機構屬於本體，不隨 `ROBOT_CAMERA` 移除。若只想測底盤與頭部，可把左右手臂和相機都設為 `none`。直接展開機器人 URDF 可使用：

```bash
xacro src/robot_description/urdf/robot.urdf.xacro -o /tmp/xlerobot.urdf
```

## Gazebo Sim

在專案根目錄建置並載入 ROS 環境後，使用以下配置啟動完整模型：

```bash
source /opt/ros/lyrical/setup.bash
source install/setup.bash
export ROBOT_SIMULATOR=gazebo
export ROBOT_LEFT_ARM=so101
export ROBOT_RIGHT_ARM=so101
export ROBOT_CAMERA=d435i
ros2 launch simulation_bringup gazebo.launch.py
```

無圖形介面時可改用 `ros2 launch simulation_bringup gazebo.launch.py gz_args:='-s -r empty.sdf'`。Gazebo 目前只橋接 `/clock`；輪子和頭部透過 `gz_ros2_control` 控制。D435i 在 Gazebo 尚未產生影像或 IMU 資料。

另一個已載入 ROS 環境的終端機可測試：

```bash
ros2 control list_controllers
ros2 topic echo /clock --once
ros2 topic pub --once /head_position_controller/commands std_msgs/msg/Float64MultiArray '{data: [0.2, 0.1]}'
ros2 topic pub -s -r 10 /cmd_vel geometry_msgs/msg/TwistStamped '{header: {stamp: now, frame_id: chassis}, twist: {linear: {x: 0.1}, angular: {z: 0.0}}}'
```

觀察移動後按 Ctrl+C 停止持續發送，再用 `ros2 topic echo /odom --once` 檢查里程計。`-s` 讓 `stamp: now` 使用 ROS 的模擬時間；Gazebo 控制測試不要以牆上時間送出速度指令。

## MuJoCo

MuJoCo 的 Python 轉換依賴放在專用 conda 環境；ROS 2 節點仍使用 `/opt/ros/lyrical`。專案的生成腳本固定尋找名為 `crosssim_mujoco`、Python 3.14 的環境。第一次使用時，在專案根目錄建立並安裝 [requirements.txt](requirements.txt)：

```bash
conda create -n crosssim_mujoco python=3.14 pip -y
conda run -n crosssim_mujoco python -m pip install -r requirements.txt
```

每次選好配置後，**先生成 MJCF，再啟動**：

```bash
source /opt/ros/lyrical/setup.bash
source install/setup.bash
export ROBOT_SIMULATOR=mujoco
export ROBOT_LEFT_ARM=so101
export ROBOT_RIGHT_ARM=so101
export ROBOT_CAMERA=d435i
bash src/simulation_bringup/scripts/generate_mujoco.sh
ros2 launch simulation_bringup mujoco.launch.py headless:=true
```

生成結果位於 `generated/mujoco/`，包含 `scene.xml`、`xlerobot.xml`、mesh 資產和記錄配置的 `robot_config.txt`。啟動檔會核對目前四個環境變數與生成時的配置；改變配件後要重新生成。MuJoCo 預設不開視窗；需要視窗時改成 `headless:=false`。

在另一個已載入相同 ROS 環境的終端機檢查：

```bash
ros2 control list_controllers
ros2 topic echo /clock --once
ros2 topic echo /camera/color/camera_info --once
ros2 topic echo /camera/imu --once
ros2 topic echo /camera/aligned_depth_to_color/image_raw --once --field encoding
```

完整 D435i 配置應能收到彩色 `rgb8`、深度 `16UC1`、紅外線 `mono8` 影像，以及 `/camera/imu`。相機橋接使用 [相機設定](src/robot_control/config/mujoco_camera.yaml) 與 [校正值](src/robot_control/config/d435i_calibration.yaml)。

## 常用 ROS 介面

| Topic | 訊息型別 | 用途 |
| --- | --- | --- |
| `/cmd_vel` | `geometry_msgs/msg/TwistStamped` | 差速輪速度指令；模擬器測試須使用模擬時間戳 |
| `/head_position_controller/commands` | `std_msgs/msg/Float64MultiArray` | 頭部 pan、tilt 位置指令，單位 rad |
| `/joint_states` | `sensor_msgs/msg/JointState` | 關節回饋 |
| `/odom` | `nav_msgs/msg/Odometry` | 底盤里程計，`odom → chassis` |
| `/clock` | `rosgraph_msgs/msg/Clock` | 模擬時間；mock 預設不用 |
| `/camera/color/image_raw`、`/camera/color/camera_info` | `sensor_msgs/msg/Image`、`CameraInfo` | MuJoCo D435i 彩色影像與內參 |
| `/camera/aligned_depth_to_color/image_raw`、`/camera/aligned_depth_to_color/camera_info` | `sensor_msgs/msg/Image`、`CameraInfo` | MuJoCo D435i 對齊深度與內參 |
| `/camera/imu` | `sensor_msgs/msg/Imu` | 相機 IMU；MuJoCo 有模擬資料，mock 只有固定測試值 |

MuJoCo 橋接器另外發布 `/camera/depth/...`、`/camera/infra1/...`、`/camera/infra2/...` 和相機外參。相機 topic 採 `/camera/...`，不使用重複的 `/camera/camera/...`。

## 專案位置與目前限制

- `src/robot_description/`：Xacro 組裝入口、機器人本體、配件與 mesh。
- `src/robot_control/`：控制器 YAML、相機設定與 RViz mock 啟動。
- `src/simulation_bringup/`：Gazebo／MuJoCo 啟動、MuJoCo 模型生成與 D435i 橋接。
- `generated/mujoco/`：本機生成物；切換配置時可重新生成，不作為手寫模型來源。

目前手臂只提供關節狀態，沒有手臂動作指令。Gazebo 的 D435i 尚無影像與 IMU 感測器。MuJoCo 的彩色和對齊深度由不同回呼處理，已觀察到部分影格有相同時間戳，但**尚未保證每張影格都配對**。Isaac Sim 尚無啟動流程。

## 模型與介面設計

Xacro 展開的 URDF 是連桿、關節、慣性與安裝位置的共同結構來源；MJCF 由該 URDF 轉換，並依 `src/simulation_bringup/config/mujoco/` 的來源設定補齊 actuator、sensor 和相機。URDF 中所有可動關節應在轉換產物中保留同名對應；MuJoCo 可另有底座自由關節。模型資產與場景分開，出生位置由模擬器場景或啟動層決定。

三種模擬器的目標是共用相同的 ROS topic、型別和座標框架。相機影像與其 CameraInfo 應具有相同時間戳和 `frame_id`；`/camera/imu` 在沒有姿態估計時以 `orientation_covariance[0] = -1` 表示姿態不可用。這些是介面目標；尚未完成或驗證的項目以上方「目前支援狀態」和「目前限制」為準。

介面規劃中，`/odom` 的發布來源同時負責 `odom → chassis`，其他連桿 TF 由 URDF 與關節狀態產生；本體 IMU 若加入，應獨立使用 `/imu`，不與相機 IMU 混用。控制指令、`/joint_states`、`/odom` 規劃使用 reliable QoS，影像與 IMU 使用 best effort，`/tf_static` 使用 transient local。未來的手臂 `JointTrajectory` 須使用 URDF 關節名稱，但目前尚未實作手臂控制器。

若同時執行不同模擬器，請給每次實驗不同的 `ROS_DOMAIN_ID`，並在該實驗的所有終端機使用相同值，避免控制器、`/robot_description` 與 `/clock` 相互干擾。
