import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    pkg_share_dir = get_package_share_directory("backhoe_gazebo")
    pkg_share     = FindPackageShare("backhoe_gazebo")

    declare_world   = DeclareLaunchArgument("world",        default_value="construction_site")
    declare_simtime = DeclareLaunchArgument("use_sim_time", default_value="true")

    world    = LaunchConfiguration("world")
    sim_time = LaunchConfiguration("use_sim_time")

    # ── CORREÇÃO MESH PATH ────────────────────────────────────────────────────
    # pkg_share_dir = .../install/backhoe_gazebo/share/backhoe_gazebo
    # parent        = .../install/backhoe_gazebo/share
    # Gazebo resolve: model://backhoe_gazebo/meshes/X.glb
    #              -> share/backhoe_gazebo/meshes/X.glb  ✓
    gz_resource_path = os.path.dirname(pkg_share_dir)  # sobe um nível: share/

    # Preservar paths existentes + adicionar o nosso
    existing = os.environ.get("GZ_SIM_RESOURCE_PATH", "")
    new_path = gz_resource_path + (":" + existing if existing else "")

    set_gz_resource = SetEnvironmentVariable(
        name="GZ_SIM_RESOURCE_PATH",
        value=new_path,
    )

    # ── URDF ─────────────────────────────────────────────────────────────────
    xacro_file = PathJoinSubstitution([pkg_share, "urdf", "backhoe.urdf.xacro"])
    robot_description = ParameterValue(
        Command([FindExecutable(name="xacro"), " ", xacro_file]),
        value_type=str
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

    # ── GAZEBO ────────────────────────────────────────────────────────────────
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

    spawn_robot = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=[
            "-name", "excavator",
            "-topic", "robot_description",
            "-x", "0.0", "-y", "0.0", "-z", "0.5",
        ],
    )

    # ── BRIDGE (unidirecional para evitar segfault) ───────────────────────────
    # [  = GZ -> ROS  (leitura de sensores/estado)
    # ]  = ROS -> GZ  (comandos)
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
        ],
    )

    joint_state_publisher = Node(
        package="joint_state_publisher",
        executable="joint_state_publisher",
        output="screen",
        parameters=[{"use_sim_time": sim_time}],
    )

    return LaunchDescription([
        set_gz_resource,
        declare_world,
        declare_simtime,
        robot_state_publisher,
        gz_sim,
        TimerAction(period=3.0, actions=[spawn_robot]),
        TimerAction(period=4.5, actions=[bridge]),
        joint_state_publisher,
    ])
