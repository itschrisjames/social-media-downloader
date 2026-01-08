#!/usr/bin/env python3
"""
Multi-Platform Media Downloader
Downloads videos/media from YouTube, TikTok, Reddit, Instagram, and more
"""

import os
import sys
import subprocess
from pathlib import Path
import re

# Keep terminal window open on double-click
import atexit
def pause_on_exit():
    input("\nPress Enter to close...")
atexit.register(pause_on_exit)

# Check if yt-dlp is installed, if not offer to install it
try:
    import yt_dlp
except ImportError:
    print("="*60)
    print("yt-dlp is not installed!")
    print("="*60)
    print("\nThis script requires yt-dlp to download videos.")
    choice = input("\nWould you like to install it now? (yes/no): ").strip().lower()
    
    if choice in ['yes', 'y']:
        print("\nInstalling yt-dlp...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])
            print("\n✓ yt-dlp installed successfully!")
            print("Please restart the script.\n")
            input("Press Enter to close...")
            sys.exit(0)
        except subprocess.CalledProcessError:
            print("\n✗ Installation failed. Please try manually:")
            print("  pip3 install yt-dlp")
            input("\nPress Enter to close...")
            sys.exit(1)
    else:
        print("\nCannot proceed without yt-dlp.")
        print("Install it manually with: pip3 install yt-dlp")
        input("\nPress Enter to close...")
        sys.exit(1)

# Check if instaloader is installed
try:
    import instaloader
    INSTALOADER_AVAILABLE = True
except ImportError:
    print("="*60)
    print("instaloader is not installed!")
    print("="*60)
    print("\nThis script requires instaloader for Instagram profile downloads.")
    choice = input("\nWould you like to install it now? (yes/no): ").strip().lower()
    
    if choice in ['yes', 'y']:
        print("\nInstalling instaloader...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "instaloader"])
            print("\n✓ instaloader installed successfully!")
            print("Please restart the script.\n")
            input("Press Enter to close...")
            sys.exit(0)
        except subprocess.CalledProcessError:
            print("\n✗ Installation failed. Please try manually:")
            print("  pip3 install instaloader")
            input("\nPress Enter to close...")
            sys.exit(1)
    else:
        print("\nWarning: Instagram profile downloads will not work without instaloader.")
        print("You can still download individual posts with yt-dlp.")
        input("\nPress Enter to continue...")
        INSTALOADER_AVAILABLE = False


class MediaDownloader:
    def __init__(self, output_folder="downloads"):
        self.output_folder = Path(output_folder)
        self.output_folder.mkdir(exist_ok=True)
        self.ig_session = None
        
        # yt-dlp options for highest quality
        self.ydl_opts = {
            'format': 'bestvideo+bestaudio/best',
            'outtmpl': str(self.output_folder / '%(title)s.%(ext)s'),
            'merge_output_format': 'mp4',
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4',
            }],
            'quiet': False,
            'no_warnings': False,
            'extract_flat': False,
        }
    
    def is_instagram_profile(self, url):
        """Check if URL is an Instagram profile page"""
        ig_pattern = r'https?://(?:www\.)?instagram\.com/([^/]+)/?$'
        match = re.match(ig_pattern, url)
        return match is not None
    
    def get_instagram_username(self, url):
        """Extract username from Instagram profile URL"""
        ig_pattern = r'https?://(?:www\.)?instagram\.com/([^/]+)/?$'
        match = re.match(ig_pattern, url)
        if match:
            return match.group(1)
        return None
    
    def instagram_login(self):
        """Login to Instagram using instaloader"""
        if not INSTALOADER_AVAILABLE:
            print("\n✗ instaloader is not installed. Cannot download Instagram profiles.")
            return None
        
        # Check if session file exists
        session_file = Path.home() / ".instaloader-session"
        
        print("\n" + "="*60)
        print("Instagram Login Required")
        print("="*60)
        print("To download an entire Instagram profile, you need to log in.")
        print("Your credentials are used locally and not stored by this script.")
        print("="*60 + "\n")
        
        username = input("Instagram username: ").strip()
        
        try:
            L = instaloader.Instaloader(
                dirname_pattern=str(self.output_folder),
                download_videos=True,
                download_video_thumbnails=False,
                download_geotags=False,
                download_comments=False,
                save_metadata=False,
                compress_json=False
            )
            
            # Try to load existing session
            session_filename = str(session_file / username)
            session_exists = False
            try:
                if session_file.exists() and (session_file / username).exists():
                    print(f"\n🔄 Found saved session for @{username}")
                    use_saved = input("Use saved session? (yes/no): ").strip().lower()
                    
                    if use_saved in ['yes', 'y']:
                        L.load_session_from_file(username, session_filename)
                        print("✓ Loaded existing session!\n")
                        return L
                    else:
                        print("Creating new session...")
                        session_exists = True
            except:
                pass
            
            # No session found or user wants new login
            password = input("Instagram password: ").strip()
            
            print("\n🔐 Logging in to Instagram...")
            print("\nIMPORTANT: If Instagram asks for 2FA verification:")
            print("1. Check your phone for the verification code")
            print("2. Or check your email")
            print("3. Enter the code when prompted\n")
            
            L.login(username, password)
            
            # Save session for future use
            session_file.mkdir(exist_ok=True)
            L.save_session_to_file(session_filename)
            
            print("✓ Login successful! Session saved for future use.\n")
            return L
            
        except instaloader.TwoFactorAuthRequiredException:
            print("\n🔐 Two-Factor Authentication Required")
            code = input("Enter your 2FA code: ").strip()
            try:
                L.two_factor_login(code)
                session_file.mkdir(exist_ok=True)
                L.save_session_to_file(session_filename)
                print("✓ Login successful! Session saved for future use.\n")
                return L
            except Exception as e:
                print(f"\n✗ 2FA verification failed: {str(e)}")
                return None
        except Exception as e:
            print(f"\n✗ Login failed: {str(e)}")
            print("\nTroubleshooting:")
            print("- Make sure your username and password are correct")
            print("- If you have 2FA enabled, you'll need to verify")
            print("- Try logging in from Instagram app/website first")
            print("- Instagram may be blocking automated logins\n")
            return None
    
    def download_instagram_profile(self, url):
        """Download all videos from an Instagram profile using instaloader"""
        if not INSTALOADER_AVAILABLE:
            print("\n✗ instaloader is not installed. Cannot download Instagram profiles.")
            print("Install it with: pip3 install instaloader")
            return False
        
        username = self.get_instagram_username(url)
        if not username:
            print("\n✗ Invalid Instagram profile URL")
            return False
        
        print(f"\n[DEBUG] Detected Instagram profile: @{username}")
        
        try:
            # Login if not already logged in
            if self.ig_session is None:
                print("[DEBUG] No active session, requesting login...")
                self.ig_session = self.instagram_login()
                if self.ig_session is None:
                    return False
                
                # Wait a bit after fresh login to avoid rate limiting
                print("\n⏳ Waiting 10 seconds to avoid Instagram rate limits...")
                import time
                time.sleep(10)
            else:
                print("[DEBUG] Using existing session")
            
            print(f"\n🔍 Analyzing @{username}'s profile...")
            
            # Get profile
            profile = instaloader.Profile.from_username(self.ig_session.context, username)
            
            # Count videos
            print("[DEBUG] Counting videos...")
            video_count = sum(1 for post in profile.get_posts() if post.is_video)
            
            if video_count == 0:
                print(f"\n✗ No videos found on @{username}'s profile.")
                return False
            
            # Estimate size
            estimated_size_mb = video_count * 10
            estimated_size_gb = estimated_size_mb / 1024
            
            print(f"\n{'='*60}")
            print(f"Instagram Profile: @{username}")
            print(f"{'='*60}")
            print(f"Total videos found: {video_count}")
            print(f"Estimated download size: ~{estimated_size_mb:.0f} MB ({estimated_size_gb:.2f} GB)")
            print(f"{'='*60}\n")
            
            confirm = input("Do you want to continue with this download? (yes/no): ").strip().lower()
            
            if confirm not in ['yes', 'y']:
                print("\n❌ Download cancelled.")
                return False
            
            print(f"\n📥 Starting download of {video_count} videos from @{username}...")
            print(f"This may take a while...\n")
            
            # Download only videos
            downloaded = 0
            for post in profile.get_posts():
                if post.is_video:
                    try:
                        self.ig_session.download_post(post, target=username)
                        downloaded += 1
                        print(f"✓ Downloaded {downloaded}/{video_count} videos", end='\r')
                    except Exception as e:
                        print(f"\n⚠ Skipped one video: {str(e)}")
            
            print(f"\n\n✓ Successfully downloaded {downloaded} videos from @{username}")
            return True
            
        except instaloader.exceptions.ConnectionException as e:
            if "Please wait a few minutes" in str(e):
                print(f"\n⏰ Instagram rate limit detected!")
                print("Instagram is asking you to wait before trying again.")
                print("This is normal after a fresh login.")
                print("\nWhat to do:")
                print("1. Wait 5-10 minutes")
                print("2. Run the script again (you won't need to log in again)")
                print("3. The download should work then!\n")
            else:
                print(f"\n✗ Connection error: {str(e)}")
            return False
        except Exception as e:
            import traceback
            print(f"\n✗ Error downloading Instagram profile: {str(e)}")
            print("\n[DEBUG] Full error:")
            traceback.print_exc()
            return False
    
    def download_single(self, url):
        """Download a single URL"""
        try:
            print(f"\n[DEBUG] Checking if Instagram profile...")
            print(f"[DEBUG] URL: {url}")
            print(f"[DEBUG] Is Instagram profile: {self.is_instagram_profile(url)}")
            
            if self.is_instagram_profile(url):
                print("[DEBUG] Routing to Instagram profile downloader")
                return self.download_instagram_profile(url)
            
            print("[DEBUG] Routing to yt-dlp downloader")
            print(f"\n{'='*60}")
            print(f"Downloading: {url}")
            print(f"{'='*60}")
            
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get('title', 'Unknown')
                print(f"✓ Successfully downloaded: {title}")
                return True
                
        except Exception as e:
            print(f"✗ Error downloading {url}: {str(e)}")
            return False


