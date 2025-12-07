import subprocess
import os

os.chdir(r'C:\Users\spud9\spotify-playlist-miner')

output_file = 'git_setup_log.txt'

with open(output_file, 'w') as f:
    commands = [
        ['git', 'init'],
        ['git', 'add', '-A'],
        ['git', 'commit', '-m', 'Initial commit: Spotify Playlist Miner CLI tool'],
        ['git', 'branch', '-M', 'main'],
        ['git', 'remote', 'get-url', 'origin']
    ]

    for cmd in commands:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            f.write(f"\n{'='*60}\n")
            f.write(f"Command: {' '.join(cmd)}\n")
            f.write(f"Exit code: {result.returncode}\n")
            if result.stdout:
                f.write(f"Output:\n{result.stdout}\n")
            if result.stderr:
                f.write(f"Error:\n{result.stderr}\n")
        except Exception as e:
            f.write(f"Exception running {cmd}: {e}\n")

print(f"Log written to {output_file}")
