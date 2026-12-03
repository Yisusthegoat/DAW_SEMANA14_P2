$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$destination = Join-Path $projectRoot 'tools\minikube.exe'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
Invoke-WebRequest -Uri 'https://github.com/kubernetes/minikube/releases/latest/download/minikube-windows-amd64.exe' -OutFile $destination -UseBasicParsing
Write-Output "Minikube descargado en $destination"
