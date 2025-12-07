@echo off
cd /d "C:\Users\spud9\spotify-playlist-miner"

echo =========================================
echo Git Configuration Setup
echo =========================================
echo.
set /p git_name="Enter your name: "
set /p git_email="Enter your email: "

echo.
echo Configuring git...
git config --global user.name "%git_name%"
git config --global user.email "%git_email%"

echo.
echo Verifying configuration...
git config --global user.name
git config --global user.email

echo.
echo =========================================
echo Git Repository Setup
echo =========================================
echo.

echo Initializing git repository...
git init

echo.
echo Adding files...
git add -A

echo.
echo Creating initial commit...
git commit -m "Initial commit: Spotify Playlist Miner CLI tool"

echo.
echo Renaming branch to main...
git branch -M main

echo.
echo =========================================
echo GitHub Repository Setup
echo =========================================
echo.
echo Repository initialized locally!
echo.
echo Next steps to push to GitHub:
echo 1. Go to https://github.com/new
echo 2. Create a repository named: spotify-playlist-miner
echo 3. Do NOT initialize with README, .gitignore, or license
echo 4. After creating, run these commands:
echo.
echo    git remote add origin https://github.com/YOUR_USERNAME/spotify-playlist-miner.git
echo    git push -u origin main
echo.
echo Or, install GitHub CLI from https://cli.github.com/ and run:
echo    gh repo create spotify-playlist-miner --public --source=. --remote=origin --push
echo.
pause
