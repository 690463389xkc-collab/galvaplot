"""Entry script for PyInstaller and for double-click runs from source."""
import sys

if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--galvaplot-origin-export":   # helper process (Windows)
        from galvaplot.origin_export import run_job_file
        sys.exit(run_job_file(sys.argv[2], sys.argv[3]))
    from galvaplot.gui.app import main
    sys.exit(main())
