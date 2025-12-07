#!/usr/bin/env python3
"""
Spotify Playlist Miner - A CLI tool to create crowdsourced playlists from keyword searches.

This tool searches for public playlists matching a keyword, mines track frequencies,
and creates a "Top 100" playlist in your Spotify account.
"""

import os
import time
from collections import Counter
from typing import Optional

import spotipy
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskProgressColumn
from rich.prompt import Prompt, Confirm
from rich.table import Table
from spotipy.oauth2 import SpotifyOAuth


# Initialize Rich console for beautiful output
console = Console()


def get_spotify_client() -> spotipy.Spotify:
    """
    Initialize and return a Spotify client with OAuth authentication.
    
    Loads credentials from .env file and uses the playlist-modify-public scope
    to allow searching public data and creating playlists.
    
    Returns:
        spotipy.Spotify: Authenticated Spotify client
    
    Raises:
        SystemExit: If required environment variables are missing
    """
    load_dotenv()
    
    client_id = os.getenv("SPOTIPY_CLIENT_ID")
    client_secret = os.getenv("SPOTIPY_CLIENT_SECRET")
    redirect_uri = os.getenv("SPOTIPY_REDIRECT_URI", "http://localhost:8888/callback")
    
    if not client_id or not client_secret:
        console.print(
            "[bold red]Error:[/bold red] Missing Spotify API credentials.\n"
            "Please create a .env file with SPOTIPY_CLIENT_ID and SPOTIPY_CLIENT_SECRET.\n"
            "See .env.example for reference."
        )
        raise SystemExit(1)
    
    auth_manager = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scope="playlist-modify-public",
        open_browser=True
    )
    
    return spotipy.Spotify(auth_manager=auth_manager)


def search_playlists(sp: spotipy.Spotify, keyword: str, limit: int = 200) -> list[dict]:
    """
    Search for public playlists matching a keyword, sorted by follower count.
    
    Searches for more playlists than needed, fetches follower counts,
    and returns the top `limit` playlists sorted by most followers.
    
    Args:
        sp: Authenticated Spotify client
        keyword: Search term for finding playlists
        limit: Maximum number of playlists to return (default: 200)
    
    Returns:
        List of playlist objects sorted by follower count (descending)
    """
    # Search for more playlists than needed to get a good pool for sorting
    search_limit = min(limit * 3, 1000)  # Spotify caps at 1000 offset
    playlists = []
    batch_size = 50  # Spotify's max per request
    
    # Phase 1: Search for playlists
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task = progress.add_task(f"[cyan]Searching playlists for '{keyword}'...", total=search_limit)
        
        offset = 0
        while offset < search_limit:
            try:
                results = sp.search(
                    q=keyword,
                    type="playlist",
                    limit=min(batch_size, search_limit - offset),
                    offset=offset
                )
                
                batch = results.get("playlists", {}).get("items", [])
                if not batch:
                    break
                
                # Filter out None entries (can happen with deleted playlists)
                valid_playlists = [p for p in batch if p is not None and p.get("id")]
                playlists.extend(valid_playlists)
                
                progress.update(task, advance=len(batch))
                offset += batch_size
                
                # Small delay to respect rate limits
                time.sleep(0.1)
                
            except spotipy.SpotifyException as e:
                console.print(f"[yellow]Warning:[/yellow] Search error at offset {offset}: {e}")
                break
    
    console.print(f"[green]✓[/green] Found [bold]{len(playlists)}[/bold] playlists from search")
    
    if not playlists:
        return []
    
    # Phase 2: Fetch follower counts for each playlist
    playlists_with_followers = []
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Fetching follower counts...", total=len(playlists))
        
        for playlist in playlists:
            try:
                # Get full playlist details including followers
                details = sp.playlist(
                    playlist["id"],
                    fields="id,name,owner,followers.total,tracks.total"
                )
                
                follower_count = details.get("followers", {}).get("total", 0)
                playlist["followers"] = {"total": follower_count}
                playlists_with_followers.append(playlist)
                
            except spotipy.SpotifyException:
                # Skip playlists we can't access
                pass
            
            progress.update(task, advance=1)
            time.sleep(0.05)  # Rate limiting
    
    # Phase 3: Sort by follower count and return top `limit`
    playlists_with_followers.sort(
        key=lambda p: p.get("followers", {}).get("total", 0),
        reverse=True
    )
    
    top_playlists = playlists_with_followers[:limit]
    
    if top_playlists:
        top_followers = top_playlists[0].get("followers", {}).get("total", 0)
        min_followers = top_playlists[-1].get("followers", {}).get("total", 0)
        console.print(
            f"[green]✓[/green] Selected top [bold]{len(top_playlists)}[/bold] playlists by followers "
            f"(range: {min_followers:,} - {top_followers:,})"
        )
    
    return top_playlists


