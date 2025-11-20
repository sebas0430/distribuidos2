#!/bin/bash
cd ~/biblioteca_distribuida

# Abrir 5 terminales con tmux
tmux new-session -d -s sede1 'python3 gestor_almacenamiento.py biblioteca_sede1.db biblioteca_sede1_replica.db 5555 Sede1; bash'
tmux split-window -h 'sleep 2; python3 actores.py suscriptor Devolucion 5556 tcp://localhost:5555 Sede1; bash'
tmux split-window -v 'sleep 3; python3 actores.py suscriptor Renovacion 5556 tcp://localhost:5555 Sede1; bash'
tmux select-pane -t 0
tmux split-window -v 'sleep 4; python3 actores.py prestamo 5558 tcp://localhost:5555 Sede1; bash'
tmux split-window -v 'sleep 5; python3 gestor_carga.py 5550 5556 tcp://localhost:5558 Sede1; bash'
tmux attach -t sede1
