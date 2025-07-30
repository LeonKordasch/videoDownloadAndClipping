import os
import subprocess
import csv
def get_bitrate(file_path):
    try:
        # Run ffprobe and extract bitrate in bits per second
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
             '-show_entries', 'format=bit_rate',
             '-of', 'default=noprint_wrappers=1:nokey=1',
             file_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        bitrate = result.stdout.strip()
        return int(bitrate) if bitrate else None
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return None
def process_directory(directory, output_csv):
    entries = []
    for filename in os.listdir(directory):
        if filename.endswith('.mp4'):
            print(filename)
            file_path = os.path.join(directory, filename)
            bitrate = get_bitrate(file_path)
            if bitrate is not None:
                entries.append({'Filename': filename, 'Bitrate (bps)': bitrate})
    with open(output_csv, mode='w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=['Filename', 'Bitrate (bps)'])
        writer.writeheader()
        for entry in entries:
            writer.writerow(entry)
    print(f"Bitrate info written to: {output_csv}")
# Example usage:
process_directory('/home/shared2/athena2/Dataset/Inter4K/', 'bitrate_output_Inter4k.csv')