def mine_tracks(sp: spotipy.Spotify, playlists: list[dict]) -> tuple[Counter, dict[str, tuple[str, int]]]:
    """
    Mine tracks from playlists and aggregate frequency data.
    
    Creates a signature for each track (Artist - Track Name) to handle
    duplicates like remasters and radio edits. Keeps track of the most
    popular version's Spotify ID for playlist creation.
    
    Args:
        sp: Authenticated Spotify client
        playlists: List of playlist objects to mine
    
    Returns:
        Tuple of (track_counts Counter, track_ids dict mapping signature to (track_id, popularity))
    """
    track_counts: Counter = Counter()
    track_ids: dict[str, tuple[str, int]] = {}  # signature -> (track_id, popularity)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Mining tracks from playlists...", total=len(playlists))
        
        for playlist in playlists:
            if not playlist:
                progress.update(task, advance=1)
                continue
                
            playlist_id = playlist.get("id")
            if not playlist_id:
                progress.update(task, advance=1)
                continue
            
            try:
                # Get tracks from playlist
                tracks_data = get_playlist_tracks(sp, playlist_id)
                
                for item in tracks_data:
                    track = item.get("track")
                    if not track or track.get("is_local"):
                        continue
                    
                    # Skip tracks without required data
                    track_name = track.get("name")
                    artists = track.get("artists", [])
                    track_id = track.get("id")
                    popularity = track.get("popularity", 0)
                    
                    if not track_name or not artists or not track_id:
                        continue
                    
                    # Create signature: "Artist - Track Name" (lowercase for deduplication)
                    artist_name = artists[0].get("name", "Unknown")
                    signature = f"{artist_name} - {track_name}".lower().strip()
                    
                    # Count this track
                    track_counts[signature] += 1
                    
                    # Store the most popular version's ID
                    if signature not in track_ids or popularity > track_ids[signature][1]:
                        track_ids[signature] = (track_id, popularity)
                
            except spotipy.SpotifyException as e:
                # Skip playlists we can't access (private, deleted, etc.)
                pass
            
            progress.update(task, advance=1)
            
            # Rate limiting
            time.sleep(0.1)
    
    console.print(f"[green]✓[/green] Mined [bold]{len(track_counts)}[/bold] unique tracks")
    return track_counts, track_ids


def get_playlist_tracks(sp: spotipy.Spotify, playlist_id: str) -> list[dict]:
    """
    Get all tracks from a playlist, handling pagination.
    
    Args:
        sp: Authenticated Spotify client
        playlist_id: Spotify playlist ID
    
    Returns:
        List of track items from the playlist
    """
    tracks = []
    
    try:
        results = sp.playlist_tracks(
            playlist_id,
            fields="items(track(id,name,artists(name),popularity,is_local)),next",
            limit=100
        )
        
        tracks.extend(results.get("items", []))
        
        # Handle pagination for large playlists
        while results.get("next"):
            time.sleep(0.05)  # Small delay between pagination requests
            results = sp.next(results)
            if results:
                tracks.extend(results.get("items", []))
                
    except spotipy.SpotifyException:
        pass
    
    return tracks


def display_top_tracks(track_counts: Counter, track_ids: dict[str, tuple[str, int]], top_n: int = 10) -> None:
    """
    Display a table of the top N most frequent tracks.
    
    Args:
        track_counts: Counter of track signatures
        track_ids: Dict mapping signatures to (track_id, popularity)
        top_n: Number of tracks to display (default: 10)
    """
    table = Table(
        title=f"[bold]Top {top_n} Most Common Tracks[/bold]",
        show_header=True,
        header_style="bold magenta"
    )
    
    table.add_column("Rank", style="dim", width=6, justify="right")
    table.add_column("Track", style="cyan", min_width=40)
    table.add_column("Appearances", style="green", justify="right")
    table.add_column("Popularity", style="yellow", justify="right")
    
    for rank, (signature, count) in enumerate(track_counts.most_common(top_n), 1):
        popularity = track_ids.get(signature, (None, 0))[1]
        # Capitalize the signature for display
        display_name = signature.title()
        table.add_row(str(rank), display_name, str(count), str(popularity))
    
    console.print()
    console.print(table)
    console.print()


