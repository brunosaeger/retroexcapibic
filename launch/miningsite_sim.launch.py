"""
miningsite_sim.launch.py
Launch da simulação de retroescavadeira no ambiente escaneado (miningsite.dae).

Uso:
  ros2 launch backhoe_gazebo miningsite_sim.launch.py
  ros2 launch backhoe_gazebo miningsite_sim.launch.py spawn_x:=5.0 spawn_y:=2.0 spawn_z:=1.0

Parâmetros:
  world        – nome do mundo SDF (padrão: miningsite)
  use_sim_time – usar tempo de simulação (padrão: true)
  spawn_x/y/z  – posição de spawn da retroescavadeira no mundo (padrão: 0 0 0.5)
  spawn_yaw    – orientação inicial em radianos (padrão: 0)
"""

import os
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
    SetEnvironmentVariable,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (
    Command,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    pkg_share_dir = get_package_share_directory("backhoe_gazebo")
    pkg_share     = FindPackageShare("backhoe_gazebo")

    # ── Argumentos de launch ───────────────────────────────────────────────
    declare_world    = DeclareLaunchArgument("world",        default_value="miningsite")
    declare_simtime  = DeclareLaunchArgument("use_sim_time", default_value="true")
    declare_spawn_x  = DeclareLaunchArgument("spawn_x",     default_value="-45.0",
                           description="Posição X de spawn da retroescavadeira")
    declare_spawn_y  = DeclareLaunchArgument("spawn_y",     default_value="20.0",
                           description="Posição Y de spawn da retroescavadeira")
    declare_spawn_z  = DeclareLaunchArgument("spawn_z",     default_value="80.0",
                           description="Posição Z de spawn (altura acima do terreno)")
    declare_spawn_yaw = DeclareLaunchArgument("spawn_yaw",  default_value="0.0",
                           description="Orientação inicial (yaw) em radianos")

    world     = LaunchConfiguration("world")
    sim_time  = LaunchConfiguration("use_sim_time")
    spawn_x   = LaunchConfiguration("spawn_x")
    spawn_y   = LaunchConfiguration("spawn_y")
    spawn_z   = LaunchConfiguration("spawn_z")
    spawn_yaw = LaunchConfiguration("spawn_yaw")

    # ── GZ_SIM_RESOURCE_PATH ──────────────────────────────────────────────
    # Gazebo resolve  model://backhoe_gazebo/meshes/miningsite.dae
    # a partir de     GZ_SIM_RESOURCE_PATH/<pkg_parent>/backhoe_gazebo/meshes/
    gz_resource_path = os.path.dirname(pkg_share_dir)   # sobe para share/
    existing = os.environ.get("GZ_SIM_RESOURCE_PATH", "")
    new_path  = gz_resource_path + (":" + existing if existing else "")

    set_gz_resource = SetEnvironmentVariable(
        name="GZ_SIM_RESOURCE_PATH",
        value=new_path,
    )

    # ── URDF da retroescavadeira ──────────────────────────────────────────
    xacro_file = PathJoinSubstitution([pkg_share, "urdf", "backhoe.urdf.xacro"])
    robot_description = ParameterValue(
        Command([FindExecutable(name="xacro"), " ", xacro_file]),
        value_type=str,
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="screen",
        parameters=[
            {"robot_description": robot_description},
            {"use_sim_time": sim_time},
        ],
    )

    # ── Gazebo Sim ────────────────────────────────────────────────────────
    world_sdf = PathJoinSubstitution([pkg_share, "worlds", [world, ".sdf"]])

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution(
                [FindPackageShare("ros_gz_sim"), "launch", "gz_sim.launch.py"]
            )
        ),
        launch_arguments={
            "gz_args": ["-r -v 4 ", world_sdf],
            "on_exit_shutdown": "true",
        }.items(),
    )

    # ── Spawn da retroescavadeira ─────────────────────────────────────────
    # Delay maior (5s) pois o mesh .dae é pesado e demora para carregar
    spawn_robot = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=[
            "-name",  "excavator",
            "-topic", "robot_description",
            "-x",     spawn_x,
            "-y",     spawn_y,
            "-z",     spawn_z,
            "-Y",     spawn_yaw,   # yaw inicial
        ],
    )

    # ── Bridge ROS ↔ Gazebo ───────────────────────────────────────────────
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        output="screen",
        parameters=[{"use_sim_time": sim_time}],
        arguments=[
            "/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist",
            "/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry",
            "/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model",
            "/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V",
            "/imu@sensor_msgs/msg/Imu[gz.msgs.IMU",
            "/camera/image@sensor_msgs/msg/Image[gz.msgs.Image",
            "/excavator/swing@std_msgs/msg/Float64]gz.msgs.Double",
            "/excavator/boom@std_msgs/msg/Float64]gz.msgs.Double",
            "/excavator/dipper@std_msgs/msg/Float64]gz.msgs.Double",
            "/excavator/bucket@std_msgs/msg/Float64]gz.msgs.Double",
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
            "/lidar_front_left/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
            "/lidar_rear_right/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
            "/lidar_front/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
        ],
    )

    joint_state_publisher = Node(
        package="joint_state_publisher",
        executable="joint_state_publisher",
        output="screen",
        parameters=[{"use_sim_time": sim_time}],
    )

    # ── Nó de segurança ──────────────────────────────────────────────────
    # Arbitra /cmd_vel_raw -> /cmd_vel e /excavator/swing_raw -> /excavator/swing:
    # se algum dos 3 LIDARs detectar objeto dentro do raio de parada, bloqueia
    # o movimento (publica zero / segura a última posição) até a área liberar.
    safety_stop = Node(
        package="backhoe_gazebo",
        executable="safety_stop.py",
        output="screen",
        parameters=[{
            "use_sim_time": sim_time,
            "stop_radius": 2.5,
            "warn_radius": 5.0,
        }],
    )

    return LaunchDescription([
        set_gz_resource,
        declare_world,
        declare_simtime,
        declare_spawn_x,
        declare_spawn_y,
        declare_spawn_z,
        declare_spawn_yaw,
        robot_state_publisher,
        gz_sim,
        TimerAction(period=5.0, actions=[spawn_robot]),   # 5s: mesh grande
        TimerAction(period=6.5, actions=[bridge]),
        joint_state_publisher,
        safety_stop,
    ])
