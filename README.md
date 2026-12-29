
# Autonomous Exploration Agent

系統架構簡報大綱：[SYSTEM_ARCHITECTURE_PRESENTATION_OUTLINE.md](SYSTEM_ARCHITECTURE_PRESENTATION_OUTLINE.md)。

## 機器人引入架構（已議定的規劃，尚未實作）

- 機器人本體包含底盤、差速輪、頭部轉動機構與配件安裝位置；SO101 手臂和相機屬於可選配件。
- 使用 Xacro 組合機器人，展開後的 URDF 是連桿、關節、慣性與安裝位置的共同結構來源。MJCF 與 USD 以該 URDF 為來源。
- 共用一份關節控制與感測需求，包括各關節採速度或位置命令；Gazebo、MuJoCo 和 Isaac Sim 各自對應到模擬器機制。三個模擬器所有對外 ROS topic 的名稱與訊息型別必須統一，已議定的介面清單見下方，其餘實作參數在開發階段決定；不預設沿用目前 MuJoCo 的名稱。URDF 的所有可動關節必須在轉換產物中同名且一一對應；不同名或缺少時須報錯。固定關節改為檢查連接與相對位置。模擬器可另設底盤浮動自由度，但不得取代或改名 URDF 關節。
- 左、右 SO101 手臂各自可選，允許不安裝、只裝單側或雙側都裝。
- MJCF 與 USD 只作為機器人資產；場景和機器人的出生位置由模擬器啟動層決定。

### 機器人引入的必填環境變數（規劃中，尚未實作）

目前機器人引入流程尚未讀取下列變數。規劃要求四個變數都由使用者明確設定，沒有預設值；不安裝手臂或相機時，也必須明確填入 `none`。缺少變數或填入不支援的值時，應報錯並停止產生模型。表中的名稱與可選值是規劃中的介面。

其餘環境變數及實作所需選項留待開發階段決定。

| 變數 | 用途 | 規劃可選值 |
| --- | --- | --- |
| `ROBOT_SIMULATOR` | 選擇模擬器與模型產出路線 | `gazebo`、`mujoco`、`isaac_sim` |
| `ROBOT_LEFT_ARM` | 選擇左側手臂 | `none`、`so101` |
| `ROBOT_RIGHT_ARM` | 選擇右側手臂 | `none`、`so101` |
| `ROBOT_CAMERA` | 選擇頭部相機 | `none`、`d435i` |

頭部 pan／tilt 機構屬於本體，因此不設配件切換變數。模型生成時須記錄上述變數的實際值，以便追溯 URDF、MJCF 或 USD 的組合。

現有 URDF 含 41 個固定關節與 16 個可動關節。MuJoCo 的 MJCF 沒有固定關節型別，現有 MJCF 另有 URDF 未定義的浮動根關節 `joint_0`；上述驗證規則據此區分可動關節、固定連接與模擬器專用自由度。

### Gazebo Sim

Gazebo 路線使用 Xacro 展開後的 URDF；在 Xacro 中依需求組合 `<ros2_control>` 硬體介面與 Gazebo 專用的 `<gazebo><plugin>` 設定。Gazebo Sim 的 `gz_ros2_control` 外掛讀取這些設定、建立 controller manager，並載入控制器 YAML。相機等感測器仍須有對應的 Gazebo 感測器設定；其 ROS 對外介面與其他模擬器一致，依下方已議定的 topic 與訊息型別提供資料。場景與出生位置仍屬於模擬器啟動層。

### MuJoCo：MJCF 需要人工修改

目前規劃中，從 URDF 轉換所得的 MJCF **需要由人檢查並修改**，補齊或調整 `<actuator>`、`<sensor>`、相機及相關物理設定，再確認它們與 URDF 的 `<ros2_control>` 介面及控制器設定相符。人工設定按本體、左手臂、右手臂、相機分開保存並依組合選用，避免重新轉換時被覆蓋。MJCF 提供 `<include>` 組合 XML 片段與 `<attach>` 附加子模型；環境變數與條件選擇由組裝流程處理，對已產生元素的屬性調整方式仍待確認。單憑 `<ros2_control>` 標籤，不能完整自動推導這些 MuJoCo 設定。現有 `src/simulation_bringup/model/xlerobot.xml` 可作為對照，但不視為已完成自動轉換。

### Isaac Sim

本機安裝版本為 `6.0.1-rc.7`。已安裝 URDF 匯入器與 ROS 2 Bridge；規劃在匯入 USD 後，由 Isaac Sim API 依共同控制與配件需求設定關節 drive 和感測器，再由人檢查結果。關節驅動與感測器屬於 USD 機器人資產，ROS 連線的 OmniGraph 由模擬器啟動層載入。此版本的 `isaacsim.ros2.sim_control` 用於模擬狀態與物件管理，不是 `ros2_control` 的 Controller Manager；本機未發現較新文件所述的 `isaacsim.ros2.control` 擴充。因此不能先假設 MuJoCo 的控制器 YAML 可直接在本機 Isaac Sim 載入。目前以 ROS 2 Bridge／OmniGraph 為討論基線。

### ROS 2 對外介面（已議定，尚未實作）

Gazebo、MuJoCo 和 Isaac Sim 對外提供相同的 topic 名稱、訊息型別與資料意義。以下項目已確認；模擬器內部 topic 可由各自的控制器或橋接對應到此介面。

