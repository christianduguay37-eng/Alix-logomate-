@echo off
chcp 65001 >nul
title Alix — Moissonneur Web & GitHub 0-Token (Apprentissage Continu)
cd /d "%~dp0"
echo ============================================================================
echo   Alix — Moisson Autonome Wikipedia FR (Savoir Humain) + GitHub (0 Token)
echo   Appuie sur Ctrl+C a tout moment : progression et .mmap sauvegardes !
echo ============================================================================
python "%~dp0moissonneur_web_github_0token.py" --cible 2500 --github 80 --infini
pause
