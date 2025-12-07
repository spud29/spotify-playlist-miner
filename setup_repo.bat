@echo off
cd /d "C:\Users\spud9\spotify-playlist-miner"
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
echo Creating GitHub repository...
gh repo create spotify-playlist-miner --public --source=. --remote=origin --push
echo.
echo Getting remote URL...
git remote get-url origin
echo.
echo Done!
pause