def create_playlist(
    sp: spotipy.Spotify,
    keyword: str,
    track_counts: Counter,
    track_ids: dict[str, tuple[str, int]],
    top_n: int = 100
) -> Optional[str]:
    """
    Create a new playlist with the top N most frequent tracks.
    
    Args:
        sp: Authenticated Spotify client
        keyword: Original search keyword (used in playlist name)
        track_counts: Counter of track signatures
        track_ids: Dict mapping signatures to (track_id, popularity)
        top_n: Number of top tracks to include (default: 100)
    
    Returns:
        URL of the created playlist, or None if creation failed
    """
    # Get the top N track IDs
    top_signatures = [sig for sig, _ in track_counts.most_common(top_n)]
    top_track_ids = [track_ids[sig][0] for sig in top_signatures if sig in track_ids]
    
    if not top_track_ids:
        console.print("[red]Error:[/red] No tracks found to add to playlist")
        return None
    
    actual_count = len(top_track_ids)
    
    try:
        # Get current user
        user = sp.current_user()
        user_id = user["id"]
        
        # Create the playlist
        playlist_name = f"Miner: {keyword} (Top {actual_count})"
        playlist_description = (
            f"Crowdsourced playlist created by Spotify Playlist Miner. "
            f"Top {actual_count} tracks from {len(track_counts)} unique tracks "
            f"found across playlists matching '{keyword}'."
        )
        
        with console.status("[cyan]Creating playlist...[/cyan]"):
            new_playlist = sp.user_playlist_create(
                user=user_id,
                name=playlist_name,
                public=True,
                description=playlist_description
            )
        
        playlist_id = new_playlist["id"]
        playlist_url = new_playlist["external_urls"]["spotify"]
        
        # Add tracks in batches of 100 (Spotify's limit per request)
        with console.status("[cyan]Adding tracks to playlist...[/cyan]"):
            for i in range(0, len(top_track_ids), 100):
                batch = top_track_ids[i:i + 100]
                sp.playlist_add_items(playlist_id, batch)
                time.sleep(0.1)
        
        return playlist_url
        
    except spotipy.SpotifyException as e:
        console.print(f"[red]Error creating playlist:[/red] {e}")
        return None


def main() -> None:
    """Main entry point for the Spotify Playlist Miner CLI."""
    
    # Display header
    console.print()
    console.print(Panel.fit(
        "[bold cyan]Spotify Playlist Miner[/bold cyan]\n"
        "[dim]Create crowdsourced playlists from keyword searches[/dim]",
        border_style="cyan"
    ))
    console.print()
    
    # Authenticate with Spotify
    console.print("[bold]Step 1:[/bold] Authenticating with Spotify...")
    try:
        sp = get_spotify_client()
        user = sp.current_user()
        console.print(f"[green]✓[/green] Logged in as [bold]{user['display_name']}[/bold]\n")
    except Exception as e:
        console.print(f"[red]Authentication failed:[/red] {e}")
        return
    
    # Get search keyword from user
    keyword = Prompt.ask("[bold]Step 2:[/bold] Enter a search keyword")
    if not keyword.strip():
        console.print("[red]Error:[/red] Keyword cannot be empty")
        return
    keyword = keyword.strip()
    console.print()
    
    # Search for playlists
    console.print("[bold]Step 3:[/bold] Searching for playlists...")
    playlists = search_playlists(sp, keyword, limit=200)
    
    if not playlists:
        console.print("[red]No playlists found for this keyword.[/red]")
        return
    console.print()
    
    # Mine tracks from playlists
    console.print("[bold]Step 4:[/bold] Mining tracks from playlists...")
    track_counts, track_ids = mine_tracks(sp, playlists)
    
    if not track_counts:
        console.print("[red]No tracks found in the playlists.[/red]")
        return
    
    # Display top 10 for verification
    display_top_tracks(track_counts, track_ids, top_n=10)
    
    # Confirm playlist creation
    if not Confirm.ask("[bold]Step 5:[/bold] Create a playlist with the Top 100 tracks?"):
        console.print("[dim]Playlist creation cancelled.[/dim]")
        return
    
    # Create the playlist
    console.print()
    playlist_url = create_playlist(sp, keyword, track_counts, track_ids, top_n=100)
    
    if playlist_url:
        console.print()
        console.print(Panel.fit(
            f"[bold green]Playlist created successfully![/bold green]\n\n"
            f"[link={playlist_url}]{playlist_url}[/link]",
            title="[bold]Success[/bold]",
            border_style="green"
        ))
    else:
        console.print("[red]Failed to create playlist.[/red]")


if __name__ == "__main__":
    main()