def main():
    """Main function"""
    print("\n")
    print("      ╦╦ ╦╔═╗╔╦╗  ╔╦╗╔═╗  ╦╔╦╗")
    print("      ║║ ║╚═╗ ║    ║║║ ║  ║ ║ ")
    print("     ╚╝╚═╝╚═╝ ╩   ═╩╝╚═╝  ╩ ╩ ")
    print()
    print("         Coded by Christian")
    print("\n")
    
    print("="*60)
    print("Multi-Platform Media Downloader")
    print("="*60)
    print("\nSupported platforms:")
    print("- YouTube, TikTok, Reddit, Instagram, Twitter/X")
    print("- Facebook, Vimeo, Twitch, and 1000+ other sites")
    print("="*60)
    
    output = input("\nEnter output folder name (press Enter for 'downloads'): ").strip()
    if not output:
        output = "downloads"
    
    downloader = MediaDownloader(output_folder=output)
    print(f"\nFiles will be saved to: {downloader.output_folder.absolute()}")
    print("\nType 'quit' or 'exit' to stop the program\n")
    
    while True:
        print("-"*60)
        url = input("Enter a URL to download (or type 'exit' to quit): ").strip()
        
        if url.lower() in ['quit', 'exit', 'q']:
            print("\nBye bitch!")
            import time
            time.sleep(1)
            sys.exit(0)
        
        if not url:
            print("No URL entered. Please try again.")
            continue
        
        success = downloader.download_single(url)
        
        if success:
            print(f"\n✓ File saved to: {downloader.output_folder.absolute()}")
        else:
            print(f"\n✗ Download failed. Please check the URL and try again.")
        
        print()


if __name__ == "__main__":
    main()
