cmake_minimum_required(VERSION 3.8)
project(backhoe_gazebo)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)

# Instalar todos os diretórios de recursos
install(
  DIRECTORY
    urdf
    launch
    config
    worlds
    meshes
  DESTINATION share/${PROJECT_NAME}
)

# Instalar scripts Python (se existirem)
install(
  PROGRAMS
    scripts/keyboard_control.py
    scripts/backhoe_demo.py
    scripts/safety_stop.py
  DESTINATION lib/${PROJECT_NAME}
  OPTIONAL
)

ament_package()
