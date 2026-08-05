# Contexto do projeto — Sistema de segurança da retroescavadeira

Documento de contexto para acompanhar o histórico do projeto (git ainda não
inicializado neste diretório). Registra decisões de design e o que foi
implementado na sessão de trabalho sobre o sistema anticolisão.

## Objetivo

Validar uma combinação de sensores para que a retroescavadeira interrompa o
movimento ao detectar uma pessoa, minimizando risco de colisão. Requisito
central: **detectou objeto na zona de parada → interrompe o movimento até a
área ser liberada.**

O comando de referência para todo o trabalho é:
```
ros2 launch backhoe_gazebo miningsite_sim.launch.py
```
Arquivos que não entram nesse caminho (`backhoe_sim.launch.py`,
`construction_site.sdf`, `backhoe_demo.py`) foram deliberadamente deixados de
fora do escopo — ver seção "Legado" abaixo.

## Sensores implementados

3 LIDARs 2D (`gpu_lidar`, gz-sim), todos com `<topic>` custom para bridge
direto (sem depender do path automático `/world/.../sensor/...`):

| Sensor | Link pai | Posição (x,y,z) | Yaw | FOV | Cobre |
|---|---|---|---|---|---|
| `lidar_front` | `upper_body` (cabine) | (-2.8, 0, 1.5) | 180° | 180° | Zona de escavação (acompanha o swing) |
| `lidar_front_left` | `chassis` | (-2.8, 2.1, 1.0) | 135° | 270° | Canto frente-esquerda |
| `lidar_rear_right` | `chassis` | (2.8, -2.1, 1.0) | -45° | 270° | Canto trás-direita (diagonal oposta) |

### Decisão de design: por que 2 sensores em cantos diagonais no chassi

Um único LIDAR sempre tem sombra própria (o corpo da máquina bloqueia parte
do campo de visão). Dois sensores de FOV largo (270°) em cantos
*diagonalmente opostos* fazem a sombra de um ser coberta pelo campo do
outro — cobertura de 360° com sobreposição, sem precisar de um sensor por
canto. É o mesmo princípio usado em AGVs/forklifts industriais.

### Bug de orientação encontrado e corrigido

A suposição inicial era `+x = frente` (lado do braço/concha) em ambos os
links (`chassis` e `upper_body`). Isso se mostrou **errado** — confirmado
visualmente no gz-sim usando o plugin de GUI "Visualize Lidar": o
`lidar_front` (yaw=0) cobria exatamente o lado oposto ao braço.

Correção aplicada foi um espelhamento consistente em X nos 3 sensores:
```
posição:  x → -x   (y, z inalterados)
ângulo:   yaw_novo = π - yaw_antigo
```
Confirmado que **`-x` é o lado do braço/concha** em ambos os links. Isso é
relevante para qualquer sensor/atuador futuro que precise ser posicionado
relativo à frente real da máquina — não confiar nos nomes de `front_camera`
ou nas posições dos wheels sem checar visualmente primeiro.

### Por que não usar classificação de pessoa via visão (YOLO etc.)

Decisão deliberada: a lógica de parada é **"qualquer objeto na zona = para"**,
baseada só em distância mínima dos scans, não em classificação semântica.

Motivos:
- É fail-safe por natureza (para para qualquer coisa, não só humanos
  classificados corretamente).
- É como sistemas reais simples de detecção de proximidade funcionam (ex:
  proximity detection via UWB em mineração não "vê" pessoa, só um tag).
- Evita o maior consumidor de tempo de projeto (pipeline de visão) sem
  necessidade, dado o prazo acadêmico apertado.

## Nó de arbitração — `scripts/safety_stop.py`

Fica entre os comandos "crus" do operador e os tópicos que de fato movem a
máquina:

- Escuta os 3 `/lidar_*/scan`.
- Escuta `/cmd_vel_raw` e `/excavator/swing_raw` (saída do
  `keyboard_control.py`, renomeada para isso).
- Se a distância mínima entre os 3 scans cair abaixo de `stop_radius`
  (padrão 2.5m, parâmetro do launch): publica `Twist()` zerado em `/cmd_vel`
  e segura a última posição conhecida em `/excavator/swing`.
- Abaixo de `warn_radius` (padrão 5.0m) só loga aviso, não bloqueia.
- Fora dessas zonas, repassa os comandos normalmente (pass-through).

Only `/cmd_vel` e `/excavator/swing` são arbitrados porque são os únicos
joints/atuadores que de fato existem e produzem movimento físico no URDF
atual (boom/dipper/bucket são bridged mas não têm joint correspondente —
ver seção "Legado").

## Pendências (próximos passos discutidos, ainda não implementados)

1. **Validar o bloqueio de movimento de verdade** — soltar um obstáculo
   (modelo "Person walking" ou box) perto da máquina, dirigir na direção
   dele, confirmar que `/cmd_vel` zera e o log do `safety_stop` aparece.
   Isso ainda não foi testado nesta sessão — só o alinhamento dos LIDARs foi
   validado visualmente.
2. **Anel de ultrassom** — camada adicional discutida mas não implementada.
   Racional: LIDAR 2D só enxerga um plano horizontal fino na altura de
   montagem (1,0–1,5m); não detecta pessoa agachada, caída, ou criança.
   Ultrassom mais baixo (~0,2–0,3m do chão) cobre essa faixa de altura, e
   tem modo de falha diferente do LIDAR (não depende de reflectividade
   óptica da superfície) — redundância por diversidade de sensor, não só
   por alcance.
3. Câmera frontal existente mantida só para log/visualização, sem
   classificação — decisão deliberada, ver acima.

## Legado (fora do escopo do launch atual)

Levantamento completo feito no início da sessão — resumo:

- `launch/backhoe_sim.launch.py` + `worlds/construction_site.sdf`: usados
  só pelo outro launch, não pelo `miningsite_sim.launch.py`.
- `scripts/backhoe_demo.py`: publica em tópicos (`/backhoe/*`, `/loader/*`,
  `/stabilizer/*`) que não existem no bridge nem têm joint correspondente
  no URDF atual — não funcional como está, não é chamado por nenhum launch.
- `config/`: vazio.
- Meshes não referenciados por nada: `Cabine.glb`, `Concha.glb`,
  `Lagarta.glb`, `Lanca1.glb`, `Lanca2.glb`, `miningsite.dae`,
  `miningsite.glb` (superado por `MiningPolished.glb`).
- `worlds/miningsite.sdf` referencia o mesh do terreno com caminho absoluto
  hardcoded (`/home/ubuntu/ros2_ws/install/...`) — aceitável, projeto roda
  só nesta máquina.
- Diretórios de build residuais (`build/`, `install/`, `log/` na raiz e
  dentro de `launch/`) e uma pasta perdida `{urdf,launch,config,meshes,worlds}`
  (sobra de expansão de chaves que não rodou) — não afetam a execução, só
  poluição do diretório.
