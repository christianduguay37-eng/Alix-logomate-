@echo off
chcp 65001 >nul
title Alix — Moissonneur Multi-Sources 0-Token (11 Sources + Sommeil Auto)
cd /d "%~dp0"
echo ============================================================================
echo   Alix — Moisson Multi-Sources 0-Token (Apprentissage Continu + Sommeil)
echo   Sources : Wikipedia FR, GitHub, arXiv, Grokipedia, HAL FR, Europe PMC,
echo             Wikiversite FR, Wikibooks FR, SEP Stanford, MDN FR, OpenAlex
echo   Appuie sur Ctrl+C a tout moment : curseur et shards .mmap sauvegardes !
echo ============================================================================
python "%~dp0moissonneur_web_github_0token.py" --sources all --cible 1200 --github 50 --par-source 40 --infini
pause
