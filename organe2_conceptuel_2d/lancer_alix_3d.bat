@echo off
chcp 65001 >nul
title Alix — La Salle Holographique (Three.js · 0 Token · Local)
cd /d "%~dp0"
echo ===========================================================================
echo   Lancement de La Salle d'Alix en Three.js (100%% local · 0 token)
echo ===========================================================================
python "%~dp0alix_sanctuaire_3d_server.py" --port 7878
pause
