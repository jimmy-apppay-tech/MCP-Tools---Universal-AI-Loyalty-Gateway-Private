@echo off
title n8n Debug Runner
echo ========================================================
echo Starting n8n with Real-time Debug Logs Enabled
echo ========================================================
set N8N_LOG_LEVEL=debug
set N8N_LOG_OUTPUT=console
n8n
pause
