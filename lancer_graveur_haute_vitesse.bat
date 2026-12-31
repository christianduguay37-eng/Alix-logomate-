@echo off
chcp 65001 >nul
title Alix - Graveur Haute Vitesse 0-Token (100%% C:)
echo ========================================================================
echo   ALIX - GRAVEUR HAUTE VITESSE 0-TOKEN (REPRISE AUTOMATIQUE · 100%% C:)
echo ========================================================================
echo   [1] Gravure LOCALE Cathedrale (14 corpus -> cap 3 500 000 fiches)
echo   [2] Gravure WIKIMEDIA FR+EN haute vitesse (cap 5 000 000 fiches)
echo   [3] Gravure WIKIMEDIA FR+EN haute vitesse (cap 10 000 000 fiches)
echo   [4] Moisson WEB API reequilibree (HAL/DOAJ/Wiktionnaire/arXiv -> 10M)
echo   [5] Verification rapide des 14 sources locales (smoke-test 0 ecriture)
echo ========================================================================
set /p CHOIX="Ton choix (1, 2, 3, 4 ou 5) : "

if "%CHOIX%"=="1" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --mode local --cible-totale 3500000
) else if "%CHOIX%"=="2" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --mode wiki-stream --cible-totale 5000000 --batch-size 20000
) else if "%CHOIX%"=="3" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --mode wiki-stream --cible-totale 10000000 --batch-size 20000
) else if "%CHOIX%"=="4" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --mode web --cible-totale 10000000 --passe 1
) else if "%CHOIX%"=="5" (
    python C:\Alix\alix-logomate\organe2_conceptuel_2d\graveur_haute_vitesse_0token.py --smoke-test
) else (
    echo Choix annule.
)
pause
