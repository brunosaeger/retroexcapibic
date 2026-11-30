# 🚜 Retroescavadeira — Simulação no Gazebo

Pacote ROS 2 para simular uma retroescavadeira completa no **Gazebo Ignition** (Fortress ou Harmonic).

---

## Estrutura do pacote

```
backhoe_gazebo/
├── urdf/
│   └── backhoe.urdf.xacro      # Modelo completo (links, joints, plugins)
├── worlds/
│   └── construction_site.sdf   # Canteiro de obras com obstáculos
├── launch/
│   └── backhoe_sim.launch.py   # Launch principal
├── config/
│   └── backhoe.rviz            # (opcional) configuração RViz2
├── scripts/
│   ├── keyboard_control.py     # Controle interativo por teclado
│   └── backhoe_demo.py         # Sequência automática de escavação
├── CMakeLists.txt
└── package.xml
```

---

## Pré-requisitos

| Componente | Versão mínima |
|---|---|
| ROS 2 | Humble ou superior |
| Gazebo | Fortress (gz-sim6) ou Harmonic (gz-sim8) |
| ros_gz | Compatível com sua versão do Gazebo |

```bash
# Instalar dependências ROS 2 + Gazebo
sudo apt install \
  ros-$ROS_DISTRO-ros-gz \
  ros-$ROS_DISTRO-robot-state-publisher \
  ros-$ROS_DISTRO-joint-state-publisher \
  ros-$ROS_DISTRO-xacro \
  ros-$ROS_DISTRO-rviz2
```

---

## Instalação

```bash
# 1. Crie (ou use) seu workspace ROS 2
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src

# 2. Copie o pacote
cp -r /caminho/para/backhoe_gazebo .

# 3. Instale dependências
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -r -y

# 4. Compile
colcon build --packages-select backhoe_gazebo
source install/setup.bash
```

---

## Como usar

### Iniciar simulação completa

```bash
ros2 launch backhoe_gazebo backhoe_sim.launch.py (campo de testes)

ros2 launch backhoe_gazebo miningsite_sim.launch.py (terreno de mineração simuulado) -> mover a cmaera pra cima pra encontrar o robo, a simulação inicia em um limbo abaixo do terreno




```

### Opções disponíveis

```bash
# Mundo vazio (mais leve)
ros2 launch backhoe_gazebo backhoe_sim.launch.py world:=empty

# Sem RViz
ros2 launch backhoe_gazebo backhoe_sim.launch.py rviz:=false

# Sem GUI do Gazebo (modo headless)
ros2 launch backhoe_gazebo backhoe_sim.launch.py gui:=false
```

### Controle por teclado

```bash
# Em outro terminal
source ~/ros2_ws/install/setup.bash
ros2 run backhoe_gazebo keyboard_control.py
```

**Teclas:**

| Tecla | Ação |
|---|---|
| W / S | Frente / Ré |
| A / D | Girar esquerda / direita |
| I / K | Boom traseiro: sobe / desce |
| J / L | Dipper: estende / retrai |
| U / O | Caçamba traseira: fecha / abre |
| N / M | Swing: gira esq / dir |
| R / F | Loader boom: sobe / desce |
| T / G | Loader caçamba: fecha / abre |
| Z / X | Estabilizador esq: desce / sobe |
| C / V | Estabilizador dir: desce / sobe |
| ESPAÇO | Parar tudo |
| Q | Sair |

### Sequência automática de demonstração

```bash
ros2 run backhoe_gazebo backhoe_demo.py
```

---

## Controle manual via tópicos ROS 2

### Movimento (lagartas)
```bash
# Avançar
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 1.0}, angular: {z: 0.0}}" --once

# Girar no lugar
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0}, angular: {z: 0.8}}" --once
```

### Braço traseiro (backhoe)
```bash
# Levantar boom
ros2 topic pub /backhoe/boom std_msgs/msg/Float64 "{data: 1.0}" --once

# Estender dipper
ros2 topic pub /backhoe/dipper std_msgs/msg/Float64 "{data: -1.5}" --once

# Fechar caçamba
ros2 topic pub /backhoe/bucket std_msgs/msg/Float64 "{data: -1.8}" --once

# Girar (swing) para a direita
ros2 topic pub /backhoe/swing std_msgs/msg/Float64 "{data: 0.8}" --once
```

### Loader frontal
```bash
ros2 topic pub /loader/boom   std_msgs/msg/Float64 "{data: 0.8}" --once
ros2 topic pub /loader/bucket std_msgs/msg/Float64 "{data: -1.0}" --once
```

### Estabilizadores
```bash
ros2 topic pub /stabilizer/left  std_msgs/msg/Float64 "{data: 0.4}" --once
ros2 topic pub /stabilizer/right std_msgs/msg/Float64 "{data: 0.4}" --once
```

---

## Tópicos disponíveis

| Tópico | Tipo | Direção |
|---|---|---|
| `/cmd_vel` | `geometry_msgs/Twist` | Entrada |
| `/odom` | `nav_msgs/Odometry` | Saída |
| `/joint_states` | `sensor_msgs/JointState` | Saída |
| `/imu` | `sensor_msgs/Imu` | Saída |
| `/camera/image` | `sensor_msgs/Image` | Saída |
| `/backhoe/boom` | `std_msgs/Float64` | Entrada |
| `/backhoe/dipper` | `std_msgs/Float64` | Entrada |
| `/backhoe/bucket` | `std_msgs/Float64` | Entrada |
| `/backhoe/swing` | `std_msgs/Float64` | Entrada |
| `/loader/boom` | `std_msgs/Float64` | Entrada |
| `/loader/bucket` | `std_msgs/Float64` | Entrada |
| `/stabilizer/left` | `std_msgs/Float64` | Entrada |
| `/stabilizer/right` | `std_msgs/Float64` | Entrada |

---

## Joints e limites

| Joint | Tipo | Mínimo (rad/m) | Máximo (rad/m) |
|---|---|---|---|
| `backhoe_boom_joint` | revolute | -0.3 | 1.5 |
| `backhoe_dipper_joint` | revolute | -2.5 | 0.2 |
| `backhoe_bucket_joint` | revolute | -2.0 | 0.8 |
| `backhoe_swing_joint` | revolute | -1.57 | 1.57 |
| `loader_boom_left_joint` | revolute | -0.5 | 1.2 |
| `loader_bucket_joint` | revolute | -1.57 | 0.5 |
| `left_stabilizer_joint` | prismatic | 0.0 | 0.5 |
| `right_stabilizer_joint` | prismatic | 0.0 | 0.5 |
| `left/right_front/rear_wheel_joint` | continuous | — | — |

---

## Solução de problemas

**Gazebo não abre:**
```bash
# Verifique a versão
gz sim --version
# Exporte a variável de versão correta
export GZ_VERSION=fortress   # ou harmonic
```

**Bridge não conecta:**
```bash
# Liste os tópicos do Gazebo
gz topic -l
# Verifique o bridge
ros2 run ros_gz_bridge parameter_bridge --help
```

**Modelo não aparece:**
```bash
# Verifique o URDF
check_urdf $(ros2 pkg prefix backhoe_gazebo)/share/backhoe_gazebo/urdf/backhoe.urdf.xacro
```

---

## Próximos passos sugeridos

- Adicionar meshes 3D (`.dae` / `.stl`) para visual realista
- Implementar controlador de trajetória com `MoveIt2`
- Adicionar sensor LIDAR para mapeamento
- Criar mundo com solo deformável usando `gz-sim-deformable-terrain`
- Integrar com `Nav2` para navegação autônoma no canteiro
