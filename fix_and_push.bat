@echo off
cd /d "C:\Users\spud9\spotify-playlist-miner"

echo Configuring git identity...
git config --global user.name "spud29"
git config --global user.email "spud29@users.noreply.github.com"

echo.
echo Checking current status...
git status

echo.
echo Adding all files...
git add -A

echo.
echo Creating initial commit...
git commit -m "Initial commit: Spotify Playlist Miner CLI tool"

echo.
echo Checking if branch exists...
git branch

echo.
echo Renaming to main (if needed)...
git branch -M main

echo.
echo Pushing to GitHub...
git push -u origin main

echo.
echo Done! Your project should now be on GitHub.
echo Visit: https://github.com/spud29/spotify-playlist-miner
echo.
pause
