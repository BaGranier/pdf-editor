import sys


if __name__ == "__main__":
    if sys.argv[1:2] == ["--conversion-worker"]:
        from app.conversion.worker import main

        del sys.argv[1]
    elif sys.argv[1:2] == ["--ocr-worker"]:
        from app.ocr_worker import main

        del sys.argv[1]
    elif sys.argv[1:2] == ["--secure-export-worker"]:
        from app.secure_export_worker import main

        del sys.argv[1]
    else:
        from app.desktop_server import main

    raise SystemExit(main())
