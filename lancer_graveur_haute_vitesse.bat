@echo off
chcp 65001 >nul
title Alix - Graveur Haute Vitesse 0-Token (100%% C:)
echo ========================================================================
echo   ALIX - GRAVEUR HAUTE VITESSE 0-TOKEN (REPRISE AUTOMATIQUE · 100%% C:)
echo ========================================================================
echo   [1] Gravure LOCALE ultra-rapide (Cathedrale -> cap 3 500 000 fiches)
echo   [2] Moisson WEB reequilibree en continu (cap 5 000 000 fiches, passe 1)
echo   [3] Moisson WEB reequilibree en continu (cap 10 000 000 fiches, passe 2)
echo   [4] Verification rapide des 14 sources locales (smoke-test 0 ecriture)
echo ========================================================================
set /p CHOIX="Ton choix (1, 2, 3 ou 4) : "

if "%CHOIX%"=="1" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --mode local --cible-totale 3500000
) else if "%CHOIX%"=="2" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --mode web --cible-totale 5000000 --passe 1
) else if "%CHOIX%"=="3" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --mode web --cible-totale 10000000 --passe 2
) else if "%CHOIX%"=="4" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --smoke-test
) else (
    echo Choix annule.
)
pause
