# backend/profile_script.py

import sys
import os
sys.path.append('.')

# This is necessary for multiprocessing to work correctly on Windows with scripts
if __name__ == '__main__':
    from main import analyze_data_from_file
    import glob

    # MODIFICATION: Use the full, absolute path to your data folder.
    # This removes all doubt about where the files are.
    # Make sure this path is exactly correct for your machine.
    H5_FILE_PATH_PATTERN = "E:/TCC/final/final/data/*.h5" 

    @profile
    def run_analysis_on_files():
        """Runs the core analysis function on a set of files."""
        files_to_process = glob.glob(H5_FILE_PATH_PATTERN)
        if not files_to_process:
            print(f"Error: No files found at '{H5_FILE_PATH_PATTERN}'. Please check the path.")
            return

        print(f"Profiling analysis on {len(files_to_process)} files...")
        for file_path in files_to_process:
            print(f"  - Processing {os.path.basename(file_path)}")
            analyze_data_from_file(file_path)
        print("Profiling complete.")

    run_analysis_on_files()