| 用途 | Topic | 訊息型別 | 資料意義 |
| --- | --- | --- | --- |
| 底盤速度指令 | `/cmd_vel` | `geometry_msgs/msg/TwistStamped` | `header.frame_id=chassis`；只使用 `linear.x`（m/s）與 `angular.z`（rad/s）；0.5 秒沒有新指令就停車 |
| 頭部指令 | `/head_controller/joint_trajectory` | `trajectory_msgs/msg/JointTrajectory` | 以 URDF 關節名稱指定 pan／tilt 目標位置及到達時間 |
| 左手臂指令 | `/left_arm_controller/joint_trajectory` | `trajectory_msgs/msg/JointTrajectory` | 安裝左手臂時，以 URDF 關節名稱指定目標位置及到達時間 |
| 右手臂指令 | `/right_arm_controller/joint_trajectory` | `trajectory_msgs/msg/JointTrajectory` | 安裝右手臂時，以 URDF 關節名稱指定目標位置及到達時間 |
| 關節回饋 | `/joint_states` | `sensor_msgs/msg/JointState` | 輪子、頭部及實際安裝的手臂關節；`name` 與 URDF 完全一致；提供位置與速度，`effort` 暫留空 |
| 底盤里程計 | `/odom` | `nav_msgs/msg/Odometry` | 由輪子回饋推算的位置與速度；位置在 `odom` 框架、速度在 `chassis` 框架；視覺里程計和模擬器真值另用其他 topic |
| D435i 彩色影像 | `/camera/color/image_raw` | `sensor_msgs/msg/Image` | 僅安裝 D435i 時提供；編碼 `rgb8` |
| D435i 彩色相機資訊 | `/camera/color/camera_info` | `sensor_msgs/msg/CameraInfo` | 與彩色影像對應的內參與座標框架 |
| D435i 對齊深度 | `/camera/aligned_depth_to_color/image_raw` | `sensor_msgs/msg/Image` | 僅安裝 D435i 時提供；編碼 `16UC1`，每單位 1 mm，與彩色影像對齊 |
| D435i 對齊深度相機資訊 | `/camera/aligned_depth_to_color/camera_info` | `sensor_msgs/msg/CameraInfo` | 與對齊深度對應的內參與座標框架 |
| D435i IMU | `/camera/imu` | `sensor_msgs/msg/Imu` | 僅安裝 D435i 時提供；包含該相機 IMU 的角速度與線性加速度，不代表機器人本體 IMU |
| 機器人本體 IMU | `/imu` | `sensor_msgs/msg/Imu` | 本體配有 IMU 時提供；`frame_id` 對應該感測器在 URDF 中的座標框架，不與相機 IMU 混用 |
| 模擬時間 | `/clock` | `rosgraph_msgs/msg/Clock` | 三個模擬器共用的 ROS 模擬時間來源 |
| 動態座標轉換 | `/tf` | `tf2_msgs/msg/TFMessage` | 動態座標框架；`odom → chassis` 只由一個來源發布 |
| 靜態座標轉換 | `/tf_static` | `tf2_msgs/msg/TFMessage` | 靜態座標框架 |

相機對外 topic 採用 `/camera/...`，不沿用現有重複的 `/camera/camera/...`。D435i 的必要輸出限於上表彩色影像、對齊深度、各自的 `CameraInfo` 與相機 IMU；紅外線影像與相機外參留作後續共同擴充。若機器人本體配有 IMU，須獨立設定感測器與座標框架，不能與相機 IMU 混用。本體 IMU 沿用既有的 Xacro 組合與各模擬器對應流程，不另設安裝流程。感測資料的 `frame_id` 必須對應 URDF 中的座標框架。

所有訊息時間戳採用 `/clock` 的模擬時間，相關 ROS 節點啟用 `use_sim_time`。`/odom` 的發布來源同時負責 `odom → chassis`，其餘機器人連桿的 TF 由 URDF 與關節狀態產生。`JointTrajectory` 的關節名稱必須與 URDF 一致，各點包含目標位置與依序增加的 `time_from_start`；轉動關節位置單位為 rad，直線關節為 m。`JointState` 所有可動關節提供位置與速度；在三個模擬器尚未有一致的力矩定義前，`effort` 留空。`Odometry` 使用 `header.frame_id=odom`、`child_frame_id=chassis`，位置在 `odom` 框架，速度在 `chassis` 框架。每張影像與對應的 `CameraInfo` 使用相同時間戳和 `frame_id`，彩色影像與對齊深度也使用同一取樣時間。

三個模擬器採用相同 QoS 類別：控制指令、`/joint_states` 和 `/odom` 使用 reliable；影像與 IMU 使用 best effort；`/tf_static` 使用 transient local。相機 IMU 若沒有姿態估計，仍提供角速度與線性加速度，但將 `orientation_covariance` 首項設為 `-1` 以標記姿態不可用，不以模擬器真值冒充感測結果；本體 IMU 依其自身能力另行設定。具體 QoS 佇列深度等實作參數在開發階段決定。這是規劃介面，尚未修改現有控制器、橋接或應用程式。

對照 ROS Wiki 舊版資料時須注意 ROS 版本：ROS 1 的差速控制器常以 `geometry_msgs/Twist` 接收 `cmd_vel`，但本專案使用的 ROS 2 Lyrical [差速控制器介面](https://control.ros.org/lyrical/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html)為 `geometry_msgs/msg/TwistStamped`；本表依已確認的專案介面採後者。`/camera/...`、`/imu` 及控制器前綴是本專案統一選定的名稱，訊息型別則採相應的 ROS 2 標準訊息。

### 後續拓展：多機器人 topic 前綴

目前表格定義單台機器人的對外 topic。未來需要同時控制多台機器人時，再為每台機器人的 topic 加上各自前綴，例如 `/robot_1/cmd_vel` 與 `/robot_2/cmd_vel`；前綴命名與設定方式屆時決定。多機器人也須避免 TF 座標框架名稱互相衝突，但不改變本階段已議定的單機介面。
