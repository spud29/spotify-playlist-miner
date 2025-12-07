# Spotify Playlist Miner 🎵

A CLI tool to create crowdsourced playlists from keyword searches. This tool searches for public playlists matching a keyword, analyzes track frequencies across those playlists, and creates a "Top 100" playlist in your Spotify account.

## Features

- 🔍 Search for public playlists by keyword
- 📊 Sort playlists by follower count for quality results
- 🎯 Mine track frequencies across playlists
- 🎼 Smart deduplication (handles remasters, radio edits, etc.)
- ✨ Beautiful CLI interface with progress bars
- 🎵 Automatic playlist creation in your Spotify account

## Installation

1. Clone this repository:
```bash
git clone https://github.com/YOUR_USERNAME/spotify-playlist-miner.git
cd spotify-playlist-miner
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up Spotify API credentials:
   - Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
   - Create a new app
   - Copy your Client ID and Client Secret
   - Create a `.env` file based on `.env.example`:
   ```bash
   cp .env.example .env
   ```
   - Edit `.env` and add your credentials

## Usage

Run the tool:
```bash
python miner.py
```

The tool will guide you through:
1. Authentication with Spotify
2. Entering a search keyword
3. Searching and analyzing playlists
4. Creating your Top 100 playlist

## How It Works

1. **Search**: Searches for up to 600 public playlists matching your keyword
2. **Sort**: Fetches follower counts and selects the top 200 most-followed playlists
3. **Mine**: Extracts all tracks and counts appearances across playlists
4. **Deduplicate**: Uses "Artist - Track Name" signatures to handle duplicates, keeping the most popular version
5. **Create**: Builds a playlist with the top 100 most frequent tracks

## Requirements

- Python 3.9+
- Spotify account
- Spotify Developer API credentials

## Dependencies

- `spotipy` - Spotify API wrapper
- `rich` - Beautiful terminal output
- `python-dotenv` - Environment variable management

## License

MIT License - feel free to use and modify as you wish!
