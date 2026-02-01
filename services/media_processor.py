"""Media processing service with FFmpeg integration and queue management."""
import asyncio
import os
import random
import string
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image, ImageEnhance, ImageFilter
import config


# Global queue and lock for processing
processing_queue: asyncio.Queue = None
processing_lock = asyncio.Lock()


def init_queue():
    """Initialize processing queue."""
    global processing_queue
    processing_queue = asyncio.Queue()


def generate_random_filename(extension: str) -> str:
    """Generate random filename."""
    random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=16))
    return f"{random_str}.{extension}"


async def process_photo(input_path: str) -> Optional[str]:
    """
    Process photo: remove EXIF, add noise, micro-rotation, smart crop.
    Returns path to processed file or None on error.
    """
    try:
        async with processing_lock:  # Ensure only one processing at a time
            # Open image
            img = Image.open(input_path)

            # Remove EXIF
            data = list(img.getdata())
            image_no_exif = Image.new(img.mode, img.size)
            image_no_exif.putdata(data)
            img = image_no_exif

            # Add subtle noise (1-2%)
            noise_level = random.uniform(1, 2)
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(1 + noise_level / 100)

            # Add slight blur for noise effect
            img = img.filter(ImageFilter.GaussianBlur(radius=0.3))

            # Micro rotation (0.3 degrees)
            rotation_angle = random.uniform(-0.3, 0.3)
            img = img.rotate(rotation_angle, expand=True, fillcolor=(255, 255, 255))

            # Smart crop to remove black corners from rotation
            # Calculate crop box to remove edges
            width, height = img.size
            crop_margin = int(max(width, height) * 0.002)  # 0.2% margin
            img = img.crop((
                crop_margin,
                crop_margin,
                width - crop_margin,
                height - crop_margin
            ))

            # Generate output path
            ext = Path(input_path).suffix.lower().replace('.', '')
            if ext not in ['jpg', 'jpeg', 'png']:
                ext = 'jpg'

            output_path = config.TEMP_DIR / generate_random_filename(ext)

            # Save with high quality
            if ext in ['jpg', 'jpeg']:
                img.save(output_path, 'JPEG', quality=95, optimize=True)
            else:
                img.save(output_path, 'PNG', optimize=True)

            return str(output_path)

    except Exception as e:
        print(f"Error processing photo: {e}")
        return None


async def process_video(input_path: str) -> Optional[str]:
    """
    Process video with FFmpeg:
    - Remove metadata
    - Random bitrate change (1-5%)
    - Speed change (1-2%)
    - Gamma shift (0.01)

    Returns path to processed file or None on error.
    """
    try:
        async with processing_lock:  # Ensure only one processing at a time
            # Generate output path
            ext = Path(input_path).suffix.lower().replace('.', '')
            if ext not in ['mp4', 'mov']:
                ext = 'mp4'

            output_path = config.TEMP_DIR / generate_random_filename(ext)

            # Random parameters
            bitrate_change = random.uniform(0.96, 1.05)  # 1-5% change
            speed_change = random.uniform(0.98, 1.02)    # 1-2% change
            gamma_shift = random.uniform(0.99, 1.01)     # 0.01 gamma shift

            # Calculate PTS (presentation timestamp) for speed
            # speed = 1/setpts value, so for 1% faster: setpts=0.99
            setpts_value = 1.0 / speed_change
            atempo_value = speed_change

            # Build FFmpeg command
            ffmpeg_cmd = [
                'ffmpeg',
                '-i', input_path,
                '-map_metadata', '-1',  # Remove all metadata
                '-c:v', 'libx264',
                '-preset', 'veryfast',  # Fast encoding for low RAM
                '-b:v', f'{int(1000 * bitrate_change)}k',  # Random bitrate
                '-vf', f'eq=gamma={gamma_shift},setpts={setpts_value}*PTS',
                '-af', f'atempo={atempo_value}',
                '-movflags', '+faststart',  # Optimize for streaming
                '-y',  # Overwrite output
                str(output_path)
            ]

            # Run FFmpeg
            process = await asyncio.create_subprocess_exec(
                *ffmpeg_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                print(f"FFmpeg error: {stderr.decode()}")
                return None

            return str(output_path)

    except Exception as e:
        print(f"Error processing video: {e}")
        return None


async def worker():
    """
    Background worker that processes tasks from queue one by one.
    This prevents multiple FFmpeg processes from running simultaneously.
    """
    while True:
        try:
            # Get task from queue
            task = await processing_queue.get()

            file_type = task['type']
            input_path = task['input_path']
            callback = task['callback']

            # Process file
            if file_type == 'photo':
                result = await process_photo(input_path)
            elif file_type == 'video':
                result = await process_video(input_path)
            else:
                result = None

            # Call callback with result
            await callback(result)

            # Cleanup input file
            try:
                os.remove(input_path)
            except:
                pass

            processing_queue.task_done()

        except Exception as e:
            print(f"Worker error: {e}")
            processing_queue.task_done()


async def enqueue_processing(file_type: str, input_path: str, callback):
    """
    Add processing task to queue.

    Args:
        file_type: 'photo' or 'video'
        input_path: Path to input file
        callback: Async function to call with result path
    """
    await processing_queue.put({
        'type': file_type,
        'input_path': input_path,
        'callback': callback
    })


def get_queue_size() -> int:
    """Get current queue size."""
    if processing_queue:
        return processing_queue.qsize()
    return 0


async def cleanup_temp_files():
    """Cleanup old temporary files (older than 1 hour)."""
    try:
        import time
        current_time = time.time()
        one_hour = 3600

        for file_path in config.TEMP_DIR.iterdir():
            if file_path.is_file():
                file_age = current_time - file_path.stat().st_mtime
                if file_age > one_hour:
                    try:
                        os.remove(file_path)
                        print(f"Cleaned up old file: {file_path.name}")
                    except:
                        pass
    except Exception as e:
        print(f"Cleanup error: {e}")
